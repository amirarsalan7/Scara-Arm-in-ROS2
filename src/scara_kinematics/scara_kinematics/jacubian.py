import numpy as np
import modern_robotics as mr

from .fk import (
    L1,
    L2,
    M,
    S_LIST,
    forward_kinematics,
)


def validate_joints(q):
    """Validate and convert joint values to a NumPy vector."""

    q = np.asarray(q, dtype=float)

    if q.shape != (4,):
        raise ValueError("Expected four joint values.")

    if not np.all(np.isfinite(q)):
        raise ValueError("Joint values must be finite.")

    return q


def space_jacobian(q):
    """
    Compute the 6x4 Space Jacobian.

    Rows 0:3 -> angular twist components
    Rows 3:6 -> linear twist components
    """

    q = validate_joints(q)

    return mr.JacobianSpace(S_LIST, q)


def body_jacobian(q):
    """
    Compute the 6x4 Body Jacobian.

    First transform home screw axes from
    the space frame to the tool frame.
    """

    q = validate_joints(q)

    B_LIST = mr.Adjoint(mr.TransInv(M)) @ S_LIST

    return mr.JacobianBody(B_LIST, q)


def task_jacobian(q):
    """
    Compute the 4x4 Jacobian for:

        [x_dot, y_dot, z_dot, yaw_dot]

    Derive it from the Space Jacobian.
    """

    q = validate_joints(q)

    T = forward_kinematics(q)
    J_s = space_jacobian(q)

    # Current tool-frame origin in the base frame
    p = T[:3, 3]

    # Angular part of the Space Jacobian
    J_omega = J_s[:3, :]

    # Linear twist part
    J_v = J_s[3:, :]

    # p_dot = v_s + omega_s cross p
    J_position = J_v + np.cross(J_omega.T, p).T

    # For SCARA, angular velocity is around Z
    J_yaw = J_omega[2:3, :]

    return np.vstack((J_position, J_yaw))


def analytical_task_jacobian(q):
    """
    Independently calculate the 4x4 Jacobian
    by differentiating SCARA forward kinematics.
    """

    q = validate_joints(q)

    q1, q2, q3, q4 = q

    s1 = np.sin(q1)
    c1 = np.cos(q1)

    s12 = np.sin(q1 + q2)
    c12 = np.cos(q1 + q2)

    J = np.array([
        [-L1*s1 - L2*s12, -L2*s12,  0.0, 0.0],
        [ L1*c1 + L2*c12,  L2*c12,  0.0, 0.0],
        [0.0,               0.0,     -1.0, 0.0],
        [1.0,               1.0,      0.0, 1.0],
    ])

    return J


def task_velocity(q, q_dot):
    """Map joint velocities to tool-coordinate rates."""

    q_dot = validate_joints(q_dot)

    J = task_jacobian(q)

    return J @ q_dot


def jacobian_rank(q):
    """Return the rank of the task Jacobian."""

    J = task_jacobian(q)

    return np.linalg.matrix_rank(J)
