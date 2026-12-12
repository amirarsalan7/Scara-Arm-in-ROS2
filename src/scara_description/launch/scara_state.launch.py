
from pathlib import Path

from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    urdf_file = (
        Path.home()
        / "scara_ws/src/scara_description/urdf/scara.urdf"
    )

    robot_description = urdf_file.read_text(encoding="utf-8").lstrip()
    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            name="robot_state_publisher",
            output="screen",
            parameters=[{
                "robot_description": ParameterValue(
                    robot_description,
                    value_type=str
                )
            }]
        )
    ])
