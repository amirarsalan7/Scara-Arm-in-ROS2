"""Static tests for user's exact 400/350 mm SCARA XY specification."""
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from scara_workcell.waypoints import WAYPOINTS, WORKSPACE_POINTS, PICK_XY, PLACE_XY

ROOT = Path(__file__).resolve().parents[1]
L1, L2 = .40, .35

class TestWorkcell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = ET.parse(ROOT/'worlds/scara_workcell.sdf').getroot().find('world')

    def test_world_and_models(self):
        self.assertEqual(self.world.get('name'),'scara_workcell')
        models={m.get('name') for m in self.world.findall('model')}
        self.assertTrue({'ground_plane','worktable','pick_pad','board_1','board_2',
                         'board_3','tray_healthy','tray_reject','target_indicator'} <= models)

    def test_workplace_waypoints(self):
        self.assertEqual(PICK_XY,(-.47, 0.))
        self.assertEqual(PLACE_XY,(.32,.15))
        self.assertEqual(WORKSPACE_POINTS['healthy_far'],(.52,.45))
        self.assertEqual(WORKSPACE_POINTS['reject_far'],(.52,-.45))

    def test_xy_all_reachable_with_limits(self):
        for name,(x,y) in WORKSPACE_POINTS.items():
            if name=='robot_center':
                continue  # base is intentionally inside the inner inaccessible region
            c=(x*x+y*y-L1*L1-L2*L2)/(2*L1*L2)
            self.assertTrue(-1.<=c<=1., name)
            self.assertLessEqual(math.acos(c),2.4,name)

    def test_wp_z_and_validity(self):
        self.assertEqual(len(WAYPOINTS),6)
        for name,(x,y,z,yaw) in WAYPOINTS:
            self.assertTrue(0 <= -.06-z <= .08,name)
            self.assertTrue(math.isfinite(yaw),name)

    def test_pick_pad(self):
        model=next(m for m in self.world.findall('model') if m.get('name')=='pick_pad')
        self.assertEqual(tuple(map(float,model.findtext('pose').split()[:2])),PICK_XY)

if __name__=='__main__':
    unittest.main()
