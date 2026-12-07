"""CLI entry points: ros2 run scara_dh fk_dh ... / ik_dh ..."""
import argparse

from .dh_math import pretty_matrix
from .scara_dh import fk_dh as forward, ik_dh as inverse, pose_from_matrix


def fk_main():
    parser = argparse.ArgumentParser(description='SCARA D-H FK; q1 q2 q4 radians, q3 meters')
    for name in ('q1', 'q2', 'q3', 'q4'):
        parser.add_argument(name, type=float)
    a = parser.parse_args()
    t = forward((a.q1, a.q2, a.q3, a.q4))
    print('T_base_tool:')
    print(pretty_matrix(t))
    print('Pose [x, y, z, yaw]:', tuple(round(v, 6) for v in pose_from_matrix(t)))


def ik_main():
    parser = argparse.ArgumentParser(description='SCARA D-H IK; x y z meters, yaw radians')
    for name in ('x', 'y', 'z', 'yaw'):
        parser.add_argument(name, type=float)
    a = parser.parse_args()
    solutions = inverse(a.x, a.y, a.z, a.yaw)
    if not solutions:
        print('No solution within joint limits for this target.')
        return
    print(f'{len(solutions)} IK solution(s):')
    for i, solution in enumerate(solutions, 1):
        print(f'{i}:', tuple(round(v, 6) for v in solution))


if __name__ == '__main__':
    fk_main()
