from pathlib import Path

from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    urdf_file = (
        Path.home()
        / "scara_ws/src/scara_description/urdf/scara_.urdf"
    )

    if not urdf_file.is_file():
        raise FileNotFoundError(
            f"Sample URDF was not found: {urdf_file}"
        )

    robot_description = urdf_file.read_text(encoding="utf-8").lstrip()
    description_parameter = ParameterValue(
        robot_description,
        value_type=str,
    )

    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            name="scara_sample_robot_state_publisher",
            output="screen",
            parameters=[{
                "robot_description": description_parameter,
            }],
        ),
        Node(
            package="joint_state_publisher_gui",
            executable="joint_state_publisher_gui",
            name="scara_sample_joint_state_publisher_gui",
            output="screen",
            parameters=[{
                "robot_description": description_parameter,
            }],
        ),
    ])
