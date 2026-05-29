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
# The seat must be CONTINUOUSLY empty for longer than this before we report the
# user as having left. This is the grace period: a brief shift in your chair or
# a quick stretch will not trigger "left seat". Matches the 5-second spec used
# by study_zone_detector so both detectors behave identically.
AWAY_SECONDS = 5.0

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

# ---------------- Debug ----------------
# Logs the raw sensor reading and current state every tick. Turn off for the
# real demo to keep the log quiet.
VERBOSE = True
