from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def include_launch_file(package, launch_file):
    launch_file_path = PathJoinSubstitution([FindPackageShare(package), 'launch', launch_file])
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(launch_file_path))


def generate_launch_description():
    return LaunchDescription([
        include_launch_file('ros_serial_bridge', 'uart_bridge.launch.py'),
        include_launch_file('ros_imu', 'imu.launch.py'),
        include_launch_file('ros_launch', 'odometry.launch.py'),
        include_launch_file('ros_camera', 'camera.launch.py'),
    ])
