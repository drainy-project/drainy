cmake_minimum_required(VERSION 3.20)
project(drainy)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(drainy_common REQUIRED)
find_package(drainy_controller REQUIRED)
find_package(drainy_explorer REQUIRED)
find_package(drainy_localizer REQUIRED)
find_package(drainy_maps_manager REQUIRED)
find_package(drainy_planner REQUIRED)

add_executable(camera_cloud_node src/camera_cloud_node.cpp)
target_link_libraries(camera_cloud_node PUBLIC
  rclcpp::rclcpp
  tf2_ros::tf2_ros
  ${geometry_msgs_TARGETS}
  ${sensor_msgs_TARGETS}
)

install(TARGETS camera_cloud_node
        RUNTIME DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY config launch
        DESTINATION share/${PROJECT_NAME})

ament_export_dependencies(
  drainy_common
  drainy_controller
  drainy_explorer
  drainy_localizer
  drainy_maps_manager
  drainy_planner
)

ament_package()