"""Run from workspace: python3 -m unittest discover -s src/scara_dh/test -v."""
import math
import unittest

from scara_dh.dh_math import dh_transform, identity4, matmul4
from scara_dh.scara_dh import fk_dh, ik_dh, max_matrix_error, pose_from_matrix


class TestScaraDH(unittest.TestCase):
    def test_identity_multiplication(self):
        a = dh_transform(math.pi, 0.25, 0.05, 0.3)
        self.assertLess(max_matrix_error(matmul4(identity4(), a), a), 1e-12)

    def test_home_configuration(self):
        pose = pose_from_matrix(fk_dh((0., 0., 0., 0.)))
        for actual, target in zip(pose, (0.55, 0., 0.14, 0.)):
            self.assertAlmostEqual(actual, target, places=10)

    def test_three_pose_examples_two_solutions(self):
        cases = [
            (0.4, -0.6, 0.04, 0.8),
            (0.2, 0.8, 0.02, -0.4),
            (-0.7, -0.9, 0.06, 0.5),
        ]
        for q in cases:
            with self.subTest(q=q):
                t = fk_dh(q)
                x, y, z, yaw = pose_from_matrix(t)
                sols = ik_dh(x, y, z, yaw)
                self.assertEqual(len(sols), 2)
                for sol in sols:
                    self.assertLess(max_matrix_error(fk_dh(sol), t), 1e-8)
                self.assertTrue(any(max(abs(a - b) for a, b in zip(q, sol)) < 1e-8
                                    for sol in sols))

    def test_unreachable_target(self):
        self.assertEqual(ik_dh(0.70, 0., 0.10, 0.), [])
        self.assertEqual(ik_dh(0.30, 0.10, 0.19, 0.), [])

    def test_invalid_joint_count(self):
        with self.assertRaises(ValueError):
            fk_dh([0., 0., 0.])


if __name__ == '__main__':
    unittest.main()
