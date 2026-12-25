import math
import struct

import pytest
from ros_serial_bridge.packets import PACKET_HEADER, TickPacketParser, checksum
from ros_serial_bridge.wheel_odometry import WheelOdometry


def tick_packet(*totals):
    payload = struct.pack('<4i', *totals)
    return PACKET_HEADER + payload + bytes([checksum(payload)])


def drive(left_ticks, right_ticks, steps, start=0):
    odometry = WheelOdometry(0.127, 0.062, 1080)
    totals = [(start + left_ticks * i // steps,) * 2 + (start + right_ticks * i // steps,) * 2
              for i in range(steps + 1)]
    for packet_totals in totals:
        odometry.update([packet_totals])
    return odometry


def test_one_meter_straight():
    odometry = drive(5545, 5545, 200, start=9000)
    assert odometry.x == pytest.approx(1.0, abs=0.001)
    assert odometry.y == 0
    assert odometry.heading == 0
    assert odometry.linear_vel == pytest.approx(0.25, abs=0.01)


def test_spin_in_place_turns_left():
    odometry = drive(-500, 500, 20)
    assert (odometry.x, odometry.y) == pytest.approx((0, 0), abs=1e-9)
    assert odometry.heading == pytest.approx(1.420, abs=0.001)
    assert odometry.angular_vel > 0


def test_arc():
    odometry = drive(500, 600, 20)
    assert math.hypot(odometry.x, odometry.y) == pytest.approx(0.099, abs=0.001)
    assert math.degrees(odometry.heading) == pytest.approx(8.14, abs=0.02)
    assert odometry.y > 0


def test_batched_packets_give_same_velocity():
    odometry = WheelOdometry(0.127, 0.062, 1080)
    odometry.update([(0,) * 4])
    odometry.update([(20,) * 4])
    single_packet_vel = odometry.linear_vel
    odometry.update([(40,) * 4, (60,) * 4])
    assert odometry.linear_vel == pytest.approx(single_packet_vel)


def test_uno_restart_keeps_position():
    odometry = drive(5545, 5545, 200)
    x_before_restart = odometry.x
    odometry.update([(0,) * 4])
    assert odometry.x == x_before_restart
    odometry.update([(100,) * 4])
    assert odometry.x == pytest.approx(x_before_restart + 0.018, abs=0.001)


def test_parser_handles_split_and_corrupted_packets():
    corrupted = bytearray(tick_packet(5, 6, 7, 8))
    corrupted[4] ^= 0xFF
    stream = b'\x07\xAA' + tick_packet(1, -2, 3, -4) + bytes(corrupted) + tick_packet(9, 10, 11, 12)
    parser = TickPacketParser()
    received = [totals for i in range(len(stream)) for totals in parser.feed(stream[i:i + 1])]
    assert received == [(1, -2, 3, -4), (9, 10, 11, 12)]
