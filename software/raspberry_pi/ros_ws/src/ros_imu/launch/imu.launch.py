from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='ros_imu',
            executable='imu_node',
            name='imu_node',
        ),
    ])
