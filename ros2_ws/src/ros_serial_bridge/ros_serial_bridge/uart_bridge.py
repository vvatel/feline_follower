import rclpy
from rclpy.node import Node

import serial
import struct

from geometry_msgs.msg import Twist

# Packet layout (11 bytes, little-endian, matches AVR float/byte order):
#   [0xAA][0x55][left_vel float32][right_vel float32][checksum uint8]
# checksum = sum of the 8 velocity bytes & 0xFF
HEADER = b'\xAA\x55'


class UartBridgeNode(Node):

    def __init__(self):
        super().__init__("uart_bridge_node")
        self.subscription = self.create_subscription(Twist, 'cmd_vel', self.message_cb, 10)

        # Raspberry Pi 3B+ GPIO UART (GPIO14 TX / GPIO15 RX) -> Arduino Uno RX/TX (pins 0/1).
        # /dev/serial0 points at whichever UART is mapped to the GPIO header.
        self.declare_parameter('port', '/dev/serial0')
        self.declare_parameter('baudrate', 57600)
        self.declare_parameter('wheel_separation', 0.13)  # meters

        port = self.get_parameter('port').value
        baudrate = self.get_parameter('baudrate').value
        self.wheel_separation = self.get_parameter('wheel_separation').value

        self.ser = serial.Serial(port, baudrate, timeout=1)
        self.get_logger().info(f"Opened UART {port} at {baudrate} baud. Ready to convert some Twist messages!")

    def message_cb(self, msg):
        left_vel, right_vel = self.diff_drive_kinematics(msg.linear.x, msg.angular.z)
        self.send_vel_over_serial(left_vel, right_vel)

    def send_vel_over_serial(self, left_vel=0.0, right_vel=0.0):
        payload = struct.pack('<ff', left_vel, right_vel)
        checksum = sum(payload) & 0xFF
        self.ser.write(HEADER + payload + bytes([checksum]))
        self.get_logger().info(f"Sent Left Vel: {left_vel:.3f} m/s and Right Vel: {right_vel:.3f} m/s")

    def diff_drive_kinematics(self, linear_vel, angular_vel):
        self.get_logger().info(f"Linear Velocity: {linear_vel}, Angular Velocity: {angular_vel}")
        left_vel = linear_vel - angular_vel * (self.wheel_separation / 2)
        right_vel = linear_vel + angular_vel * (self.wheel_separation / 2)
        return left_vel, right_vel

    def destroy_node(self):
        # Stop the motors before closing the port
        if self.ser.is_open:
            self.send_vel_over_serial(0.0, 0.0)
            self.ser.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    bridge = UartBridgeNode()
    try:
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        pass
    finally:
        bridge.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
