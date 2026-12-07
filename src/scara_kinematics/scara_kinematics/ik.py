
import numpy as np

from .fk import L1, L2, H0, forward_kinematics


def wrap_angle(angle):
    """Normalize an angle into [-pi, pi)."""
    return (angle + np.pi) % (2 * np.pi) - np.pi


def inverse_kinematics(x, y, z, yaw):
    """
    Analytical inverse kinematics for the SCARA RRPR.

    Input:
        x, y, z : meters
        yaw     : radians

    Returns:
        List of valid joint configurations.
    """

    # 1. Solve for the second revolute joint
    c2 = (
        x**2 + y**2 - L1**2 - L2**2
    ) / (2 * L1 * L2)

    if c2 < -1.0 - 1e-9 or c2 > 1.0 + 1e-9:
        return []

    c2 = np.clip(c2, -1.0, 1.0)

    # 2. Solve the vertical prismatic joint
    q3 = H0 - z

    if q3 < -1e-9 or q3 > 0.08 + 1e-9:
        return []

    q3 = float(np.clip(q3, 0.0, 0.08))

    # 3. Construct the target homogeneous matrix
    c = np.cos(yaw)
    s = np.sin(yaw)

    T_target = np.array([
        [c, -s, 0.0, x],
        [s,  c, 0.0, y],
        [0.0, 0.0, 1.0, z],
        [0.0, 0.0, 0.0, 1.0],
    ])

    solutions = []

    # 4. Try elbow-up and elbow-down
    for q2 in [np.arccos(c2), -np.arccos(c2)]:

        q1 = np.arctan2(y, x) - np.arctan2(
            L2 * np.sin(q2),
            L1 + L2 * np.cos(q2)
        )

        q1 = wrap_angle(q1)
        q4 = wrap_angle(yaw - q1 - q2)

        q = np.array([q1, q2, q3, q4])

        # 5. Check the joint limits from the URDF
        valid = (
            -3.14 <= q1 <= 3.14
            and -2.4 <= q2 <= 2.4
            and 0.0 <= q3 <= 0.08
            and -3.14 <= q4 <= 3.14
        )

        if not valid:
            continue

        # 6. Verify the solution using matrix FK
        T_check = forward_kinematics(q)

        if not np.allclose(
            T_check, T_target, atol=1e-7, rtol=0
        ):
            continue

        # Avoid duplicate solutions at singular positions
        if not any(
            np.allclose(q, old, atol=1e-8)
            for old in solutions
        ):
            solutions.append(q)

    return solutions
