########
# study_buddy_fsm.py
#
# Study Buddy Pupper -- Behavior FSM node.
# Group: <your team name>
#
# Purpose:
#   The "brain" that reacts to seat presence. It SUBSCRIBES to the presence
#   topics published by seat_presence.py (the pressure-sensor detector) and
#   drives the robot's expressive behavior: speech, a study-session countdown,
#   sleep, and waking back up.
#
# This is a SEPARATE node from the detector. They run at the same time and talk
# over ROS topics -- the detector senses, this FSM decides what to do. Keeping
# them apart means you can retune the sensor without touching behavior, and your
# teammate's other behaviors can merge into this same FSM later.
#
# States and behavior (the design you specified):
#
#   STUDYING       user is on the seat, working. Pupper is content. Steady state.
#                    -> user leaves      => COUNTDOWN
#
#   COUNTDOWN      user just left. Pupper shows a "study session ending" timer
#                  counting down from COUNTDOWN_SECONDS (default 2:00).
#                    -> user returns     => STUDYING  (no penalty; nothing changes)
#                    -> timer hits 0      => SLEEPING
#
#   SLEEPING       user never came back. Pupper lies down and sleeps until woken.
#                    -> woken AND seated  => STUDYING_SAD
#                    -> woken, seat empty => stirs, stays SLEEPING
#                  (Woken by sitting back down OR by a message on TOPIC_WAKE.)
#
#   STUDYING_SAD   user came back after the robot slept. Same as STUDYING but
#                  with a sad expression for a while.
#                    -> SAD_RECOVER_SECONDS pass => STUDYING (recovers to happy)
#                    -> user leaves again        => COUNTDOWN
#
# Usage (after building + sourcing the workspace):
#   ros2 run seat_presence_detector study_buddy
#
# Run it alongside the detector (or fake the detector with `ros2 topic pub`):
#   ros2 run seat_presence_detector seat_detector      # presence source
#   ros2 run seat_presence_detector study_buddy        # this FSM
#
# Author: <your name>
# Acknowledgements: FSM structure modeled on Prof. Riek's lab2task5/tap_walk_social.py.
########

import time
from enum import Enum, auto

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float32, Empty

from seat_presence_detector import config as cfg


# ---------------- FSM definition ----------------
class State(Enum):
    STUDYING = auto()       # on seat, content
    COUNTDOWN = auto()      # left the seat; "session ending" countdown running
    SLEEPING = auto()       # countdown expired; asleep until woken
    STUDYING_SAD = auto()   # came back after sleeping; sad for a while


class StudyBuddyFSM(Node):

    def __init__(self):
        super().__init__('study_buddy_fsm')

        # ---- inputs from the seat detector ----
        # Assume seated at startup so we don't begin mid-countdown.
        self.user_present = True
        self.seconds_away = 0.0
        self.wake_requested = False     # set by the wake topic, consumed each tick

        self.create_subscription(
            Bool, cfg.TOPIC_PRESENT, self.on_present, 10)
        self.create_subscription(
            Float32, cfg.TOPIC_SECONDS_AWAY, self.on_seconds_away, 10)
        self.create_subscription(
            Empty, cfg.TOPIC_WAKE, self.on_wake, 10)

        # ---- optional robot movement (lab2 GoPupper service) ----
        self.pup_cli = None
        if cfg.USE_PUPPER_SERVICE:
            from pupper_interfaces.srv import GoPupper
            self._GoPupper = GoPupper
            self.pup_cli = self.create_client(GoPupper, 'pup_command')
            while not self.pup_cli.wait_for_service(timeout_sec=1.0):
                self.get_logger().info('waiting for pup_command service...')

        # ---- FSM bookkeeping ----
        self.countdown_deadline = 0.0   # set on entering COUNTDOWN
        self.sad_until = 0.0            # set on entering STUDYING_SAD
        self._last_shown = -1          # last whole-second value shown on the timer

        self.state = State.STUDYING
        self.enter(State.STUDYING)

        # Drive the FSM off a timer; rclpy.spin() delivers the subscriptions.
        self.timer = self.create_timer(cfg.FSM_TICK, self.step)
        self.get_logger().info('study_buddy_fsm started.')

    # ---- subscription callbacks: ONLY store values, never act ----
    def on_present(self, msg):
        self.user_present = msg.data

    def on_seconds_away(self, msg):
        self.seconds_away = msg.data

    def on_wake(self, _msg):
        self.wake_requested = True

    # ---- output helpers (placeholders you fill in later) ----
    def speak(self, text):
        """TODO: wire real audio here (pre-recorded clip or TTS). For now, log."""
        self.get_logger().info(f'[SPEAK] "{text}"')

    def show_face(self, face):
        """TODO: render an expression on the display (see lab2task5 Display)."""
        self.get_logger().info(f'[FACE] {face}')

    def show_timer(self, remaining):
        """Show the countdown as mm:ss. TODO: draw on the display; for now log."""
        mm = int(remaining) // 60
        ss = int(remaining) % 60
        self.get_logger().info(f'[TIMER] {mm:01d}:{ss:02d} until sleep')

    def move(self, command):
        """Send a movement command to the robot, if the service is enabled."""
        if self.pup_cli is None:
            self.get_logger().info(f'[ROBOT] {command}')
            return
        req = self._GoPupper.Request()
        req.command = command
        future = self.pup_cli.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        return future.result()

    # ---- one-time actions when a state begins ----
    def enter(self, new_state):
        self.get_logger().info(f'==> {self.state.name} -> {new_state.name}')
        self.state = new_state

        if new_state == State.STUDYING:
            self.show_face('happy')
            self.move('sit')

        elif new_state == State.COUNTDOWN:
            self.countdown_deadline = time.time() + cfg.COUNTDOWN_SECONDS
            self._last_shown = -1
            self.show_face('worried')
            self.speak("Are you coming back? I'll wait a couple of minutes.")
            self.move('look_around')

        elif new_state == State.SLEEPING:
            self.show_face('sleepy')
            self.speak("Okay... I'll take a nap. Wake me when you're back.")
            self.move('lie_down')

        elif new_state == State.STUDYING_SAD:
            self.sad_until = time.time() + cfg.SAD_RECOVER_SECONDS
            self.show_face('sad')
            self.speak("Oh... you're back. I missed you.")
            self.move('sit')

    # ---- per-tick transition logic ----
    def step(self):
        now = time.time()
        woke = self.wake_requested      # snapshot, then consume at the end

        if self.state == State.STUDYING:
            if not self.user_present:
                self.enter(State.COUNTDOWN)

        elif self.state == State.COUNTDOWN:
            if self.user_present:
                # Came back in time -- no penalty, just resume.
                self.enter(State.STUDYING)
            else:
                remaining = self.countdown_deadline - now
                if remaining <= 0:
                    self.enter(State.SLEEPING)
                else:
                    # Update the visible timer at most once per whole second.
                    whole = int(remaining)
                    if whole != self._last_shown:
                        self._last_shown = whole
                        self.show_timer(remaining)

        elif self.state == State.SLEEPING:
            # Woken by sitting back down (user_present) OR by the wake topic.
            if self.user_present:
                self.enter(State.STUDYING_SAD)
            elif woke:
                # Stirred by voice/sound but the seat is still empty: acknowledge
                # and go back to sleep.
                self.speak("Mmm? ...no one there. Back to sleep.")

        elif self.state == State.STUDYING_SAD:
            if not self.user_present:
                self.enter(State.COUNTDOWN)      # left again
            elif now >= self.sad_until:
                self.enter(State.STUDYING)        # mood recovered

        self.wake_requested = False     # consume the wake event each tick


def main():
    rclpy.init()
    node = StudyBuddyFSM()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
