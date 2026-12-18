# Copyright 2026 Intelligent Robotics Lab

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution

# use_sim_time follows DRAINY_SIM by default: true in simulation, false on the real drone.


def sim_mode():
    """Simulation if DRAINY_SIM is defined with any value but 'false'; real drone if it is
    not defined, empty or 'false'."""
    value = os.environ.get('DRAINY_SIM', '').strip()
    return value != '' and value.lower() != 'false'

def generate_launch_description():
    # Rviz config and launching
    rviz_config_file = PathJoinSubstitution(
        [get_package_share_directory("drainy"), "config", "drainy.rviz"]
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", rviz_config_file],
        parameters=[{"use_sim_time": ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)}],
    )


    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value=str(sim_mode()).lower(),
        description='Clock of the simulation (/clock). Default: true if DRAINY_SIM is defined and not false',
    )

    return LaunchDescription([
        use_sim_time_arg,
        rviz_node
    ])
