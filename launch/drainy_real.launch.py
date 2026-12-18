# Copyright 2026 Intelligent Robotics Lab

# Launches roboligo and the node that adapts the RealSense cloud to the axes of the robot.
# MAVROS must already be running. Real drone: both nodes use the system clock (use_sim_time false).

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    pkg_path = get_package_share_directory('drainy')

    roboligo_params_file = os.path.join(pkg_path, 'config', 'roboligo.params.yaml')

    use_sim_time = {'use_sim_time': False}

    roboligo = Node(
        package="roboligo_system",
        executable="roboligo_main",
        output="screen",
        parameters=[
            roboligo_params_file,
            use_sim_time,
        ],
    )

    camera_cloud = Node(
        package="drainy",
        executable="camera_cloud_node",
        output="screen",
        parameters=[
            os.path.join(pkg_path, 'config', 'camera.params.yaml'),
            use_sim_time,
        ],
    )

    return LaunchDescription([
        roboligo,
        camera_cloud,
    ])
