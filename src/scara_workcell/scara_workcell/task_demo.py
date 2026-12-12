"""SCARA workcell, milestone 1: visualize pose targets and move the robot.

No grasping/attaching is performed yet. The orange part remains on the pick pad.
Requires the separately running gz_ros2_control controller and scara_dh package.
"""
import argparse
import math
import subprocess
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from sensor_msgs.msg import JointState
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from scara_dh.scara_dh import fk_dh, ik_dh, pose_from_matrix
from .waypoints import WAYPOINTS


JOINT_NAMES = ('joint1', 'joint2', 'joint3', 'joint4')
ACTION_NAME = '/scara_controller/follow_joint_trajectory'
WORLD_NAME = 'scara_workcell'


def shortest_angular_error(target, current):
    return (target - current + math.pi) % (2.0 * math.pi) - math.pi


def choose_solution(candidates, current):
    """Minimize displacement from measured joints; consider angular periodicity."""
    def cost(q):
        return sum(shortest_angular_error(q[i], current[i]) ** 2 for i in (0, 1, 3)) + (
            4.0 * (q[2] - current[2]) ** 2
        )
    return min(candidates, key=cost)


class ScaraMotionClient(Node):
    def __init__(self):
        super().__init__('scara_workcell_demo')
        self._current = None
        self.create_subscription(JointState, '/joint_states', self._state_callback, 10)
        self._client = ActionClient(self, FollowJointTrajectory, ACTION_NAME)

    def _state_callback(self, message):
        indexed = dict(zip(message.name, message.position))
        if all(name in indexed for name in JOINT_NAMES):
            self._current = tuple(float(indexed[name]) for name in JOINT_NAMES)

    def wait_for_state(self, seconds=10.0):
        deadline = time.monotonic() + seconds
        while self._current is None and time.monotonic() < deadline and rclpy.ok():
            rclpy.spin_once(self, timeout_sec=0.25)
        if self._current is None:
            raise RuntimeError('No /joint_states from broadcaster. Check that it is active.')
        return self._current

    def send_joint_target(self, target, duration_sec=5):
        goal = FollowJointTrajectory.Goal()
        goal.trajectory = JointTrajectory()
        goal.trajectory.joint_names = list(JOINT_NAMES)
        point = JointTrajectoryPoint()
        point.positions = [float(value) for value in target]
        point.time_from_start.sec = int(duration_sec)
        goal.trajectory.points = [point]

        future = self._client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future)
        handle = future.result()
        if handle is None or not handle.accepted:
            raise RuntimeError('Trajectory goal rejected by scara_controller.')

        result_future = handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        response = result_future.result()
        if response is None:
            raise RuntimeError('No response from FollowJointTrajectory.')
        if response.result.error_code != FollowJointTrajectory.Result.SUCCESSFUL:
            raise RuntimeError(
                'Trajectory failed: code={} message={}'.format(
                    response.result.error_code, response.result.error_string
                )
            )
        # Process fresh joint states, rather than assuming commanded == actual.
        for _ in range(4):
            rclpy.spin_once(self, timeout_sec=0.1)
        return self._current


def show_target_marker(pose):
    """Best-effort marker movement using Gazebo Harmonic UserCommands."""
    x, y, z_base, yaw = pose
    # Gazebo set_pose uses WORLD coordinates; IK uses joint1-centered base_link.
    # world_to_base has translation (0, 0, +0.20) in the revised URDF.
    z = z_base + 0.20
    qw = math.cos(yaw / 2.0)
    qz = math.sin(yaw / 2.0)
    request = (
        f'name: "target_indicator", position: {{x: {x}, y: {y}, z: {z}}}, '
        f'orientation: {{w: {qw}, x: 0, y: 0, z: {qz}}}'
    )
    try:
        result = subprocess.run(
            [
                'gz', 'service', '-s', f'/world/{WORLD_NAME}/set_pose',
                '--reqtype', 'gz.msgs.Pose',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '3000', '-r', request,
            ],
            capture_output=True, text=True, timeout=6, check=False,
        )
        return result.returncode == 0 and 'true' in result.stdout.lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--duration', type=int, default=5,
                        help='Seconds per trajectory point (default: 5)')
    args = parser.parse_args()
    if not 2 <= args.duration <= 30:
        parser.error('--duration must be between 2 and 30')

    rclpy.init()
    node = ScaraMotionClient()
    try:
        if not node._client.wait_for_server(timeout_sec=8):
            raise RuntimeError(f'Missing action server {ACTION_NAME}. Activate scara_controller.')
        current = node.wait_for_state()
        print('Measured starting joints:', tuple(round(v, 4) for v in current), flush=True)

        for label, pose in WAYPOINTS:
            candidates = ik_dh(*pose)
            if not candidates:
                raise RuntimeError(f'No feasible IK solution for {label}: {pose}')
            solution = choose_solution(candidates, current)
            visualized = show_target_marker(pose)
            print(f'\n{label}: target={pose}', flush=True)
            print('  target sphere updated:', visualized, flush=True)
            print('  IK joint target:', tuple(round(v, 5) for v in solution), flush=True)
            actual = node.send_joint_target(solution, args.duration)
            if actual is not None:
                current = actual
            else:
                current = solution
            fk_pose = pose_from_matrix(fk_dh(current))
            print('  FK of measured joints:', tuple(round(v, 5) for v in fk_pose), flush=True)

        print('\nMotion-only demo finished. Cube is NOT grasped or transferred.', flush=True)
    except (RuntimeError, KeyboardInterrupt) as exc:
        node.get_logger().error(str(exc))
        raise SystemExit(1)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
