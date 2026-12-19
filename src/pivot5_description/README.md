# pivot5_description (ROS 2 Humble)

ROS 2 **Humble** description package for the PIVOT 5 desktop arm: 5 × MG90S arm axes, 1 × MG90S driving a
26T/26T spur-gear claw, an ESP32 bay and an ESP32-CAM (OV2640) on a side bracket at the gripper.
Generated from the Fusion design *PIVOT 5 - MG90S desktop arm* (camera mount and joint stops checked against v4).

| What | Launch file |
|---|---|
| Ignition Gazebo **Fortress** + RViz2, both driven by the joint sliders, camera image in RViz | `gazebo_f.launch.xml` |
| RViz2 + joint sliders only (no simulator) | `display.launch.xml` |

## Install (Ubuntu 22.04, ROS 2 Humble)

```bash
sudo apt install ros-humble-ros-gz ros-humble-xacro ros-humble-joint-state-publisher-gui \
  ros-humble-robot-state-publisher ros-humble-rviz2
```

## Build

```bash
mkdir -p ~/ros2_ws/src && cp -r pivot5_description ~/ros2_ws/src/
cd ~/ros2_ws && rosdep install --from-paths src --ignore-src -y
colcon build --packages-select pivot5_description && source install/setup.bash
```

## Run

```bash
ros2 launch pivot5_description gazebo_f.launch.xml              # Gazebo + RViz + sliders + camera image
ros2 launch pivot5_description gazebo_f.launch.xml rviz:=false  # Gazebo + sliders only
ros2 launch pivot5_description display.launch.xml               # RViz + sliders, no simulator
```

How `gazebo_f.launch.xml` keeps Gazebo and RViz in sync (Gazebo is the single source of truth):

```
joint_state_publisher_gui -> /pivot5/joint_commands -> joint_state_splitter -> /pivot5/<joint>/cmd_pos
  -> ros_gz_bridge -> Gazebo servos (JointPositionController, velocity mode)
Gazebo JointStatePublisher -> /pivot5/joint_states -> ros_gz_bridge -> /joint_states
  -> robot_state_publisher -> /tf -> RViz RobotModel
Gazebo camera -> /camera/image_raw + /camera/camera_info -> ros_gz_bridge -> RViz "ESP32-CAM image"
```

RViz shows the simulated arm, so if a joint is blocked in Gazebo, RViz shows it blocked too.
Command a joint without the GUI (radians): `ros2 topic pub --once /pivot5/elbow_pitch_joint/cmd_pos std_msgs/msg/Float64 "{data: 0.8}"`
(stop the GUI first, otherwise it keeps sending its slider values).

## URDF files

* `urdf/pivot5.urdf` — plain URDF (links, joints, limits, inertia, meshes, `<mimic>`, camera links). Use it for RViz,
  `check_urdf`, the MoveIt Setup Assistant or any URDF tool.
* `urdf/pivot5.urdf.xacro` — includes `pivot5.urdf` and adds the Fortress servo controllers, the joint state
  publisher, claw friction and the camera sensor.
* `tools/build_pivot5_urdf.py` regenerates the original URDF from `tools/pivot5_model_data.json`; it does not know the
  camera, the new limits or the simulation efforts, so re-apply them if you regenerate.

## Joints

All frames are parallel to `base_link` at zero: +X forward along the tool, +Y left, +Z up. Joint axes and signs match the
Fusion joints, so Fusion **Drive Joints** angles equal ROS joint positions.

Limits are the mechanical hard stops of the CAD for 360° servos: each joint swept from the zero pose with the other
joints at zero, stopping about 1° before two parts touch. Contact with the desk and collisions that need several joints
(for example wrist pitch plus wrist roll bringing the camera onto the forearm) are not joint limits — check those in
MoveIt or watch for them in Gazebo (self-collision is off there).

| ROS joint | Fusion joint | Axis | Limits | Stop | Effort (N·m) |
|---|---|---|---|---|---|
| `base_yaw_joint` | J1 Base yaw | `0 0 1` | -180° to 180° | none (360° servo range) | 0.216 |
| `shoulder_pitch_joint` | J2 Shoulder pitch | `0 -1 0` | -88° to 120° | forearm on base / upper arm on base | 0.85 * |
| `elbow_pitch_joint` | J3 Elbow pitch | `0 -1 0` | -47° to 180° | forearm on upper arm / none | 0.40 * |
| `wrist_pitch_joint` | J4 Wrist pitch | `0 -1 0` | -127° to 137° | wrist on forearm (both ways) | 0.216 |
| `wrist_roll_joint` | J5 Tool roll | `1 0 0` | -180° to 180° | none (camera clears the wrist) | 0.216 |
| `claw_a_joint` | Claw A - DRIVE HERE | `0 -1 0` | 0° to 160° | pads closed / finger on gripper body | 0.216 |
| `claw_b_joint` | Claw B - geared follower | `0 -1 0` | -160° to 0° | mimic −1 × claw_a_joint | 0.216 |

\* Simulation values. 0.216 N·m is the MG90S stall torque at 6 V. Holding the arm needs up to 0.34 N·m at the shoulder
(arm stretched horizontally) and 0.19 N·m at the elbow, so a real MG90S stalls there; use a stronger shoulder servo
(e.g. MG996R) or a counterbalance spring. Continuous-rotation ("360°") MG90S have no position feedback; for these limits
you need positional servos with a 360° range.

## Link masses

| Link | Mass (g) |
|---|---|
| `base_link` | 235.5 |
| `turntable_link` | 47.9 |
| `upper_arm_link` | 45.8 |
| `forearm_link` | 45.4 |
| `wrist_pitch_link` | 42.1 |
| `wrist_roll_link` | 9.0 |
| `tool_flange_link` | 3.2 |
| `gripper_base_link` | 37.5 |
| `camera_mount_link` (P20 bracket) | 5.2 |
| `camera_link` (ESP32-CAM + OV2640) | 10.0 |
| `claw_a_link` | 5.9 |
| `claw_b_link` | 5.3 |

## Notes for Humble / Fortress

* Servos are Fortress `JointPositionController` systems with `use_velocity_commands`: each joint runs toward its target
  at up to 10.472 rad/s (MG90S 0.10 s/60°) and holds it, limited by the URDF effort. Only `claw_a_joint` is a slider;
  `joint_state_splitter` sends `-claw_a` to `claw_b_joint`.
* The camera image is rotated 90° because the board is mounted on its side (image "up" = gripper +Y at zero roll),
  exactly like the real ESP32-CAM on this bracket. Rotate it in software if you want it upright.
* Not run here: ROS/Gazebo were not available on the Windows PC that prepared this package. The URDF and xacro were
  checked with xacro and yourdfpy; launch/YAML files are syntax-checked only.
