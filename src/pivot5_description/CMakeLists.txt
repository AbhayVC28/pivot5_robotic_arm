cmake_minimum_required(VERSION 3.8)
project(pivot5_description)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(std_msgs REQUIRED)

add_executable(joint_state_splitter joint_state_splitter_node.cpp)
ament_target_dependencies(joint_state_splitter
  rclcpp
  sensor_msgs
  std_msgs
)

install(
  DIRECTORY config launch meshes rviz urdf worlds
  DESTINATION share/${PROJECT_NAME}
)

install(TARGETS 
  joint_state_splitter
  DESTINATION lib/${PROJECT_NAME}
)

# Adds <install>/share to the Ignition Gazebo search paths when the workspace is sourced,
# so package://pivot5_description/... mesh URIs resolve in Fortress.
ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/hooks/${PROJECT_NAME}.dsv.in")

ament_package()
