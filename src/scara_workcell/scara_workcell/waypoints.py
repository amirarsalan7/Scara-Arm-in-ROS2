"""400/350 mm SCARA workcell: XY in base_link, Z relative to joint1.

The given original layout specifies XY ONLY (mm). Here we use meters.
Vertical hover/approach values are temporary for the MOTION-ONLY demo:
  tool world z = 0.20 + tool base z = 0.14 / 0.11 m.
They must be redesigned after TCP/gripper and PCB dimensions are finalized.
"""

# From the user's mechanical layout, converted mm -> m.
PICK_XY = (-0.470, 0.000)
PLACE_XY = (0.320, 0.150)  # first healthy tray slot

WORKSPACE_POINTS = {
    'robot_center': (0.000, 0.000),
    'pick_board': PICK_XY,
    'via_upper': (0.000, 0.500),
    'via_right': (0.550, 0.000),
    'healthy_1': (0.320, 0.150),
    'healthy_2': (0.520, 0.150),
    'healthy_far': (0.520, 0.450),
    'reject_1': (0.320, -0.150),
    'reject_2': (0.520, -0.150),
    'reject_far': (0.520, -0.450),
}

# Z is expressed relative to joint1-centered base_link (not table/world).
# q3 = -0.06 - z, so q3=0 at -0.06, q3=0.03 at -0.09.
WAYPOINTS = (
    ('Above pick', (PICK_XY[0], PICK_XY[1], -0.06, 0.0)),
    ('Approach pick (motion-only)', (PICK_XY[0], PICK_XY[1], -0.09, 0.0)),
    ('Retreat pick', (PICK_XY[0], PICK_XY[1], -0.06, 0.0)),
    ('Above healthy tray', (PLACE_XY[0], PLACE_XY[1], -0.06, 0.0)),
    ('Approach healthy tray (motion-only)', (PLACE_XY[0], PLACE_XY[1], -0.09, 0.0)),
    ('Retreat healthy tray', (PLACE_XY[0], PLACE_XY[1], -0.06, 0.0)),
)
