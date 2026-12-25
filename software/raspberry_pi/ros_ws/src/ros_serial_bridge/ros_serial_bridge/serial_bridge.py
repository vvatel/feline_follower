import math

import rclpy
import serial
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter

from ros_serial_bridge.packets import TickPacketParser, build_velocity_packet
from ros_serial_bridge.wheel_odometry import WheelOdometry

SERIAL_POLL_PERIOD_S = 0.01
UNMEASURED_VARIANCE = 1e6


def diagonal_covariance(x, y, yaw):
    diagonal = [x, y, UNMEASURED_VARIANCE, UNMEASURED_VARIANCE, UNMEASURED_VARIANCE, yaw]
    return [diagonal[row] if row == col else 0.0 for row in range(6) for col in range(6)]


POSE_COVARIANCE = diagonal_covariance(x=0.01, y=0.01, yaw=0.1)
TWIST_COVARIANCE = diagonal_covariance(x=0.0004, y=0.0004, yaw=0.25)


class SerialBridgeNode(Node):

    def __init__(self):
        super().__init__('serial_bridge')
        self.declare_parameter('port', Parameter.Type.STRING)
        self.declare_parameter('baudrate', 57600)
        self.declare_parameter('wheel_separation', 0.127)
        self.declare_parameter('wheel_diameter', 0.062)
        self.declare_parameter('ticks_per_rev', 1080)

        port = self.get_parameter('port').value
        baudrate = self.get_parameter('baudrate').value
        self.wheel_separation = self.get_parameter('wheel_separation').value

        self.ser = serial.Serial(port, baudrate, timeout=1)
        self.subscription = self.create_subscription(Twist, 'cmd_vel', self.cmd_vel_cb, 10)

        self.parser = TickPacketParser()
        self.odometry = WheelOdometry(
            self.wheel_separation,
            self.get_parameter('wheel_diameter').value,
            self.get_parameter('ticks_per_rev').value,
        )
        self.odom_publisher = self.create_publisher(Odometry, 'wheel/odom', 10)
        self.read_timer = self.create_timer(SERIAL_POLL_PERIOD_S, self.read_ticks)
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

    def read_ticks(self):
        tick_totals = self.parser.feed(self.ser.read(self.ser.in_waiting))
        if tick_totals:
            self.odometry.update(tick_totals)
            self.publish_odometry()

    def publish_odometry(self):
        msg = Odometry()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'odom'
        msg.child_frame_id = 'base_link'
        msg.pose.pose.position.x = self.odometry.x
        msg.pose.pose.position.y = self.odometry.y
        msg.pose.pose.orientation.z = math.sin(self.odometry.heading / 2)
        msg.pose.pose.orientation.w = math.cos(self.odometry.heading / 2)
        msg.pose.covariance = POSE_COVARIANCE
        msg.twist.twist.linear.x = self.odometry.linear_vel
        msg.twist.twist.angular.z = self.odometry.angular_vel
        msg.twist.covariance = TWIST_COVARIANCE
        self.odom_publisher.publish(msg)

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
