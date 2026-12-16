# Copyright 2026 Intelligent Robotics Lab

# Launches the RealSense camera with the pointcloud enabled.
# On ARM (Jetson), realsense2_camera versions before 4.59.2 name the parameter
# 'pointcloud__neon_.enable', which rs_launch.py does not accept as an argument,
# so it is set once the camera node is up.

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    ros_distro = os.environ.get('ROS_DISTRO', '').lower()

    pointcloud_param = 'pointcloud.enable'

    realsense_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('realsense2_camera'),
                'launch',
                'rs_launch.py'
            )
        ),
        launch_arguments={
            pointcloud_param: 'true',
        }.items(),
    )

    # The node declares the parameter when it detects the camera, so retry until then.
    neon_param = 'pointcloud__neon_.enable'
    set_neon_param = ExecuteProcess(
        cmd=['bash', '-c',
             'for i in $(seq 30); do '
             f'if ros2 param set /camera/camera {neon_param} true 2>&1 | grep -q successful; '
             f'then echo "{neon_param} set to true"; exit 0; fi; sleep 1; done; '
             f'echo "{neon_param} not available in this realsense2_camera"'],
        name='set_neon_param',
        output='screen',
    )

    return LaunchDescription([
        LogInfo(msg=f'ROS_DISTRO={ros_distro}: setting {pointcloud_param}:=true'),
        realsense_launch,
        set_neon_param,
    ])
