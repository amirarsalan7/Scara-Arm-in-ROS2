#!/usr/bin/env python3
"""Run a two-board SCARA sorting mission: board_1 -> PASS, board_2 -> REJECT.

Run from ~/scara_ws after sourcing ROS 2 Jazzy and the workspace overlay:
  python3 tools/SCARA_DualPCB_PickPlace.py --dry-run
  python3 tools/SCARA_DualPCB_PickPlace.py --duration 6

The grasp is emulated with Gazebo DetachableJoint (fixed-joint attachment).
The parallel gripper opens/closes for visual/contact behavior; this is not a
force-controlled friction grasp.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import select
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from scara_dh.scara_dh import fk_dh, ik_dh, pose_from_matrix

WS = Path(__file__).resolve().parents[1]
SDF_PATH = WS / "src/scara_workcell/worlds/scara_workcell.sdf"
URDF_PATH = WS / "src/scara_description/urdf/scara.urdf"

ARM_JOINTS = ("joint1", "joint2", "joint3", "joint4")
GRIPPER_JOINTS = ("left_finger_joint", "right_finger_joint")
ARM_ACTION = "/scara_controller/follow_joint_trajectory"
GRIPPER_TOPIC = "/gripper_controller/commands"
WORLD_NAME = "scara_workcell"

# All XYZ targets are expressed in the joint1-centred base_link frame.
# base_link is at world z=+0.200 m.
TRAVEL_Z = -0.060       # q3=0.000 m; maximum safe tool height
APPROACH_Z = -0.090     # q3=0.030 m; intermediate descent
PREGRASP_Z = -0.116     # q3=0.056 m; tool world z=0.084 m
PLACE_Z = -0.114        # q3=0.054 m; tool world z=0.086 m; PCB drops 4 mm
YAW = 0.0
GRIPPER_OPEN = 0.0
GRIPPER_CLOSED = 0.015

MISSION = {
    "board1": {
        "model": "board_1",
        "pick_xy": (-0.470, -0.300),
        "tray": "PASS / tray_healthy",
        "place_xy": (0.300, 0.240),
    },
    "board2": {
        "model": "board_2",
        "pick_xy": (-0.470, 0.000),
        "tray": "REJECT / tray_reject",
        "place_xy": (0.300, -0.240),
    },
}
HOME_POSE = (0.550, 0.000, TRAVEL_Z, YAW)

GZ_ENV = os.environ.copy()
GZ_ENV.setdefault("GZ_PARTITION", "scara_test")
GZ_ENV.setdefault("GZ_IP", "127.0.0.1")


def angular_error(target: float, current: float) -> float:
    return (target - current + math.pi) % (2.0 * math.pi) - math.pi


def choose_solution(candidates, current):
    def cost(q):
        return (
            sum(angular_error(q[i], current[i]) ** 2 for i in (0, 1, 3))
            + 4.0 * (q[2] - current[2]) ** 2
        )
    return min(candidates, key=cost)


def check_workspace_files():
    if not SDF_PATH.is_file() or not URDF_PATH.is_file():
        raise RuntimeError("Run this script from ~/scara_ws/tools after applying the dual-board update.")
    sdf_root = ET.parse(SDF_PATH).getroot()
    world = sdf_root.find("world")
    if world is None:
        raise RuntimeError("Workcell SDF has no world")
    models = {m.get("name"): m for m in world.findall("model")}
    for board, expected_y in (("board_1", -0.300), ("board_2", 0.000)):
        model = models.get(board)
        if model is None:
            raise RuntimeError(f"SDF model {board} is missing")
        pose = [float(v) for v in model.findtext("pose", "").split()]
        if len(pose) != 6 or abs(pose[0] + 0.470) > 1e-6 or abs(pose[1] - expected_y) > 1e-6:
            raise RuntimeError(f"{board} is not in the collision-safe pick position; run SCARA_DualPCB_Apply.py")
        size = tuple(float(v) for v in model.findtext("./link/visual/geometry/box/size", "").split())
        if len(size) != 3 or any(abs(a-b) > 1e-6 for a,b in zip(size, (0.100,0.160,0.020))):
            raise RuntimeError(f"{board} does not have 100x160x20 mm geometry")

    urdf_root = ET.parse(URDF_PATH).getroot()
    plugin_name = "gz::sim::systems::DetachableJoint"
    plugins = [p for p in urdf_root.findall("./gazebo/plugin") if p.get("name") == plugin_name]
    by_child = {p.findtext("child_model"): p for p in plugins}
    for board in ("board_1", "board_2"):
        p = by_child.get(board)
        if p is None:
            raise RuntimeError(f"URDF has no DetachableJoint plugin for {board}; run SCARA_DualPCB_Apply.py")
        if p.findtext("attach_topic") != f"/scara/{board}/attach":
            raise RuntimeError(f"Wrong attach topic for {board}")
        if p.findtext("detach_topic") != f"/scara/{board}/detach":
            raise RuntimeError(f"Wrong detach topic for {board}")
        if p.findtext("output_topic") != f"/scara/{board}/state":
            raise RuntimeError(f"Wrong state topic for {board}")


def dry_run():
    check_workspace_files()
    targets = {
        "board_1 pregrasp": (-0.470, -0.300, PREGRASP_Z, YAW),
        "board_2 pregrasp": (-0.470, 0.000, PREGRASP_Z, YAW),
        "PASS tray place": (0.300, 0.240, PLACE_Z, YAW),
        "REJECT tray place": (0.300, -0.240, PLACE_Z, YAW),
        "travel board_1": (-0.470, -0.300, TRAVEL_Z, YAW),
        "travel board_2": (-0.470, 0.000, TRAVEL_Z, YAW),
        "travel PASS": (0.300, 0.240, TRAVEL_Z, YAW),
        "travel REJECT": (0.300, -0.240, TRAVEL_Z, YAW),
        "HOME": HOME_POSE,
    }
    print("=== SCARA Dual PCB mission dry-run ===")
    for label, pose in targets.items():
        solutions = ik_dh(*pose)
        if not solutions:
            raise RuntimeError(f"IK failed for {label}: {pose}")
        print(f"PASS IK: {label:22s} -> {len(solutions)} solution(s), q3={solutions[0][2]:.3f} m")
    print("PASS layout: board_1 y=-0.300 m, board_2 y=0.000 m; centre spacing 300 mm.")
    print("PASS clearance: board footprint 160 mm in Y; free board-to-board gap 140 mm.")
    print("PASS plugin configuration: independent Attach/Detach/State topics for both boards.")
    print("NOTE: dry-run checks endpoint IK and configured geometry; it does not replace Gazebo collision testing.")


def run_gz(args, timeout=6.0, capture=True, check=True):
    try:
        return subprocess.run(
            ["gz", *args], env=GZ_ENV, text=True, capture_output=capture,
            timeout=timeout, check=check,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Gazebo CLI 'gz' not found. Source the Gazebo / ROS environment first.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Gazebo command timed out: gz {' '.join(args)}") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        raise RuntimeError(f"Gazebo command failed: gz {' '.join(args)}: {detail}") from exc


def wait_for_topics(topics, timeout: float = 20.0):
    """Wait until every required Gazebo Transport topic is advertised."""
    required = tuple(dict.fromkeys(topics))
    deadline = time.monotonic() + timeout
    last_seen = set()
    while time.monotonic() < deadline:
        result = run_gz(["topic", "-l"], timeout=4.0, capture=True, check=False)
        if result.returncode == 0:
            last_seen = set(result.stdout.splitlines())
            missing = [topic for topic in required if topic not in last_seen]
            if not missing:
                return
        else:
            missing = list(required)
        time.sleep(0.35)
    raise RuntimeError(
        "Gazebo DetachableJoint topic preflight failed. Missing topic(s): "
        + ", ".join(missing)
        + ". Confirm that the updated scara_rrpr model was spawned in the "
          "same GZ_PARTITION and inspect ~/scara-workcell-server.log."
    )


def wait_for_topic(topic: str, timeout: float = 15.0):
    wait_for_topics((topic,), timeout=timeout)


def publish_empty(topic: str):
    wait_for_topic(topic)
    result = run_gz(
        ["topic", "-t", topic, "-m", "gz.msgs.Empty", "-p", " "],
        timeout=5.0, capture=True, check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Could not publish Empty to {topic}: {result.stderr or result.stdout}")
    print(f"  Gazebo command sent: {topic}")


def _start_state_monitor(state_topic: str):
    """Subscribe before issuing a command; Gazebo state messages are not latched."""
    proc = subprocess.Popen(
        ["gz", "topic", "-e", "-t", state_topic],
        env=GZ_ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=False, bufsize=0,
    )
    # Give the transport subscriber time to connect before publishing a command.
    time.sleep(0.50)
    if proc.poll() is not None:
        output = b"" if proc.stdout is None else proc.stdout.read()
        raise RuntimeError(
            f"Gazebo state monitor could not start for {state_topic}: "
            f"{output.decode('utf-8', errors='replace')[-500:]}"
        )
    return proc


def _stop_state_monitor(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=1.0)


def _read_state_from_process(proc, timeout: float, expected: str):
    """Wait for a state transition emitted after the command is sent."""
    deadline = time.monotonic() + timeout
    buffer = ""
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Gazebo state monitor exited early: {buffer[-500:]}")
        ready, _, _ = select.select([proc.stdout], [], [], 0.20)
        if not ready:
            continue
        chunk = os.read(proc.stdout.fileno(), 4096)
        if not chunk:
            continue
        buffer += chunk.decode("utf-8", errors="replace")
        states = re.findall(r"\b(attached|detached)\b", buffer.lower())
        if expected in states:
            return expected
    raise RuntimeError(
        f"No '{expected}' state transition was received within {timeout:.1f}s. "
        "Gazebo Sim 8 publishes this state topic only when the attachment "
        "actually changes; it does not replay the current state to a new "
        "subscriber. The board may already be in the requested state. If this "
        "was the startup Preflight Detach and you have verified that both "
        "boards are already detached in this same World, continue a single-board "
        "mission with --skip-preflight-detach. Otherwise restart the World and "
        "respawn the robot. Also confirm that Gazebo is unpaused."
        f" Monitor output: {buffer[-500:]}"
    )


def change_attachment(board: str, action: str, expected: str, timeout: float = 10.0):
    """Subscribe first, issue the transition, then wait for its state event."""
    state_topic = f"/scara/{board}/state"
    action_topic = f"/scara/{board}/{action}"
    wait_for_topic(state_topic)
    wait_for_topic(action_topic)
    proc = _start_state_monitor(state_topic)
    try:
        # IMPORTANT: never wait for an initial state before sending the command.
        # In Gazebo Sim 8 the initial 'attached' event is emitted during spawn
        # and is not latched; a late subscriber will otherwise wait forever.
        publish_empty(action_topic)
        observed = _read_state_from_process(proc, timeout=timeout, expected=expected)
        if observed != expected:
            raise RuntimeError(f"{board} did not reach state {expected}")
        print(f"  PASS: {board} -> {expected}")
    finally:
        _stop_state_monitor(proc)


class DualPickPlaceNode(Node):
    def __init__(self):
        super().__init__("scara_dual_pcb_pick_place")
        self.joint_state = {}
        self.joint_state_generation = 0
        self.create_subscription(JointState, "/joint_states", self._joint_state_cb, 30)
        self.gripper_pub = self.create_publisher(Float64MultiArray, GRIPPER_TOPIC, 10)
        self.arm_client = ActionClient(self, FollowJointTrajectory, ARM_ACTION)

    def _joint_state_cb(self, msg):
        self.joint_state = dict(zip(msg.name, msg.position))
        if all(name in self.joint_state for name in (*ARM_JOINTS, *GRIPPER_JOINTS)):
            self.joint_state_generation += 1

    def spin_until(self, predicate, timeout: float, description: str):
        deadline = time.monotonic() + timeout
        while rclpy.ok() and time.monotonic() < deadline:
            if predicate():
                return
            rclpy.spin_once(self, timeout_sec=0.10)
        raise RuntimeError(f"Timed out waiting for {description}")

    def wait_arm_state(self, timeout=12.0):
        self.spin_until(lambda: all(n in self.joint_state for n in ARM_JOINTS), timeout, "/joint_states for joint1..joint4")
        return tuple(float(self.joint_state[n]) for n in ARM_JOINTS)

    def wait_gripper_state(self, timeout=8.0):
        self.spin_until(lambda: all(n in self.joint_state for n in GRIPPER_JOINTS), timeout, "/joint_states for both finger joints")

    def current_pose(self):
        joints = self.wait_arm_state()
        return pose_from_matrix(fk_dh(joints))

    def wait_for_joint_target(
        self,
        target,
        timeout: float = 10.0,
        angular_tolerance: float = 0.005,
        linear_tolerance: float = 0.001,
        stable_for: float = 0.30,
    ):
        """Require fresh joint-state samples close to target and stable over time.

        The previous 0.025 rad acceptance band could permit centimetre-scale
        Cartesian errors on a 750 mm arm, then conflict with the FK check.
        """
        deadline = time.monotonic() + timeout
        last_generation = self.joint_state_generation
        stable_since = None
        last_measured = None
        last_errors = None

        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.joint_state_generation == last_generation:
                continue
            last_generation = self.joint_state_generation
            if not all(name in self.joint_state for name in ARM_JOINTS):
                continue

            measured = tuple(float(self.joint_state[name]) for name in ARM_JOINTS)
            errors = (
                abs(angular_error(target[0], measured[0])),
                abs(angular_error(target[1], measured[1])),
                abs(target[2] - measured[2]),
                abs(angular_error(target[3], measured[3])),
            )
            last_measured, last_errors = measured, errors
            within = (
                errors[0] <= angular_tolerance
                and errors[1] <= angular_tolerance
                and errors[2] <= linear_tolerance
                and errors[3] <= angular_tolerance
            )
            now = time.monotonic()
            if within:
                if stable_since is None:
                    stable_since = now
                elif now - stable_since >= stable_for:
                    return measured
            else:
                stable_since = None

        if last_measured is None:
            raise RuntimeError("No fresh /joint_states received after trajectory completion")
        raise RuntimeError(
            "Trajectory action completed, but measured joints did not settle within "
            f"tolerance. commanded={tuple(round(v, 5) for v in target)}, "
            f"measured={tuple(round(v, 5) for v in last_measured)}, "
            f"absolute_errors={tuple(round(v, 5) for v in last_errors)}. "
            "Check controller state, Gazebo pause state, and joint limits."
        )

    def command_gripper(self, position: float):
        if not 0.0 <= position <= GRIPPER_CLOSED:
            raise ValueError("Gripper command must be in [0.0, 0.015] m")
        self.wait_gripper_state()
        self.spin_until(lambda: self.count_subscribers(GRIPPER_TOPIC) > 0, 8.0, f"subscriber on {GRIPPER_TOPIC}")
        msg = Float64MultiArray()
        msg.data = [position, position]
        self.gripper_pub.publish(msg)
        tolerance = 0.0015
        self.spin_until(
            lambda: all(abs(float(self.joint_state[n]) - position) <= tolerance for n in GRIPPER_JOINTS),
            8.0, f"both fingers to reach {position:.4f} m",
        )
        measured = tuple(round(float(self.joint_state[n]), 4) for n in GRIPPER_JOINTS)
        print(f"  Gripper measured positions: {measured}")

    def move_to_pose(self, pose, duration: int, label: str):
        current = self.wait_arm_state()
        candidates = ik_dh(*pose)
        if not candidates:
            raise RuntimeError(f"IK has no joint-limit-valid solution for {label}: {pose}")
        target = choose_solution(candidates, current)
        if not self.arm_client.wait_for_server(timeout_sec=8.0):
            raise RuntimeError(f"Action server unavailable: {ARM_ACTION}")

        goal = FollowJointTrajectory.Goal()
        goal.trajectory = JointTrajectory()
        goal.trajectory.joint_names = list(ARM_JOINTS)
        point = JointTrajectoryPoint()
        point.positions = [float(v) for v in target]
        point.time_from_start.sec = int(duration)
        goal.trajectory.points = [point]

        send_future = self.arm_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future, timeout_sec=12.0)
        if not send_future.done():
            raise RuntimeError(f"Timed out sending trajectory for {label}")
        handle = send_future.result()
        if handle is None or not handle.accepted:
            raise RuntimeError(f"Trajectory rejected for {label}")

        result_future = handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=float(duration) + 15.0)
        if not result_future.done():
            raise RuntimeError(f"Trajectory timed out for {label}")
        response = result_future.result()
        if response is None or response.result.error_code != FollowJointTrajectory.Result.SUCCESSFUL:
            code = None if response is None else response.result.error_code
            detail = "no result" if response is None else response.result.error_string
            raise RuntimeError(f"Trajectory failed for {label}: code={code}, {detail}")

        # Do not accept the controller result alone. Wait for fresh JointState
        # samples to converge tightly and remain stable before computing FK.
        measured = self.wait_for_joint_target(
            target,
            timeout=max(10.0, float(duration) + 4.0),
            angular_tolerance=0.005,
            linear_tolerance=0.001,
            stable_for=0.30,
        )
        actual = pose_from_matrix(fk_dh(measured))
        position_error = math.sqrt(sum((actual[i] - pose[i]) ** 2 for i in range(3)))
        yaw_error = abs(angular_error(pose[3], actual[3]))
        if position_error > 0.010 or yaw_error > 0.020:
            raise RuntimeError(
                f"Measured FK missed {label}: target_pose={tuple(round(v, 5) for v in pose)}, "
                f"measured_joints={tuple(round(v, 5) for v in measured)}, "
                f"measured_pose={tuple(round(v, 5) for v in actual)}, "
                f"position_error={position_error:.4f} m, yaw_error={yaw_error:.4f} rad. "
                "The robot reached the trajectory action result but the measured FK "
                "does not match the requested TCP pose; do not continue to grasp."
            )
        print(
            f"  PASS motion: {label}; joints={tuple(round(v, 4) for v in measured)}; "
            f"measured FK={tuple(round(v, 4) for v in actual)}; "
            f"position_error={position_error * 1000:.1f} mm"
        )
        return actual

    def raise_to_travel(self, duration: int):
        actual = self.current_pose()
        if actual[2] < TRAVEL_Z - 0.002:
            self.move_to_pose((actual[0], actual[1], TRAVEL_Z, actual[3]), duration, "vertical raise to travel height")

    def run_one_board(self, key: str, duration: int):
        cfg = MISSION[key]
        board = cfg["model"]
        px, py = cfg["pick_xy"]
        dx, dy = cfg["place_xy"]
        print("\n" + "=" * 68)
        print(f"START {board}: pick=({px:.3f}, {py:.3f}) -> {cfg['tray']} at ({dx:.3f}, {dy:.3f})")
        print("=" * 68)

        self.command_gripper(GRIPPER_OPEN)
        self.raise_to_travel(duration)
        self.move_to_pose((px, py, TRAVEL_Z, YAW), duration, f"{board} high transit above pick")
        self.move_to_pose((px, py, APPROACH_Z, YAW), duration, f"{board} vertical approach")
        self.move_to_pose((px, py, PREGRASP_Z, YAW), duration, f"{board} pregrasp")

        change_attachment(board, "attach", "attached")
        self.command_gripper(GRIPPER_CLOSED)
        self.move_to_pose((px, py, TRAVEL_Z, YAW), duration, f"{board} vertical lift")

        # All XY transfer occurs at the highest available tool height.
        self.move_to_pose((dx, dy, TRAVEL_Z, YAW), duration, f"{board} high transit to {cfg['tray']}")
        self.move_to_pose((dx, dy, APPROACH_Z, YAW), duration, f"{board} tray approach")
        self.move_to_pose((dx, dy, PLACE_Z, YAW), duration, f"{board} place height")

        self.command_gripper(GRIPPER_OPEN)
        time.sleep(0.25)
        change_attachment(board, "detach", "detached")
        time.sleep(1.0)  # allow the 4 mm placement drop to settle on the tray floor
        self.move_to_pose((dx, dy, TRAVEL_Z, YAW), duration, f"{board} retreat from tray")
        print(f"PASS: {board} placed in {cfg['tray']}")

    def run_mission(self, selected: str, duration: int, skip_preflight_detach: bool = False):
        self.wait_arm_state()
        self.wait_gripper_state()
        print("Initial measured joints:", tuple(round(v, 4) for v in self.wait_arm_state()))

        print("\nPreflight: checking both DetachableJoint plugins...")
        required_topics = [
            f"/scara/{board}/{suffix}"
            for board in ("board_1", "board_2")
            for suffix in ("attach", "detach", "state")
        ]
        wait_for_topics(required_topics, timeout=20.0)
        print("  PASS: all six Attach/Detach/State topics are advertised.")

        if skip_preflight_detach:
            print(
                "Preflight: SKIPPED initial Detach commands. "
                "Assuming both boards are already detached in this same Gazebo world."
            )
        else:
            print("Preflight: detach both boards from the automatic Gazebo startup joints...")
            change_attachment("board_1", "detach", "detached")
            change_attachment("board_2", "detach", "detached")
        self.command_gripper(GRIPPER_OPEN)
        self.raise_to_travel(duration)

        order = ("board1", "board2") if selected == "all" else (selected,)
        for key in order:
            self.run_one_board(key, duration)

        self.move_to_pose(HOME_POSE, duration, "final HOME pose")
        print("\n" + "=" * 68)
        print("MISSION COMPLETE")
        if selected in ("all", "board1"):
            print("  board_1 -> PASS / tray_healthy")
        else:
            print("  board_1 -> skipped by request")
        if selected in ("all", "board2"):
            print("  board_2 -> REJECT / tray_reject")
        else:
            print("  board_2 -> skipped by request")
        print("  gripper open; both DetachableJoint states should be detached")
        print("=" * 68)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=int, default=6, help="Seconds per arm trajectory (2..30; default 6)")
    parser.add_argument("--only", choices=("all", "board1", "board2"), default="all", help="Run the full two-board sequence or one board only")
    parser.add_argument("--dry-run", action="store_true", help="Check layout and project IK endpoints without moving the robot")
    parser.add_argument(
        "--skip-preflight-detach",
        action="store_true",
        help="Skip the two startup Detach transitions when continuing in the same world after a previous Preflight",
    )
    args = parser.parse_args()
    if args.skip_preflight_detach and args.only == "all":
        parser.error("--skip-preflight-detach is only for a single-board continuation; do not use it with --only all")
    if not 2 <= args.duration <= 30:
        parser.error("--duration must be between 2 and 30 seconds")

    try:
        if args.dry_run:
            dry_run()
            return 0
        check_workspace_files()
        rclpy.init()
        node = DualPickPlaceNode()
        try:
            node.run_mission(args.only, args.duration, args.skip_preflight_detach)
        finally:
            node.destroy_node()
            # rclpy may already have shut its context down after Ctrl-C.
            # Guarding this call prevents the secondary rcl_shutdown error.
            if rclpy.ok():
                rclpy.shutdown()
        return 0
    except KeyboardInterrupt:
        print("\nMISSION INTERRUPTED by user", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Safety note: the script stops at the current pose and does not auto-detach a possibly held PCB.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
