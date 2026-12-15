#!/usr/bin/env python3
"""Phase 4 controls for SCARA / orange board_2 in Gazebo Sim 8.15.

Commands:
  topics          list relevant Gazebo Transport topics
  status          stream attached/detached state (Ctrl+C to stop)
  startup-detach  detach the automatic startup joint before moving the robot
  pregrasp        open gripper and move tool_link around board_2
  attach          attach board_2 to tool_link (only at the verified pregrasp pose)
  close           close both fingers
  lift            lift the attached board by 40 mm
  open            open both fingers
  release         open fingers, then detach board_2

Run after sourcing ROS 2 Jazzy and ~/scara_ws/install/setup.bash.
"""
import argparse
import math
import os
import subprocess
import sys
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from scara_dh.scara_dh import fk_dh, ik_dh, pose_from_matrix


JOINT_NAMES = ("joint1", "joint2", "joint3", "joint4")
GRIPPER_NAMES = ("left_finger_joint", "right_finger_joint")
ACTION_NAME = "/scara_controller/follow_joint_trajectory"
GRIPPER_COMMAND_TOPIC = "/gripper_controller/commands"

WORLD_NAME = "scara_workcell"
ROBOT_NAME = "scara_rrpr"
DETACH_TOPIC = "/scara/board_2/detach"
ATTACH_TOPIC = "/scara/board_2/attach"
STATE_TOPIC = "/scara/board_2/state"

# D-H frame: z is relative to base_link, not Gazebo world.
# With base_link at world z=0.20:
# pregrasp tool world z = 0.084 m; lift tool world z = 0.124 m.
PREGRASP_POSE = (-0.470, 0.000, -0.116, 0.0)
LIFT_POSE = (-0.470, 0.000, -0.076, 0.0)

GZ_ENV = os.environ.copy()
GZ_ENV.setdefault("GZ_PARTITION", "scara_test")
GZ_ENV.setdefault("GZ_IP", "127.0.0.1")


def angular_error(target, current):
    return (target - current + math.pi) % (2.0 * math.pi) - math.pi


def choose_solution(candidates, current):
    def cost(q):
        return (
            sum(angular_error(q[i], current[i]) ** 2 for i in (0, 1, 3))
            + 4.0 * (q[2] - current[2]) ** 2
        )
    return min(candidates, key=cost)


def run_gz(args, capture=False, check=True):
    return subprocess.run(
        ["gz", *args],
        env=GZ_ENV,
        text=True,
        capture_output=capture,
        check=check,
    )


def wait_for_gz_topic(topic, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = run_gz(["topic", "-l"], capture=True, check=False)
        if result.returncode == 0 and topic in result.stdout:
            return
        time.sleep(0.4)
    raise RuntimeError(
        f"Gazebo topic {topic} was not discovered. "
        "Check GZ_PARTITION, robot Spawn, and the Gazebo server log."
    )


def publish_empty(topic):
    wait_for_gz_topic(STATE_TOPIC)
    result = run_gz(
        ["topic", "-t", topic, "-m", "gz.msgs.Empty", "-p", " "],
        capture=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Could not publish to {topic}: {result.stderr or result.stdout}"
        )
    print(f"Sent gz.msgs.Empty to {topic}")


class Phase4Node(Node):
    def __init__(self):
        super().__init__("scara_phase4_attach_detach")
        self.state = {}
        self.create_subscription(JointState, "/joint_states", self._state_cb, 20)
        self.gripper_pub = self.create_publisher(
            Float64MultiArray, GRIPPER_COMMAND_TOPIC, 10
        )
        self.trajectory_client = ActionClient(
            self, FollowJointTrajectory, ACTION_NAME
        )

    def _state_cb(self, message):
        self.state = dict(zip(message.name, message.position))

    def spin_until(self, predicate, timeout, description):
        deadline = time.monotonic() + timeout
        while rclpy.ok() and time.monotonic() < deadline:
            if predicate():
                return
            rclpy.spin_once(self, timeout_sec=0.1)
        raise RuntimeError(f"Timed out waiting for {description}")

    def wait_for_arm_state(self):
        self.spin_until(
            lambda: all(name in self.state for name in JOINT_NAMES),
            12.0,
            "/joint_states for joint1..joint4",
        )
        return tuple(float(self.state[n]) for n in JOINT_NAMES)

    def wait_for_gripper_state(self):
        self.spin_until(
            lambda: all(name in self.state for name in GRIPPER_NAMES),
            8.0,
            "/joint_states for both finger joints",
        )

    def command_gripper(self, position):
        if not 0.0 <= position <= 0.015:
            raise ValueError("Gripper position must be in [0.0, 0.015] m")
        self.wait_for_gripper_state()
        self.spin_until(
            lambda: self.count_subscribers(GRIPPER_COMMAND_TOPIC) > 0,
            8.0,
            f"subscriber on {GRIPPER_COMMAND_TOPIC}",
        )
        message = Float64MultiArray()
        message.data = [float(position), float(position)]
        self.gripper_pub.publish(message)

        tolerance = 0.0015
        self.spin_until(
            lambda: all(
                abs(float(self.state[n]) - position) <= tolerance
                for n in GRIPPER_NAMES
            ),
            7.0,
            f"both fingers to reach {position:.4f} m",
        )
        print(
            "Measured gripper positions:",
            tuple(round(float(self.state[n]), 4) for n in GRIPPER_NAMES),
        )

    def move_to_pose(self, pose, duration):
        current = self.wait_for_arm_state()
        candidates = ik_dh(*pose)
        if not candidates:
            raise RuntimeError(f"Target is outside IK/joint limits: {pose}")
        target = choose_solution(candidates, current)

        if not self.trajectory_client.wait_for_server(timeout_sec=8.0):
            raise RuntimeError(f"Action server unavailable: {ACTION_NAME}")

        goal = FollowJointTrajectory.Goal()
        goal.trajectory = JointTrajectory()
        goal.trajectory.joint_names = list(JOINT_NAMES)
        point = JointTrajectoryPoint()
        point.positions = [float(v) for v in target]
        point.time_from_start.sec = int(duration)
        goal.trajectory.points = [point]
        future = self.trajectory_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future, timeout_sec=10.0)
        handle = future.result()
        if handle is None or not handle.accepted:
            raise RuntimeError("Trajectory goal was rejected by scara_controller.")

        result_future = handle.get_result_async()
        rclpy.spin_until_future_complete(
            self, result_future, timeout_sec=float(duration) + 12.0
        )
        response = result_future.result()
        if response is None:
            raise RuntimeError("No response from FollowJointTrajectory.")
        if response.result.error_code != FollowJointTrajectory.Result.SUCCESSFUL:
            raise RuntimeError(
                "Trajectory failed: code={} message={}".format(
                    response.result.error_code, response.result.error_string
                )
            )

        # Refresh measured joint state after motion.
        self.wait_for_arm_state()
        for _ in range(4):
            rclpy.spin_once(self, timeout_sec=0.1)
        measured = tuple(float(self.state[n]) for n in JOINT_NAMES)
        actual_pose = pose_from_matrix(fk_dh(measured))
        print("Commanded joints:", tuple(round(v, 5) for v in target))
        print("Measured FK pose:", tuple(round(v, 5) for v in actual_pose))
        return actual_pose

    def verify_pregrasp_and_open(self):
        self.wait_for_arm_state()
        self.wait_for_gripper_state()
        actual = pose_from_matrix(
            fk_dh(tuple(float(self.state[n]) for n in JOINT_NAMES))
        )
        expected = PREGRASP_POSE
        xyz_error = math.sqrt(sum((actual[i] - expected[i]) ** 2 for i in range(3)))
        yaw_error = abs(angular_error(expected[3], actual[3]))
        if xyz_error > 0.008 or yaw_error > 0.06:
            raise RuntimeError(
                "Robot is not at board_2 pregrasp. "
                f"Measured FK={tuple(round(v, 4) for v in actual)}, "
                f"expected={expected}. Run 'pregrasp' first."
            )
        finger_positions = [float(self.state[n]) for n in GRIPPER_NAMES]
        if max(abs(v) for v in finger_positions) > 0.002:
            raise RuntimeError(
                f"Fingers are not open: {finger_positions}. Run 'open' first."
            )


def with_ros_node(callback):
    rclpy.init()
    node = Phase4Node()
    try:
        callback(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def cmd_pregrasp(node, duration):
    print("Opening gripper before approaching board_2...")
    node.command_gripper(0.0)
    print("Moving to board_2 pregrasp pose:", PREGRASP_POSE)
    node.move_to_pose(PREGRASP_POSE, duration)
    print("PASS: pregrasp reached. Fingers are open; do not attach until status is detached.")


def cmd_attach(node):
    node.verify_pregrasp_and_open()
    publish_empty(ATTACH_TOPIC)
    print("Attach request sent. Monitor the state topic for 'attached'.")


def cmd_lift(node, duration):
    node.wait_for_gripper_state()
    values = [float(node.state[n]) for n in GRIPPER_NAMES]
    if min(values) < 0.012:
        raise RuntimeError(
            f"Gripper is not closed (measured {values}). Run 'close' after attach."
        )
    print("Lifting attached board_2 by 40 mm...")
    node.move_to_pose(LIFT_POSE, duration)
    print("PASS: lift trajectory completed. Verify board_2 follows the tool in Gazebo.")


def cmd_release(node):
    print("Opening fingers before Detach (required to avoid parent-child contact)...")
    node.command_gripper(0.0)
    time.sleep(0.5)
    publish_empty(DETACH_TOPIC)
    print("Detach request sent. Monitor the state topic for 'detached'.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "topics", "status", "startup-detach",
            "pregrasp", "attach", "close", "lift", "open", "release",
        ),
    )
    parser.add_argument(
        "--duration", type=int, default=6,
        help="Trajectory duration in seconds for pregrasp/lift (default: 6)",
    )
    args = parser.parse_args()

    if args.duration < 2 or args.duration > 30:
        parser.error("--duration must be between 2 and 30 seconds")

    try:
        if args.command == "topics":
            result = run_gz(["topic", "-l"], capture=True, check=False)
            if result.returncode != 0:
                raise RuntimeError(result.stderr or "gz topic -l failed")
            matches = [
                line for line in result.stdout.splitlines()
                if "/scara/board_2/" in line
            ]
            print("\n".join(matches) if matches else
                  "No board_2 plugin topics found. Check plugin loading.")
            return 0

        if args.command == "status":
            print(f"Streaming {STATE_TOPIC}; press Ctrl+C to stop.")
            run_gz(["topic", "-e", "-t", STATE_TOPIC], capture=False, check=False)
            return 0

        if args.command == "startup-detach":
            wait_for_gz_topic(STATE_TOPIC)
            print(
                "IMPORTANT: the Gazebo 8 plugin starts attached.\n"
                "Keep the 'status' terminal open and wait until it displays "
                "'attached'.\n"
                "Do not press Enter before that first 'attached' state appears."
            )
            try:
                input("Press Enter to send the one-time startup Detach...")
            except EOFError:
                raise RuntimeError(
                    "Interactive confirmation is required. Run this command "
                    "from a terminal after the status monitor shows 'attached'."
                )
            publish_empty(DETACH_TOPIC)
            print(
                "Startup detach sent. Verify that the status monitor now shows "
                "'detached'. Do this before moving the robot."
            )
            return 0

        if args.command == "pregrasp":
            with_ros_node(lambda node: cmd_pregrasp(node, args.duration))
        elif args.command == "attach":
            with_ros_node(cmd_attach)
        elif args.command == "close":
            with_ros_node(lambda node: node.command_gripper(0.015))
        elif args.command == "lift":
            with_ros_node(lambda node: cmd_lift(node, args.duration))
        elif args.command == "open":
            with_ros_node(lambda node: node.command_gripper(0.0))
        elif args.command == "release":
            with_ros_node(cmd_release)

    except KeyboardInterrupt:
        print("\nStopped by user.", file=sys.stderr)
        return 130
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
