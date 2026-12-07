"""Run three FK->IK matrix demonstrations with two new SCARA configurations."""
from .dh_math import pretty_matrix
from .scara_dh import dh_chain, fk_dh, ik_dh, max_matrix_error, pose_from_matrix

EXAMPLES = (
    ('Original (previous lesson)', (0.4, -0.6, 0.04, 0.8)),
    ('New pose A', (0.2, 0.8, 0.02, -0.4)),
    ('New pose B', (-0.7, -0.9, 0.06, 0.5)),
)


def main():
    for title, q in EXAMPLES:
        print('\n' + '=' * 65)
        print(title)
        print('q = (q1, q2, q3, q4):', q)
        t = fk_dh(q)
        print('T_base_tool =')
        print(pretty_matrix(t))
        pose = pose_from_matrix(t)
        print('Pose (x, y, z, yaw) =', tuple(round(v, 6) for v in pose))
        solutions = ik_dh(*pose)
        print('IK solutions:', len(solutions))
        for i, solution in enumerate(solutions, 1):
            error = max_matrix_error(fk_dh(solution), t)
            print(f'  {i}:', tuple(round(v, 6) for v in solution),
                  f'| max matrix error = {error:.3e}')
            assert error < 1e-8, 'IK solution does not reproduce target'
        assert len(solutions) == 2, 'Expected 2 valid IK solutions'

    print('\nPASS: All three D-H FK and IK examples are consistent.')


if __name__ == '__main__':
    main()
