# SCARA Workcell 400/350 mm — ROS 2 Jazzy / Gazebo Harmonic

The source of truth for the new base frame is the URDF `world_to_base` joint at z=+0.20 m.
All IK targets use `base_link`, centered at joint1. The Gazebo table is at world z=0.

## Layout

- Source point / board pick: (-0.470, 0.000) m
- Via above: (0.000, 0.500) m; via right: (0.550,0.000) m
- Good tray: slots (.320,.150),(.520,.150),(.520,.450) m
- Reject tray: (.320,-.150),(.520,-.150),(.520,-.450) m
- Z offsets in `waypoints.py` are **base_link coordinates** (hover -0.06, approach -0.09 m)

## Commands

Run in separate terminals as in the main `README_FA.md`:

```bash
# Terminal 1
source /opt/ros/jazzy/setup.bash
ros2 launch ~/scara_ws/src/scara_description/launch/scara_state.launch.py

# Terminal 2
source /opt/ros/jazzy/setup.bash
bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh

# Terminal 3
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
export GZ_PARTITION=scara_test GZ_IP=127.0.0.1
ros2 run ros_gz_sim create --world scara_workcell \
  --file ~/scara_ws/src/scara_description/urdf/scara.urdf \
  --name scara_rrpr -x 0 -y 0 -z 0
ros2 control list_controllers --controller-manager /controller_manager
ros2 run scara_workcell task_demo --duration 5
```

Activate `joint_state_broadcaster` and `scara_controller` first if inactive. Do not have RQT sending goals concurrently. The demo only moves the arm; it does not grasp boards.
