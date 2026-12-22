from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='/dev/ttyAMA0'),
        Node(
            package='ros_serial_bridge',
            executable='serial_bridge',
            name='uart_bridge',
            parameters=[{'port': LaunchConfiguration('port')}],
        ),
    ])
