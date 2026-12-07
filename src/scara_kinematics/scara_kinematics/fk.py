
import numpy as np
import modern_robotics as mr


# Robot parameters, in meters
L1 = 0.30
L2 = 0.25
H0 = 0.14


# Home configuration: T_base_tool at q = 0
M = np.array([
    [1.0, 0.0, 0.0, L1 + L2],
    [0.0, 1.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, H0],
    [0.0, 0.0, 0.0, 1.0],
])


# Space screw axes; each column represents a joint
S_LIST = np.array([
    [0.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 0.0],
    [1.0, 1.0, 0.0, 1.0],
    [0.0, 0.0, 0.0, 0.0],
    [0.0, -L1, 0.0, -(L1 + L2)],
    [0.0, 0.0, -1.0, 0.0],
])


def forward_kinematics(q):
    """
    Calculate T_base_tool using the PoE formula.

    q = [q1, q2, q3, q4]
    Revolute joints: radians
    Prismatic joint: meters
    """
    q = np.asarray(q, dtype=float)

    if q.shape != (4,):
        raise ValueError("Expected four joint values.")

    return mr.FKinSpace(M, S_LIST, q)


def pose_from_transform(T):
    """
    Extract x, y, z and yaw from a homogeneous matrix.
    """
    x, y, z = T[:3, 3]
    yaw = np.arctan2(T[1, 0], T[0, 0])

    return np.array([x, y, z, yaw])
