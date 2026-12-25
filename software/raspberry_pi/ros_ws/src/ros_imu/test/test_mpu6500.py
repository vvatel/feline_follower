import math
import struct

import pytest
from ros_imu.mpu6500 import FIRST_DATA_REGISTER, WHO_AM_I, Mpu6500, gyro_bias_if_still


class FakeBus:

    def __init__(self, chip_id, counts=(0,) * 7):
        self.registers = {WHO_AM_I: chip_id}
        self.counts = counts

    def read_byte_data(self, address, register):
        return self.registers[register]

    def write_byte_data(self, address, register, value):
        self.registers[register] = value

    def read_i2c_block_data(self, address, register, length):
        assert (register, length) == (FIRST_DATA_REGISTER, 14)
        return list(struct.pack('>7h', *self.counts))


def test_converts_counts_to_si_units():
    imu = Mpu6500(FakeBus(0x70, (0, -8192, 16384, 999, 0, 16384, -32768)), 0x68)
    reading = imu.read()
    assert reading.acceleration == pytest.approx((0, -4.903, 9.807), abs=0.001)
    assert reading.angular_velocity == pytest.approx((0, math.radians(250), -math.radians(500)))


def test_rejects_unknown_chip():
    with pytest.raises(RuntimeError):
        Mpu6500(FakeBus(0x12), 0x68)


def test_bias_is_average_when_still():
    samples = [(0.010, -0.020, 0.030), (0.012, -0.022, 0.032)] * 50
    assert gyro_bias_if_still(samples) == pytest.approx((0.011, -0.021, 0.031))


def test_no_bias_when_robot_is_bumped():
    assert gyro_bias_if_still([(0, 0, 0)] * 80 + [(0, 0, 0.5)] * 20) is None


def test_no_bias_when_robot_turns_steadily():
    assert gyro_bias_if_still([(0, 0, 0.5)] * 100) is None
