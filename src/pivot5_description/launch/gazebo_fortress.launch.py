"""PIVOT 5 in Ignition Gazebo Fortress with ros2_control (ROS 2 Humble default simulator).

    ros2 launch pivot5_description gazebo_fortress.launch.py
    ros2 launch pivot5_description gazebo_fortress.launch.py rviz:=true world:=/path/to/world.sdf

Needs: ros-humble-ros-gz, ros-humble-ign-ros2-control, ros-humble-ros2-controllers, ros-humble-xacro.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, RegisterEventHandler)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory('pivot5_description')
    xacro_file = os.path.join(share, 'urdf', 'pivot5.urdf.xacro')
    default_world = os.path.join(share, 'worlds', 'pivot5_desk_fortress.sdf')
    world = LaunchConfiguration('world')

    robot_description = ParameterValue(Command(['xacro ', xacro_file, ' sim:=fortress']), value_type=str)

    # Fortress finds package://pivot5_description/meshes/... through these search paths.
    share_parent = os.path.dirname(share)
    resource_paths = [
        AppendEnvironmentVariable('IGN_GAZEBO_RESOURCE_PATH', share_parent),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', share_parent),
    ]

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': ['-r -v 3 ', world], 'on_exit_shutdown': 'true'}.items(),
    )

    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'],
        output='screen',
    )

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        output='screen',
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic', 'robot_description', '-name', 'pivot5', '-z', '0.0'],
        output='screen',
    )

    joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '-c', '/controller_manager',
                   '--controller-manager-timeout', '60'],
        output='screen',
    )

    motion_controllers = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['arm_controller', 'gripper_controller', '-c', '/controller_manager',
                   '--controller-manager-timeout', '60'],
        output='screen',
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(share, 'rviz', 'pivot5.rviz')],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(LaunchConfiguration('rviz')),
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('world', default_value=default_world, description='Fortress world (SDF)'),
        DeclareLaunchArgument('rviz', default_value='false', description='Also start RViz'),
        *resource_paths,
        gazebo,
        clock_bridge,
        state_publisher,
        spawn,
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[joint_state_broadcaster])),
        RegisterEventHandler(OnProcessExit(target_action=joint_state_broadcaster, on_exit=[motion_controllers])),
        rviz,
    ])
