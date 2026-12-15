#!/usr/bin/env python3
"""Run from the workspace: PYTHONPATH=src/scara_dh python3 tools/check_reach.py"""
from math import hypot
from scara_dh.scara_dh import L1, L2, ik_dh, fk_dh, max_matrix_error, target_matrix

POINTS_MM = {
    'pick_board': (-470, 0),
    'via_upper': (0, 500),
    'via_right': (550, 0),
    'healthy_1': (320, 150),
    'healthy_2': (520, 150),
    'healthy_far': (520, 450),
    'reject_1': (320, -150),
    'reject_2': (520, -150),
    'reject_far': (520, -450),
}

# Example tool pose for reachability testing ONLY; not the final grasp height.
Z_BASE = -0.10   # world tool z = 0.10 m; q3 = 0.04 m
YAW = 0.0


def main():
    print('SCARA 400/350 mm | base_link origin: center of joint1')
    print('name             x(mm)   y(mm)    r(mm)   valid IK solutions')
    for name, (x_mm, y_mm) in POINTS_MM.items():
        x, y = x_mm / 1000.0, y_mm / 1000.0
        solutions = ik_dh(x, y, Z_BASE, YAW)
        r_mm = hypot(x_mm, y_mm)
        print(f'{name:17s} {x_mm:>6} {y_mm:>7} {r_mm:>8.1f} {len(solutions):>9}')
        assert solutions, f'No joint-limit-valid solution for {name}'
        for q in solutions:
            assert max_matrix_error(
                fk_dh(q), target_matrix(x, y, Z_BASE, YAW)
            ) < 1e-8
    print('PASS: all specified XY points have valid IK for the example Z/Yaw.')
    print('NOTE: this does NOT verify trajectories, collisions, gripper TCP or tray heights.')


if __name__ == '__main__':
    main()
