"""PIVOT 5 in Gazebo Classic 11 with ros2_control (ROS 2 Humble, optional simulator).

    ros2 launch pivot5_description gazebo_classic.launch.py
    ros2 launch pivot5_description gazebo_classic.launch.py rviz:=true

Needs: ros-humble-gazebo-ros-pkgs, ros-humble-gazebo-ros2-control, ros-humble-ros2-controllers, ros-humble-xacro.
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
    default_world = os.path.join(share, 'worlds', 'pivot5_desk_classic.world')

    robot_description = ParameterValue(Command(['xacro ', xacro_file, ' sim:=classic']), value_type=str)

    # Gazebo Classic resolves package://pivot5_description/... through GAZEBO_MODEL_PATH.
    model_path = AppendEnvironmentVariable('GAZEBO_MODEL_PATH', os.path.dirname(share))

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')),
        launch_arguments={'world': LaunchConfiguration('world'), 'verbose': 'false'}.items(),
    )

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        output='screen',
    )

    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'pivot5'],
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
        DeclareLaunchArgument('world', default_value=default_world, description='Gazebo Classic world'),
        DeclareLaunchArgument('rviz', default_value='false', description='Also start RViz'),
        model_path,
        gazebo,
        state_publisher,
        spawn,
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[joint_state_broadcaster])),
        RegisterEventHandler(OnProcessExit(target_action=joint_state_broadcaster, on_exit=[motion_controllers])),
        rviz,
    ])
