#!/usr/bin/env python3
"""Check revised URDF geometry and D-H vs direct URDF joint transforms; no ROS needed."""
import math
import random
from pathlib import Path
import xml.etree.ElementTree as ET

from scara_dh.dh_math import matmul4, rot_z, trans_x, trans_z
from scara_dh.scara_dh import fk_dh, max_matrix_error

urdf = Path(__file__).resolve().parents[1] / 'src/scara_description/urdf/scara.urdf'
root=ET.parse(urdf).getroot()
joints={j.get('name'):j for j in root.findall('joint')}
links={l.get('name'):l for l in root.findall('link')}

assert joints['world_to_base'].find('origin').get('xyz') == '0 0 0.20'
assert joints['joint1'].find('origin').get('xyz') == '0 0 0'
assert joints['joint2'].find('origin').get('xyz') == '0.40 0 0.06'
assert joints['joint3'].find('origin').get('xyz') == '0.35 0 0'
assert joints['joint4'].find('origin').get('xyz') == '0 0 -0.12'
assert links['link1'].find('visual/geometry/box').get('size') == '0.40 0.06 0.04'
assert links['link2'].find('visual/geometry/box').get('size') == '0.35 0.05 0.04'
for name in ['base_link','link1','link2','slider_link','tool_link']:
    assert float(links[name].find('inertial/mass').get('value')) > 0

random.seed(4)
for i in range(100):
    q1=random.uniform(-3.14,3.14)
    q2=random.uniform(-2.4,2.4)
    q3=random.uniform(0,.08)
    q4=random.uniform(-3.14,3.14)
    # Standard chain: T_base_link1 @ T_link1_link2 @ T_link2_slider @ T_slider_tool
    t=rot_z(q1)
    t=matmul4(t,trans_x(.4))
    t=matmul4(t,trans_z(.06))
    t=matmul4(t,rot_z(q2))
    t=matmul4(t,trans_x(.35))
    t=matmul4(t,trans_z(-q3))
    t=matmul4(t,trans_z(-.12))
    t=matmul4(t,rot_z(q4))
    error=max_matrix_error(t,fk_dh((q1,q2,q3,q4)))
    assert error<1e-10,(i,error)
print('PASS: URDF geometry matches dimensions and D-H FK matches direct URDF chain (100 random tests).')
