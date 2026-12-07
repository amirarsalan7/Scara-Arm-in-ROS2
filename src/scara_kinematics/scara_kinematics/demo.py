
import numpy as np

from .fk import forward_kinematics, pose_from_transform
from .ik import inverse_kinematics


def main():

    np.set_printoptions(precision=6, suppress=True)

    # Known joint configuration
    q = np.array([0.4, -0.6, 0.04, 0.8])

    print("Original joints:")
    print(q)

    # Forward kinematics
    T = forward_kinematics(q)

    print("\nHomogeneous transformation:")
    print(T)

    pose = pose_from_transform(T)

    print("\nTool pose [x, y, z, yaw]:")
    print(pose)

    # Inverse kinematics
    solutions = inverse_kinematics(*pose)

    print("\nValid IK solutions:")

    assert solutions, "No IK solution found."

    for index, solution in enumerate(solutions, start=1):
        print(f"\nSolution {index}:")
        print(solution)

        # Each IK solution must reproduce the target
        T_reconstructed = forward_kinematics(solution)

        error_matrix = T_reconstructed - T

        max_error = np.max(np.abs(error_matrix))

        print("Maximum matrix error:", max_error)

        np.testing.assert_allclose(
            T_reconstructed, T,
            atol=1e-7,
            rtol=0
        )

    print("\nPASS: FK and IK are consistent.")


if __name__ == "__main__":
    main()
