"""PoE FK for revised SCARA; coordinates relative to joint1-centered base_link."""

import numpy as np
import modern_robotics as mr

L1 = 0.40
L2 = 0.35
H0 = -0.06  # tool_link origin relative to joint1 at q3=0, NOT world z
BASE_Z_WORLD = 0.20

M = np.array([
    [1.0, 0.0, 0.0, L1 + L2],
    [0.0, 1.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, H0],
    [0.0, 0.0, 0.0, 1.0],
])

# Modern Robotics twist convention: [wx, wy, wz, vx, vy, vz].
S_LIST = np.array([
    [0.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 0.0],
    [1.0, 1.0, 0.0, 1.0],
    [0.0, 0.0, 0.0, 0.0],
    [0.0, -L1, 0.0, -(L1 + L2)],
    [0.0, 0.0, -1.0, 0.0],
])


def forward_kinematics(q):
    """Return 4x4 T_base_link_tool_link; angles in radians, q3 in meters."""
    q = np.asarray(q, dtype=float)
    if q.shape != (4,) or not np.isfinite(q).all():
        raise ValueError('Expected four finite joint values')
    return mr.FKinSpace(M, S_LIST, q)


def pose_from_transform(T):
    """Return [x, y, z, yaw] relative to base_link."""
    x, y, z = T[:3, 3]
    yaw = np.arctan2(T[1, 0], T[0, 0])
    return np.array([x, y, z, yaw])
