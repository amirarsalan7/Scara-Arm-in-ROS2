"""Tests for the revised 400/350 mm SCARA and joint1-centered base frame."""
import math
import unittest
from scara_dh.scara_dh import (
    L1, L2, HOME_TOOL_HEIGHT,
    JOINT_LIMITS, fk_dh, ik_dh, max_matrix_error, pose_from_matrix,
    target_matrix,
)


class TestRevisedDHKinematics(unittest.TestCase):
    def test_geometry(self):
        self.assertAlmostEqual(L1,.40)
        self.assertAlmostEqual(L2,.35)
        self.assertAlmostEqual(HOME_TOOL_HEIGHT,-.06)

    def test_fk_zero(self):
        pose = pose_from_matrix(fk_dh((0., 0., 0., 0.)))
        for actual, expected in zip(pose, (.75, 0., -.06, 0.)):
            self.assertAlmostEqual(actual, expected, places=10)

    def test_fk_known_configuration(self):
        pose = pose_from_matrix(fk_dh((.4, -.6, .04, .8)))
        x = .4*math.cos(.4)+.35*math.cos(-.2)
        y = .4*math.sin(.4)+.35*math.sin(-.2)
        for actual, expected in zip(pose, (x, y, -.10, .6)):
            self.assertAlmostEqual(actual, expected, places=10)

    def test_ik_both_elbows(self):
        q=(.4, -.6, .04, .8)
        target=pose_from_matrix(fk_dh(q))
        sols=ik_dh(*target)
        self.assertEqual(len(sols), 2)
        for sol in sols:
            self.assertLess(max_matrix_error(fk_dh(sol),target_matrix(*target)),1e-8)
            self.assertTrue(all(lo <= qi <= hi for qi,(lo,hi) in zip(sol,JOINT_LIMITS)))

    def test_far_tray_reachable(self):
        self.assertTrue(ik_dh(.520,.450,-.10,0.))

    def test_unreachable(self):
        self.assertEqual(ik_dh(.90,0.,-.10,0.), [])

    def test_z_out_of_bounds(self):
        self.assertEqual(ik_dh(.55,0.,-.20,0.), [])


if __name__ == '__main__':
    unittest.main()
