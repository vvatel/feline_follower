from launch import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

IMU_YAW_RAD = '-1.5708'


def generate_launch_description():
    ekf_config = PathJoinSubstitution([FindPackageShare('ros_launch'), 'config', 'ekf.yaml'])
    return LaunchDescription([
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='imu_mount_publisher',
            arguments=['--yaw', IMU_YAW_RAD,
                       '--frame-id', 'base_link', '--child-frame-id', 'imu_link'],
        ),
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node',
            parameters=[ekf_config],
        ),
    ])
