########
# seat_presence.py
#
# Study Buddy Pupper -- Seat-Presence Detection node (pressure sensor).
# Group: <your team name>
#
# Purpose:
#   Decide, every tick, whether the user is sitting on the seat, and publish
#   that state so the behavior controller (your teammate's FSM, like
#   lab2task5/tap_walk_social.py) can react.
#
# How it fits the system (same decoupled pattern as study_zone_detector):
#   pressure sensor -> on/off -> temporal smoothing (5s grace) -> ROS topics
#
#   Publishes (IDENTICAL to study_zone_detector, so it is a drop-in source):
#     study_zone/present        (std_msgs/Bool)    True  = user on the seat
#     study_zone/seconds_away   (std_msgs/Float32) seconds since last on the seat
#
# FSM (structure mirrors lab2task5/tap_walk_social.py):
#   OCCUPIED  -> user is on the seat. Do nothing (the happy steady state).
#   EMPTY     -> user has been off the seat longer than the grace period.
#                This is where the "user left" reaction is triggered.
#
#   The OCCUPIED -> EMPTY transition does NOT fire the instant weight is removed;
#   the seat must be empty continuously for AWAY_SECONDS first (a quick stretch
#   does not count). Symmetric debounce on the way back via PRESENT_DEBOUNCE.
#
# Where the "leave seat" ACTION goes:
#   In the real system the ACTION (speech, 5-min idle-then-stop, sad face,
#   walk over, ...) lives in your teammate's behavior FSM, which subscribes to
#   the topics above. This node just reports presence. For standalone testing
#   you can set ENABLE_LOCAL_ACTIONS = True in config.py to fire a placeholder
#   action here -- see on_left_seat() / on_returned() below.
#
# Usage (after building + sourcing the workspace):
#   ros2 run seat_presence_detector seat_detector
#
# Author: <your name>
# Acknowledgements: FSM structure modeled on Prof. Riek's
#   lab2task5/tap_walk_social.py; topic contract shared with study_zone_detector.
########

import time
from enum import Enum, auto

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float32

from seat_presence_detector import config as cfg
from seat_presence_detector.seat_sensor import make_sensor


# ---------------- FSM definition ----------------
class State(Enum):
    OCCUPIED = auto()   # user is on the seat -- steady, do nothing
    EMPTY = auto()      # user has left the seat (past the grace period)


class SeatPresenceDetector(Node):

    def __init__(self):
        super().__init__('seat_presence_detector')

        # Publishers consumed by the behavior controller. Same topics/types as
        # study_zone_detector -- that is the whole integration contract.
        self.present_pub = self.create_publisher(Bool, cfg.TOPIC_PRESENT, 10)
        self.away_pub = self.create_publisher(Float32, cfg.TOPIC_SECONDS_AWAY, 10)

        # Pressure sensor (backend chosen in config.py).
        self.sensor = make_sensor()

        # FSM bookkeeping. Assume the user is seated at startup so a session does
        # not begin with a spurious "left seat".
        self.state = State.OCCUPIED
        self.state_entered_at = time.time()
        self.last_occupied = time.time()    # last time weight was on the seat
        self.last_empty = time.time()       # last time the seat was empty

        # Drive the loop off a ROS timer (like study_zone_detector) so callbacks
        # and clean shutdown behave nicely.
        period = 1.0 / float(cfg.TARGET_FPS)
        self.timer = self.create_timer(period, self.tick)

        self.get_logger().info(
            f'seat_presence_detector started (backend={cfg.SENSOR_BACKEND}).')

    # ---- state transitions -------------------------------------------------
    def enter(self, new_state):
        """One log line + side effects per transition (never every tick)."""
        self.get_logger().info(f'{self.state.name} -> {new_state.name}')
        self.state = new_state
        self.state_entered_at = time.time()

        if cfg.ENABLE_LOCAL_ACTIONS:
            if new_state == State.EMPTY:
                self.on_left_seat()
            elif new_state == State.OCCUPIED:
                self.on_returned()

    def elapsed(self):
        return time.time() - self.state_entered_at

    # ---- main loop ---------------------------------------------------------
    def tick(self):
        occupied = self.sensor.is_occupied()

        now = time.time()
        if occupied:
            self.last_occupied = now
        else:
            self.last_empty = now

        # Temporal smoothing, computed the same way for both directions.
        seconds_away = now - self.last_occupied      # how long off the seat
        seconds_present = now - self.last_empty       # how long on the seat

        # FSM: transitions only after the relevant debounce window has passed.
        if self.state == State.OCCUPIED:
            if seconds_away >= cfg.AWAY_SECONDS:
                self.enter(State.EMPTY)
        elif self.state == State.EMPTY:
            if occupied and seconds_present >= cfg.PRESENT_DEBOUNCE_SECONDS:
                self.enter(State.OCCUPIED)

        # "present" is just the smoothed state, expressed as the boolean the
        # behavior FSM expects.
        present = (self.state == State.OCCUPIED)

        # Publish for the behavior controller.
        self.present_pub.publish(Bool(data=present))
        self.away_pub.publish(Float32(data=float(seconds_away)))

        if cfg.VERBOSE:
            raw = self.sensor.read_raw()
            self.get_logger().info(
                f'[{self.state.name}] raw={raw} occupied={occupied} '
                f'away={seconds_away:0.1f}s')

    # ---- placeholder local actions (standalone testing only) ---------------
    # These run ONLY when config.ENABLE_LOCAL_ACTIONS is True. In the real demo
    # the behavior FSM owns the reactions; delete or ignore these then.
    def on_left_seat(self):
        """User left the seat. TODO: replace with your chosen action, e.g.
        a speech line, or 'start a 5-minute idle then stop'. To actually drive
        the robot here you would add a GoPupper service client exactly like
        lab2task5 does and call self.send_move_request(...)."""
        self.get_logger().warn('[LOCAL ACTION] user left the seat -- placeholder action here')

    def on_returned(self):
        """User came back. TODO: replace with your 'welcome back' action."""
        self.get_logger().info('[LOCAL ACTION] user returned to the seat')

    # ---- cleanup -----------------------------------------------------------
    def shutdown(self):
        self.sensor.close()


def main():
    rclpy.init()
    node = SeatPresenceDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
