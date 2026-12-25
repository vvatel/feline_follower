import os
import struct
import sys
import time

import serial

PORT = '/dev/ttyAMA0'
BAUD = 57600
HEADER = 0xAA
DATA_FRAME = 0x55
HEARTBEAT_FRAME = 0x56
PAYLOAD_SIZE = 8
FRAME_SIZE = PAYLOAD_SIZE + 3
HEARTBEAT_WAIT_S = 5
REPLY_TIMEOUT_S = 0.1
PACKET_COUNT = 200


def build_frame(payload):
    return bytes([HEADER, DATA_FRAME]) + payload + bytes([sum(payload) & 0xFF])


def read_payload(port, frame_type, timeout):
    deadline = time.monotonic() + timeout
    window = b''
    while time.monotonic() < deadline:
        window = (window + port.read(1))[-FRAME_SIZE:]
        if len(window) < FRAME_SIZE or window[0] != HEADER:
            continue
        payload = window[2:-1]
        if window[-1] != sum(payload) & 0xFF:
            continue
        if window[1] == frame_type:
            return payload
    return None


def check_heartbeats(port):
    for _ in range(2):
        payload = read_payload(port, HEARTBEAT_FRAME, HEARTBEAT_WAIT_S)
        if payload is None:
            return False
        print(f'Heartbeat {struct.unpack_from("<I", payload)[0]}')
    return True


def count_correct_replies(port):
    correct = 0
    for _ in range(PACKET_COUNT):
        payload = os.urandom(PAYLOAD_SIZE)
        port.reset_input_buffer()
        port.write(build_frame(payload))
        reply = read_payload(port, DATA_FRAME, REPLY_TIMEOUT_S)
        correct += reply == bytes(byte ^ 0xFF for byte in payload)
    return correct


def main():
    with serial.Serial(PORT, BAUD, timeout=0.02) as port:
        port.reset_input_buffer()
        if not check_heartbeats(port):
            sys.exit('FAIL: Uno -> Pi, no heartbeats received')
        print('PASS: Uno -> Pi')

        correct = count_correct_replies(port)
        print(f'{correct}/{PACKET_COUNT} correct replies')
        if correct < PACKET_COUNT:
            sys.exit('FAIL: Pi -> Uno -> Pi, replies missing or corrupted')
        print('PASS: both directions')


if __name__ == '__main__':
    main()
