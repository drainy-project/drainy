# Copyright 2026 Intelligent Robotics Lab

# Launches GenZ-ICP odometry on the RealSense pointcloud with config/genz.params.yaml.

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    topic_arg = DeclareLaunchArgument(
        'topic',
        default_value='/camera/camera/depth/color/points',
        description='Pointcloud topic used by GenZ-ICP',
    )

    genz_icp_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('genz_icp'),
                'launch',
                'odometry.launch.py'
            )
        ),
        launch_arguments={
            'topic': LaunchConfiguration('topic'),
            # GenZ-ICP parameters of Drainy; they replace the defaults of the GenZ-ICP launch file
            'config_file': os.path.join(
                get_package_share_directory('drainy'), 'config', 'genz.params.yaml'),
            # odom -> drainy_0 is published by the Drainy localizer. GenZ-ICP would publish
            # odom -> camera, a second parent for the camera frame.
            'publish_odom_tf': 'false',
            # Own frame for the odometry and its map: it starts with the attitude that the
            # robot has on the ground. The Drainy localizer publishes map -> genz_odom.
            'odom_frame': 'genz_odom',
        }.items(),
    )

    return LaunchDescription([
        topic_arg,
        genz_icp_launch,
    ])
