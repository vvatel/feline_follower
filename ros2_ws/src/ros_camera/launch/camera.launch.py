from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.launch_context import LaunchContext
from launch.launch_description import LaunchDescription
from launch.substitutions import LaunchConfiguration

from launch_ros.actions import ComposableNodeContainer
from launch_ros.descriptions import ComposableNode

MICROSECONDS_PER_SECOND = 1_000_000

LAUNCH_ARGUMENTS = {
    "camera": ("0", "camera ID or name"),
    "format": ("", "pixel format, auto-selected when empty"),
    "width": ("640", "image width in pixels"),
    "height": ("480", "image height in pixels"),
    "fps": ("15", "frame rate in frames per second"),
    "jpeg_quality": ("80", "JPEG quality (1-100) of the compressed image topic"),
}


def camera_container(context: LaunchContext) -> list:
    fps = int(LaunchConfiguration("fps").perform(context))
    frame_duration_us = MICROSECONDS_PER_SECOND // fps

    camera_node = ComposableNode(
        package="ros_camera",
        plugin="camera::CameraNode",
        parameters=[{
            "camera": LaunchConfiguration("camera"),
            "format": LaunchConfiguration("format"),
            "width": LaunchConfiguration("width"),
            "height": LaunchConfiguration("height"),
            "jpeg_quality": LaunchConfiguration("jpeg_quality"),
            "FrameDurationLimits": [frame_duration_us, frame_duration_us],
            "frame_id": "camera_link",
        }],
        extra_arguments=[{"use_intra_process_comms": True}],
    )

    return [
        ComposableNodeContainer(
            name="camera_container",
            namespace="",
            package="rclcpp_components",
            executable="component_container",
            composable_node_descriptions=[camera_node],
        ),
    ]


def generate_launch_description() -> LaunchDescription:
    declared_arguments = [
        DeclareLaunchArgument(name, default_value=default, description=description)
        for name, (default, description) in LAUNCH_ARGUMENTS.items()
    ]
    return LaunchDescription(declared_arguments + [OpaqueFunction(function=camera_container)])
