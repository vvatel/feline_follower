import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from smbus import SMBus

from ros_imu.mpu6500 import Mpu6500, gyro_bias_if_still

PUBLISH_PERIOD_S = 0.02
CALIBRATION_SAMPLES = 100
ANGULAR_VELOCITY_VARIANCE = 1e-4
ACCELERATION_VARIANCE = 1e-2
ORIENTATION_NOT_PROVIDED = [-1.0] + [0.0] * 8


def diagonal_covariance(variance):
    return [variance if row == col else 0.0 for row in range(3) for col in range(3)]


class ImuNode(Node):

    def __init__(self):
        super().__init__('imu_node')
        self.declare_parameter('i2c_bus', 1)
        self.declare_parameter('i2c_address', 0x68)
        self.declare_parameter('frame_id', 'imu_link')

        self.frame_id = self.get_parameter('frame_id').value
        bus = SMBus(self.get_parameter('i2c_bus').value)
        self.imu = Mpu6500(bus, self.get_parameter('i2c_address').value)
        self.gyro_bias = None
        self.calibration_samples = []

        self.publisher = self.create_publisher(Imu, 'imu/data_raw', 10)
        self.timer = self.create_timer(PUBLISH_PERIOD_S, self.read_imu)
        self.get_logger().info('Calibrating the gyro. Keep the robot still!')

    def read_imu(self):
        try:
            reading = self.imu.read()
        except OSError as error:
            self.get_logger().warning(f'IMU read failed: {error}', throttle_duration_sec=1.0)
            return

        if self.gyro_bias is None:
            self.calibrate(reading)
        else:
            self.publish(reading)

    def calibrate(self, reading):
        self.calibration_samples.append(reading.angular_velocity)
        if len(self.calibration_samples) < CALIBRATION_SAMPLES:
            return
        self.gyro_bias = gyro_bias_if_still(self.calibration_samples)
        self.calibration_samples = []
        if self.gyro_bias is None:
            self.get_logger().warning('The robot moved during gyro calibration. Trying again.')
        else:
            self.get_logger().info('Gyro calibrated. Publishing IMU readings.')

    def publish(self, reading):
        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.orientation_covariance = ORIENTATION_NOT_PROVIDED
        acceleration = msg.linear_acceleration
        acceleration.x, acceleration.y, acceleration.z = reading.acceleration
        msg.linear_acceleration_covariance = diagonal_covariance(ACCELERATION_VARIANCE)
        angular_velocity = msg.angular_velocity
        angular_velocity.x, angular_velocity.y, angular_velocity.z = (
            rate - bias for rate, bias in zip(reading.angular_velocity, self.gyro_bias))
        msg.angular_velocity_covariance = diagonal_covariance(ANGULAR_VELOCITY_VARIANCE)
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    imu_node = ImuNode()
    try:
        rclpy.spin(imu_node)
    except KeyboardInterrupt:
        pass
    finally:
        imu_node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
