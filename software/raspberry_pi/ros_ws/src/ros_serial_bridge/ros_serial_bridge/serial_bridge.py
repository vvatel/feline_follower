import struct

import rclpy
import serial
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.parameter import Parameter

PACKET_HEADER = b'\xAA\x55'


def build_velocity_packet(left_vel, right_vel):
    payload = struct.pack('<ff', left_vel, right_vel)
    checksum = sum(payload) & 0xFF
    return PACKET_HEADER + payload + bytes([checksum])


class SerialBridgeNode(Node):

    def __init__(self):
        super().__init__('serial_bridge')
        self.declare_parameter('port', Parameter.Type.STRING)
        self.declare_parameter('baudrate', 57600)
        self.declare_parameter('wheel_separation', 0.127)

        port = self.get_parameter('port').value
        baudrate = self.get_parameter('baudrate').value
        self.wheel_separation = self.get_parameter('wheel_separation').value

        self.ser = serial.Serial(port, baudrate, timeout=1)
        self.subscription = self.create_subscription(Twist, 'cmd_vel', self.cmd_vel_cb, 10)
        self.get_logger().info(f"Opened {port} at {baudrate} baud. Ready to convert some Twist messages!")

    def cmd_vel_cb(self, msg):
        self.get_logger().info(f"Linear Velocity: {msg.linear.x}, Angular Velocity: {msg.angular.z}")
        left_vel, right_vel = self.wheel_velocities(msg.linear.x, msg.angular.z)
        self.send_wheel_velocities(left_vel, right_vel)

    def wheel_velocities(self, linear_vel, angular_vel):
        half_separation = self.wheel_separation / 2
        return linear_vel - angular_vel * half_separation, linear_vel + angular_vel * half_separation

    def send_wheel_velocities(self, left_vel, right_vel):
        self.ser.write(build_velocity_packet(left_vel, right_vel))
        self.get_logger().info(f"Sent Left Vel: {left_vel:.3f} m/s and Right Vel: {right_vel:.3f} m/s")

    def destroy_node(self):
        if self.ser.is_open:
            self.send_wheel_velocities(0.0, 0.0)
            self.ser.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    bridge = SerialBridgeNode()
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
