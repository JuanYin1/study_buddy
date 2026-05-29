########
# config.py
#
# All tunable parameters for the pressure-sensor seat-presence detector live
# here. You WILL retune the pressure threshold and the away-timeout several
# times before the demo, so keep every magic number in this one file
# (same philosophy as study_zone_detector/config.py).
########

# ---------------- Sensor backend ----------------
# Which pressure-sensor backend to use. Pick one:
#   'analog' : Force-Sensitive Resistor (FSR) read through an ADS1115 ADC over
#              I2C. Recommended -- gives a continuous reading you can threshold.
#   'gpio'   : Simple on/off pressure pad / switch wired to a GPIO pin. No ADC.
#   'sim'    : No hardware. Toggle presence from the keyboard so you can develop
#              and test the FSM + topics on your laptop. (See seat_sensor.py.)
SENSOR_BACKEND = 'sim'

# ---------------- Analog (FSR + ADS1115) backend ----------------
# The ADS1115 channel the FSR voltage divider is wired to (0-3).
ADC_CHANNEL = 0
# Gain for the ADS1115. 1 -> +/-4.096V full scale, fine for a 3.3V divider.
ADC_GAIN = 1
# A person counts as "on the seat" when the raw reading is ABOVE this value.
# With an FSR voltage divider, more weight -> lower resistance -> higher voltage.
# Read your own numbers off the debug log (empty vs. sat-down) and set this to
# roughly the midpoint between them. Units are raw ADS1115 counts.
PRESSURE_THRESHOLD = 8000

# ---------------- GPIO (digital pressure pad) backend ----------------
# BCM pin number the pressure pad / switch is wired to.
GPIO_PIN = 17
# True if the pad reads LOW (0) when pressed (active-low wiring, like the lab2
# touch pads). False if it reads HIGH (1) when pressed.
GPIO_ACTIVE_LOW = True

# ---------------- Temporal smoothing (debounce) ----------------
# The seat must be CONTINUOUSLY empty for longer than this before the detector
# reports the user as gone. Keep this SHORT -- it only debounces sensor noise
# (a brief shift in your chair). The meaningful "are you coming back?" wait is
# the 2-minute countdown in the behavior FSM (COUNTDOWN_SECONDS below), NOT here.
# Two long timers stacked would be confusing.
AWAY_SECONDS = 2.0

# How long the seat must be CONTINUOUSLY occupied before we report the user as
# back. A small value debounces a flickering sensor when you first sit down.
PRESENT_DEBOUNCE_SECONDS = 0.3

# ---------------- Loop timing ----------------
TARGET_FPS = 10           # how many times per second to poll the sensor

# ---------------- ROS topics ----------------
# IMPORTANT: these match study_zone_detector exactly, so your teammate's
# behavior FSM consumes this node with ZERO changes. Keep them in sync.
TOPIC_PRESENT = 'study_zone/present'            # std_msgs/Bool    True = user on seat
TOPIC_SECONDS_AWAY = 'study_zone/seconds_away'  # std_msgs/Float32 seconds since last on seat

# ---------------- Local actions (standalone testing only) ----------------
# When True, this node will trigger its own placeholder action when the user
# leaves the seat (see ACTION states in seat_presence.py). Leave this False for
# the real demo -- in the real system the behavior FSM owns the actions and this
# node only publishes presence. Set True only to test the seat sensor end-to-end
# by itself without your teammate's node running.
ENABLE_LOCAL_ACTIONS = False

# ============================================================================
#  Behavior FSM (study_buddy_fsm.py) -- the countdown / sleep / wake behavior.
#  These are separate from the detector above; the FSM is its own node that
#  SUBSCRIBES to the topics the detector publishes.
# ============================================================================

# ---------------- Countdown ("study session end counting") ----------------
# When the user leaves the seat, the robot starts a visible countdown. If they
# come back before it hits 0, nothing bad happens. If it reaches 0, the robot
# goes to sleep. This is your "2 minutes" -- change it freely.
COUNTDOWN_SECONDS = 120.0      # 2:00; set 60.0 for a 1-minute window
COUNTDOWN_SHOW_EVERY = 1.0     # update the displayed timer at most once per second

# ---------------- Sad recovery ----------------
# After the robot is woken from sleep and the user is back, it returns to
# studying but SAD. It stays sad for this long, then recovers to normal/happy.
SAD_RECOVER_SECONDS = 60.0

# ---------------- FSM loop ----------------
FSM_TICK = 0.2                 # how often the FSM re-evaluates (seconds)

# ---------------- Wake trigger ----------------
# The robot can be woken either by sitting back down (seat occupied) OR by a
# message on this topic (your voice/sound module, or a manual test, publishes
# std_msgs/Empty here). Either trigger works.
TOPIC_WAKE = 'study_buddy/wake'  # std_msgs/Empty -- any message = "wake up" event

# ---------------- Robot movement service ----------------
# When True, the FSM calls the lab2 GoPupper service ('pup_command') to actually
# move the robot (sit, lie_down, ...). Leave False to develop the FSM on a laptop
# with no robot -- movements are just logged instead.
USE_PUPPER_SERVICE = False

# ---------------- Debug ----------------
# Logs the raw sensor reading and current state every tick. Turn off for the
# real demo to keep the log quiet.
VERBOSE = True
