cmake_minimum_required(VERSION 3.8)
project(pivot5_description)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY config launch meshes rviz urdf worlds
  DESTINATION share/${PROJECT_NAME}
)

# Adds <install>/share to the Gazebo search paths when the workspace is sourced,
# so package://pivot5_description/... mesh URIs resolve in Fortress and Classic.
ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/hooks/${PROJECT_NAME}.dsv.in")

ament_package()
