# scara_dh — independent ROS 2 Jazzy Python package

Separate from `scara_kinematics` and `scara_description`. Implements forward and
inverse kinematics for an RRPR SCARA in **pure Python** (standard-library `math`
only). No `numpy`, `modern_robotics`, Gazebo, or `rclpy` is required for the math.

## Mathematical convention

Modern Robotics Appendix C (modified D–H):

```
A_i = Rx(alpha_(i-1)) Tx(a_(i-1)) Tz(d_i) Rz(phi_i)
T_base_tool = Tz(0.20) A1 A2 A3 A4
```

The table uses the current URDF offsets and the downward `joint3` axis:

| i | alpha_(i-1) | a_(i-1) | d_i | phi_i |
|---|---|---|---|---|
| 1 | 0 | 0 | 0 | q1 |
| 2 | 0 | 0.30 | 0.06 | q2 |
| 3 | pi | 0.25 | q3 | 0 |
| 4 | pi | 0 | -0.12 | q4 |

Units: meters and radians. Here `tool` means the **origin of tool_link**;
it is not the location of a gripper fingertip.

## Install in the existing ROS 2 workspace

```bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select scara_dh
source ~/scara_ws/install/setup.bash
```

## Run without Gazebo

```bash
ros2 run scara_dh demo_dh
ros2 run scara_dh fk_dh 0.2 0.8 0.02 -0.4
ros2 run scara_dh fk_dh -0.7 -0.9 0.06 0.5
ros2 run scara_dh ik_dh 0.42909555 0.26996855 0.12 0.6
python3 -m unittest discover -s src/scara_dh/test -p 'test_*.py' -v
```

The math also runs directly without ROS 2, for example from workspace root:

```bash
PYTHONPATH=src/scara_dh python3 -m scara_dh.demo_dh
```

The executable `demo_dh` tests the original joint vector and two new poses.
`fk_dh` accepts joint coordinates q1 q2 q3 q4, while `ik_dh` accepts x y z yaw.

## Pose examples

| Example | [q1,q2,q3,q4] | [x,y,z,yaw] |
|---|---|---|
| Original | [0.4,-0.6,0.04,0.8] | [0.521335,0.067158,0.10,0.6] |
| A | [0.2,0.8,0.02,-0.4] | [0.429096,0.269969,0.12,0.6] |
| B | [-0.7,-0.9,0.06,0.5] | [0.222153,-0.443159,0.08,-1.1] |

Each example yields **two** allowed IK branches with full-matrix FK checks.

## Technical limits

- Analytical IK for the SCARA task coordinates `(x,y,z,yaw)` only.
- Does not check self-collision, obstacles, path continuity, or dynamics.
- Joint limits are hardcoded from the current URDF and should stay in sync.
- `setup.py` maintainer metadata is a placeholder; update it before publishing.
