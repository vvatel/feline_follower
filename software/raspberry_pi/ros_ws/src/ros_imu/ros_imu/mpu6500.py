import math
import statistics
import struct
import time
from typing import NamedTuple

SAMPLE_RATE_DIVIDER = 0x19
LOW_PASS_CONFIG = 0x1A
GYRO_CONFIG = 0x1B
ACCEL_CONFIG = 0x1C
ACCEL_LOW_PASS_CONFIG = 0x1D
FIRST_DATA_REGISTER = 0x3B
POWER_MANAGEMENT = 0x6B
WHO_AM_I = 0x75

SUPPORTED_CHIP_IDS = (0x70, 0x71, 0x73)
RESET = 0x80
WAKE_WITH_GYRO_CLOCK = 0x01
LOW_PASS_41_HZ = 0x03
SAMPLE_AT_100_HZ = 9
GYRO_RANGE_500_DPS = 0x08
ACCEL_RANGE_2_G = 0x00

RAD_PER_S_PER_COUNT = math.radians(500 / 32768)
M_PER_S2_PER_COUNT = 2 * 9.80665 / 32768

MAX_STILL_NOISE = math.radians(0.5)
MAX_GYRO_BIAS = math.radians(10)


class ImuReading(NamedTuple):
    acceleration: tuple
    angular_velocity: tuple


class Mpu6500:

    def __init__(self, bus, address):
        self.bus = bus
        self.address = address
        chip_id = bus.read_byte_data(address, WHO_AM_I)
        if chip_id not in SUPPORTED_CHIP_IDS:
            raise RuntimeError(f'Unsupported IMU chip ID {chip_id:#x} at address {address:#x}')
        self.configure()

    def configure(self):
        self.write(POWER_MANAGEMENT, RESET)
        time.sleep(0.1)
        self.write(POWER_MANAGEMENT, WAKE_WITH_GYRO_CLOCK)
        time.sleep(0.05)
        self.write(LOW_PASS_CONFIG, LOW_PASS_41_HZ)
        self.write(ACCEL_LOW_PASS_CONFIG, LOW_PASS_41_HZ)
        self.write(SAMPLE_RATE_DIVIDER, SAMPLE_AT_100_HZ)
        self.write(GYRO_CONFIG, GYRO_RANGE_500_DPS)
        self.write(ACCEL_CONFIG, ACCEL_RANGE_2_G)
        time.sleep(0.05)

    def write(self, register, value):
        self.bus.write_byte_data(self.address, register, value)

    def read(self):
        data = self.bus.read_i2c_block_data(self.address, FIRST_DATA_REGISTER, 14)
        ax, ay, az, _temperature, gx, gy, gz = struct.unpack('>7h', bytes(data))
        return ImuReading(
            acceleration=tuple(count * M_PER_S2_PER_COUNT for count in (ax, ay, az)),
            angular_velocity=tuple(count * RAD_PER_S_PER_COUNT for count in (gx, gy, gz)),
        )


def gyro_bias_if_still(angular_velocities):
    axes = list(zip(*angular_velocities))
    bias = tuple(statistics.fmean(axis) for axis in axes)
    is_still = (all(statistics.pstdev(axis) < MAX_STILL_NOISE for axis in axes)
                and all(abs(axis_bias) < MAX_GYRO_BIAS for axis_bias in bias))
    return bias if is_still else None
