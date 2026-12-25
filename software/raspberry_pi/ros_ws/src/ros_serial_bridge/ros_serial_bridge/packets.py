import struct

PACKET_HEADER = b'\xAA\x55'
TICKS_FORMAT = '<4i'
TICKS_PAYLOAD_SIZE = struct.calcsize(TICKS_FORMAT)
TICKS_PACKET_SIZE = len(PACKET_HEADER) + TICKS_PAYLOAD_SIZE + 1


def checksum(payload):
    return sum(payload) & 0xFF


def build_velocity_packet(left_vel, right_vel):
    payload = struct.pack('<ff', left_vel, right_vel)
    return PACKET_HEADER + payload + bytes([checksum(payload)])


class TickPacketParser:

    def __init__(self):
        self.buffer = b''

    def feed(self, data):
        self.buffer += data
        tick_totals = []
        while len(self.buffer) >= TICKS_PACKET_SIZE:
            payload = self.buffer[len(PACKET_HEADER):TICKS_PACKET_SIZE - 1]
            is_valid = (self.buffer.startswith(PACKET_HEADER)
                        and self.buffer[TICKS_PACKET_SIZE - 1] == checksum(payload))
            if is_valid:
                tick_totals.append(struct.unpack(TICKS_FORMAT, payload))
                self.buffer = self.buffer[TICKS_PACKET_SIZE:]
            else:
                self.buffer = self.buffer[1:]
        return tick_totals
