from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


# NOTE(claude): The Uno's USB port and pins 0/1 share one UART. Unplug the Pi's TX wire
# from pin 0 before using USB, or it drowns out the USB commands.
def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='/dev/ttyUSB0'),
        Node(
            package='ros_serial_bridge',
            executable='serial_bridge',
            name='usb_bridge',
            parameters=[{'port': LaunchConfiguration('port')}],
        ),
    ])
