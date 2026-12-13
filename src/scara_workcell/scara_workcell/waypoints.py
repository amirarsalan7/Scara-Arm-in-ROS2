"""400/350 mm SCARA workcell: XY in base_link, Z relative to joint1.

The given original layout specifies XY ONLY (mm). Here we use meters.
Vertical hover/approach values are temporary for the MOTION-ONLY demo:
  tool world z = 0.20 + tool base z = 0.14 / 0.11 m.
They must be redesigned after TCP/gripper and PCB dimensions are finalized.
"""

# From the user's mechanical layout, converted mm -> m.
PICK_XY = (-0.470, 0.000)
PLACE_XY = (0.300, 0.240)  # first healthy tray slot

WORKSPACE_POINTS = {
    "robot_center": (0.000, 0.000),
    "pick_board_1": (-0.470, -0.300),
    "pick_board_2": (-0.470, 0.000),
    "pick_board_3": (-0.470, 0.300),
    "via_upper": (0.000, 0.500),
    "via_right": (0.550, 0.000),
    "healthy_1": (0.300, 0.240),
    "healthy_2": (0.430, 0.240),
    "healthy_3": (0.560, 0.240),
    "healthy_4": (0.300, 0.440),
    "healthy_5": (0.430, 0.440),
    "healthy_6": (0.560, 0.440),
    "reject_1": (0.300, -0.240),
    "reject_2": (0.430, -0.240),
    "reject_3": (0.560, -0.240),
    "reject_4": (0.300, -0.440),
    "reject_5": (0.430, -0.440),
    "reject_6": (0.560, -0.440),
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
