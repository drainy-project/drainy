# Copyright 2026 Intelligent Robotics Lab

# Launches GenZ-ICP odometry on the depth camera pointcloud with config/genz.params.yaml.
# use_sim_time follows DRAINY_SIM by default: true in simulation, false on the real drone.
# The GenZ-ICP launch file declares use_sim_time but does not pass it to its node, so it is
# set here with SetParameter, which applies to every node of the included launch file.

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import SetParameter
from launch_ros.parameter_descriptions import ParameterValue


def sim_mode():
    """Simulation if DRAINY_SIM is defined with any value but 'false'; real drone if it is
    not defined, empty or 'false'."""
    value = os.environ.get('DRAINY_SIM', '').strip()
    return value != '' and value.lower() != 'false'


def generate_launch_description():
    topic_arg = DeclareLaunchArgument(
        'topic',
        default_value='/depth_camera/points',
        description='Pointcloud topic used by GenZ-ICP',
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value=str(sim_mode()).lower(),
        description='Clock of the simulation (/clock). Default: true if DRAINY_SIM is defined and not false',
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
        use_sim_time_arg,
        GroupAction([
            SetParameter(name='use_sim_time',
                         value=ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)),
            genz_icp_launch,
        ]),
    ])
