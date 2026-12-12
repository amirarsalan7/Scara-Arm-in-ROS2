"""SCARA 400/350 mm FK and analytical IK; no NumPy or Modern Robotics dependency.

The D-H convention is the order in Modern Robotics, Appendix C:
    A_i = Rx(alpha_{i-1}) Tx(a_{i-1}) Tz(d_i) Rz(phi_i)
All positions are relative to joint1-centered base_link, NOT Gazebo world.
"""
from math import acos, atan2, cos, isfinite, pi, sin

from .dh_math import dh_transform, matmul4, rot_z, trans_z

L1 = 0.40
L2 = 0.35
BASE_TO_JOINT1 = 0.0  # changed: base_link now IS joint1
JOINT2_VERTICAL_OFFSET = 0.06
JOINT3_TO_TOOL = 0.12
HOME_TOOL_HEIGHT = JOINT2_VERTICAL_OFFSET - JOINT3_TO_TOOL  # -0.06
BASE_Z_WORLD = 0.20

JOINT_LIMITS = (
    (-3.14, 3.14),
    (-2.4, 2.4),
    (0.0, 0.08),
    (-3.14, 3.14),
)


def dh_chain(q):
    if len(q) != 4 or not all(isfinite(float(v)) for v in q):
        raise ValueError('Expected four finite joint values')
    q1, q2, q3, q4 = (float(v) for v in q)
    base_to_0 = trans_z(BASE_TO_JOINT1)
    matrices = (
        dh_transform(0.0, 0.0, 0.0, q1),
        dh_transform(0.0, L1, JOINT2_VERTICAL_OFFSET, q2),
        dh_transform(pi, L2, q3, 0.0),
        dh_transform(pi, 0.0, -JOINT3_TO_TOOL, q4),
    )
    return base_to_0, matrices


def fk_dh(q):
    """4x4 homogeneous transform T_base_tool using explicit matrix products."""
    t, matrices = dh_chain(q)
    for a_i in matrices:
        t = matmul4(t, a_i)
    return t


def pose_from_matrix(t):
    """(x,y,z,yaw), base_link frame; z_world = BASE_Z_WORLD + z."""
    return (t[0][3], t[1][3], t[2][3], atan2(t[1][0], t[0][0]))


def target_matrix(x, y, z, yaw):
    t = rot_z(yaw)
    t[0][3], t[1][3], t[2][3] = x, y, z
    return t


def max_matrix_error(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def wrap_to_pi(angle):
    return (angle + pi) % (2 * pi) - pi


def ik_dh(x, y, z, yaw):
    """Return both joint-limit-valid solutions for target pose in base_link."""
    if not all(isfinite(v) for v in (x, y, z, yaw)):
        raise ValueError('All target coordinates must be finite')

    c2 = (x*x + y*y - L1*L1 - L2*L2) / (2 * L1 * L2)
    if not (-1.0 - 1e-10 <= c2 <= 1.0 + 1e-10):
        return []
    c2 = max(-1.0, min(1.0, c2))
    q3 = HOME_TOOL_HEIGHT - z
    if not (-1e-10 <= q3 <= 0.08 + 1e-10):
        return []
    q3 = max(0.0, min(0.08, q3))
    wanted = target_matrix(x, y, z, yaw)
    solutions = []
    for q2 in (acos(c2), -acos(c2)):
        q1 = wrap_to_pi(
            atan2(y, x) - atan2(L2 * sin(q2), L1 + L2 * cos(q2))
        )
        q4 = wrap_to_pi(yaw - q1 - q2)
        q = (q1, q2, q3, q4)
        if not all(lo <= value <= hi for value, (lo, hi) in zip(q, JOINT_LIMITS)):
            continue
        if max_matrix_error(fk_dh(q), wanted) > 1e-8:
            continue
        if not any(max(abs(a-b) for a, b in zip(q, old)) < 1e-8 for old in solutions):
            solutions.append(q)
    return solutions
