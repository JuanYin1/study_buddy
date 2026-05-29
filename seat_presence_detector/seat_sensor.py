########
# seat_sensor.py
#
# Pressure-sensor abstraction for the Study Buddy seat detector.
#
# Every backend answers ONE question: "is there weight on the seat right now?"
# via a single method, is_occupied() -> bool. The ROS node never touches GPIO,
# I2C, or keyboard directly -- it just calls is_occupied(). That means you can
# develop the whole FSM on your laptop with the 'sim' backend, then switch to
# real hardware by changing ONE line in config.py (SENSOR_BACKEND), exactly the
# way study_zone_detector isolates its PoseDetector so the backend can be
# swapped without touching the node.
#
# Backends:
#   AnalogFSRSensor : FSR -> voltage divider -> ADS1115 ADC over I2C (recommended)
#   GpioPadSensor   : on/off pressure pad / switch on a GPIO pin
#   SimSensor       : no hardware; toggle with the SPACE/Enter key for testing
########

import sys
import threading

from seat_presence_detector import config as cfg


class AnalogFSRSensor:
    """Force-Sensitive Resistor read through an ADS1115 ADC.

    Wiring: 3.3V -- FSR -- (node to ADC channel) -- fixed resistor -- GND.
    More weight lowers the FSR resistance, which raises the voltage at the node,
    which raises the ADC reading. So "occupied" == reading above a threshold.
    """

    def __init__(self):
        # Imported here so the laptop 'sim' path needs none of these libraries.
        import board
        import busio
        import adafruit_ads1x15.ads1115 as ADS
        from adafruit_ads1x15.analog_in import AnalogIn

        i2c = busio.I2C(board.SCL, board.SDA)
        self._ads = ADS.ADS1115(i2c, gain=cfg.ADC_GAIN)
        self._chan = AnalogIn(self._ads, getattr(ADS, f'P{cfg.ADC_CHANNEL}'))

    def read_raw(self):
        """Raw ADC counts -- useful for tuning PRESSURE_THRESHOLD."""
        return self._chan.value

    def is_occupied(self):
        return self.read_raw() > cfg.PRESSURE_THRESHOLD

    def close(self):
        pass


class GpioPadSensor:
    """Simple digital pressure pad / switch on one GPIO pin.

    Same wiring idea as the lab2 touch pads (which are active-low). If your pad
    reads LOW when pressed, leave GPIO_ACTIVE_LOW = True in config.py.
    """

    def __init__(self):
        import RPi.GPIO as GPIO
        self._GPIO = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(cfg.GPIO_PIN, GPIO.IN)

    def read_raw(self):
        return self._GPIO.input(cfg.GPIO_PIN)

    def is_occupied(self):
        pressed = (self.read_raw() == 0)
        return pressed if cfg.GPIO_ACTIVE_LOW else (not pressed)

    def close(self):
        self._GPIO.cleanup(cfg.GPIO_PIN)


class SimSensor:
    """No hardware. Starts 'occupied'; press Enter in the terminal to toggle
    between occupied and empty. Lets you exercise the FSM and the published
    topics on a laptop before any pressure sensor is wired up."""

    def __init__(self):
        self._occupied = True
        self._lock = threading.Lock()
        t = threading.Thread(target=self._listen, daemon=True)
        t.start()
        print('[SimSensor] starting OCCUPIED. Press Enter to toggle on/off the seat.')

    def _listen(self):
        for _ in sys.stdin:
            with self._lock:
                self._occupied = not self._occupied
            print(f'[SimSensor] now {"OCCUPIED" if self._occupied else "EMPTY"}')

    def read_raw(self):
        with self._lock:
            return 1 if self._occupied else 0

    def is_occupied(self):
        with self._lock:
            return self._occupied

    def close(self):
        pass


def make_sensor():
    """Factory: build the sensor backend named in config.py."""
    backend = cfg.SENSOR_BACKEND
    if backend == 'analog':
        return AnalogFSRSensor()
    if backend == 'gpio':
        return GpioPadSensor()
    if backend == 'sim':
        return SimSensor()
    raise ValueError(
        f"Unknown SENSOR_BACKEND {backend!r}; use 'analog', 'gpio', or 'sim'.")
