"""Interactive terminal menu for SCARA FK and IK based on Appendix C D-H.

Pure Python, no NumPy or modern_robotics dependency.
Run with: ros2 run scara_dh menu_dh
"""

from math import isfinite

from .dh_math import pretty_matrix
from .scara_dh import (
    JOINT_LIMITS,
    fk_dh,
    ik_dh,
    max_matrix_error,
    pose_from_matrix,
    target_matrix,
)


def read_values(prompt):
    """Read four finite floats; allow comma/space separators and 'b' to go back."""
    while True:
        raw = input(prompt).strip()
        if raw.lower() in ("b", "back"):
            return None
        parts = raw.replace(",", " ").split()
        if len(parts) != 4:
            print("Enter exactly 4 values, separated by spaces (or type b to go back).")
            continue
        try:
            values = tuple(float(part) for part in parts)
        except ValueError:
            print("Invalid number. Example: 0.4 -0.6 0.04 0.8")
            continue
        if not all(isfinite(v) for v in values):
            print("All values must be finite numbers.")
            continue
        return values


def run_fk():
    print("\nFK input: q1 q2 q3 q4 | angles: rad; q3: meters")
    q = read_values("q1 q2 q3 q4 > ")
    if q is None:
        return
    if any(not (lo <= value <= hi) for value, (lo, hi) in zip(q, JOINT_LIMITS)):
        print("WARNING: One or more joints are outside URDF limits; FK is mathematical only.")
    transform = fk_dh(q)
    x, y, z, yaw = pose_from_matrix(transform)
    print("\nT_base_tool (4x4):")
    print(pretty_matrix(transform))
    print(f"\nTool pose: x={x:.6f} m, y={y:.6f} m, z={z:.6f} m, yaw={yaw:.6f} rad")


def run_ik():
    print("\nIK input: x y z yaw | position: meters; yaw: rad")
    pose = read_values("x y z yaw > ")
    if pose is None:
        return
    solutions = ik_dh(*pose)
    if not solutions:
        print("No valid IK solution: target is unreachable or violates joint limits.")
        return
    desired = target_matrix(*pose)
    print(f"\nFound {len(solutions)} valid solution(s):")
    for number, q in enumerate(solutions, start=1):
        branch = "q2 >= 0" if q[1] >= 0 else "q2 < 0"
        error = max_matrix_error(fk_dh(q), desired)
        print(f"  Solution {number} ({branch}):")
        print(f"    q1={q[0]:.6f} rad, q2={q[1]:.6f} rad, q3={q[2]:.6f} m, q4={q[3]:.6f} rad")
        print(f"    FK verification: max |T_FK - T_target| = {error:.3e}")


def main():
    print("\nSCARA RRPR | Modified D-H (Modern Robotics Appendix C)")
    print("Independent FK/IK terminal tool. Gazebo is not required.")
    try:
        while True:
            print("\n--- MENU ---")
            print("1) Forward Kinematics (joints -> tool pose)")
            print("2) Inverse Kinematics (tool pose -> joints)")
            print("0) Exit")
            option = input("Choose 0, 1 or 2 > ").strip()
            if option == "1":
                run_fk()
            elif option == "2":
                run_ik()
            elif option == "0":
                print("Goodbye.")
                break
            else:
                print("Invalid option. Select 0, 1 or 2.")
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
