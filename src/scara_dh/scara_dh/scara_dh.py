"""SCARA RRPR modified-DH FK and analytical IK without external libraries.

Kinematic dimensions and offsets are taken from the SCARA URDF used in the
project. All linear quantities are meters and all angles are radians.
The tool pose is for the origin of `tool_link`, not a gripper TCP.
"""
from math import acos, atan2, cos, isfinite, pi, sin

from .dh_math import dh_transform, matmul4, rot_z, trans_z

L1 = 0.30
L2 = 0.25
BASE_TO_JOINT1 = 0.20
JOINT2_VERTICAL_OFFSET = 0.06
JOINT3_TO_TOOL = 0.12
HOME_TOOL_HEIGHT = BASE_TO_JOINT1 + JOINT2_VERTICAL_OFFSET - JOINT3_TO_TOOL
JOINT_LIMITS = ((-3.14, 3.14), (-2.4, 2.4), (0.0, 0.08), (-3.14, 3.14))


def _joint_vector(q):
    q = tuple(q)
    if len(q) != 4 or not all(isfinite(v) for v in q):
        raise ValueError('Expected 4 finite joint values [q1, q2, q3, q4]')
    return q


def dh_chain(q):
    """Return T_base_0 and (A1,A2,A3,A4).

    Note: alpha3=pi and alpha4=pi flip the Z axis for the downward
    prismatic joint and back for the final revolute joint.
    """
    q1, q2, q3, q4 = _joint_vector(q)
    t_base_0 = trans_z(BASE_TO_JOINT1)
    matrices = (
        dh_transform(0.0, 0.0, 0.0, q1),
        dh_transform(0.0, L1, JOINT2_VERTICAL_OFFSET, q2),
        dh_transform(pi, L2, q3, 0.0),
        dh_transform(pi, 0.0, -JOINT3_TO_TOOL, q4),
    )
    return t_base_0, matrices


def fk_dh(q):
    """Compute the homogeneous transform T_base_link_to_tool_link (4x4)."""
    t, a_list = dh_chain(q)
    for a in a_list:
        t = matmul4(t, a)
    return t


def pose_from_matrix(t):
    """Extract [x,y,z,yaw] from a SCARA-compatible homogeneous transform."""
    return (t[0][3], t[1][3], t[2][3], atan2(t[1][0], t[0][0]))


def target_matrix(x, y, z, yaw):
    t = rot_z(yaw)
    t[0][3], t[1][3], t[2][3] = x, y, z
    return t


def max_matrix_error(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def wrap_to_pi(angle):
    return (angle + pi) % (2.0 * pi) - pi


def ik_dh(x, y, z, yaw):
    """Find all valid analytic inverse-kinematics solutions of a SCARA pose.

    Returns a list of (q1,q2,q3,q4) tuples, with q3 in meters.
    Solutions are verified against the full 4x4 D-H FK matrix.
    """
    if not all(isfinite(v) for v in (x, y, z, yaw)):
        raise ValueError('Pose must contain 4 finite values [x,y,z,yaw]')

    c2 = (x*x + y*y - L1*L1 - L2*L2) / (2.0*L1*L2)
    if c2 < -1.0 - 1e-10 or c2 > 1.0 + 1e-10:
        return []
    c2 = max(-1.0, min(1.0, c2))

    q3 = HOME_TOOL_HEIGHT - z
    if q3 < JOINT_LIMITS[2][0] - 1e-10 or q3 > JOINT_LIMITS[2][1] + 1e-10:
        return []
    q3 = max(JOINT_LIMITS[2][0], min(JOINT_LIMITS[2][1], q3))

    wanted = target_matrix(x, y, z, yaw)
    solutions = []
    for q2 in (acos(c2), -acos(c2)):
        q1 = atan2(y, x) - atan2(L2*sin(q2), L1 + L2*cos(q2))
        q1 = wrap_to_pi(q1)
        q4 = wrap_to_pi(yaw - q1 - q2)
        q = (q1, q2, q3, q4)
        if not all(low - 1e-10 <= v <= high + 1e-10
                   for v, (low, high) in zip(q, JOINT_LIMITS)):
            continue
        if max_matrix_error(fk_dh(q), wanted) > 1e-8:
            continue
        if not any(max(abs(v - u) for v, u in zip(q, old)) < 1e-8
                   for old in solutions):
            solutions.append(q)
    return solutions
