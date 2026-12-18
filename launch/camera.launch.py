# Copyright 2026 Intelligent Robotics Lab

# Launches the RealSense camera with the pointcloud enabled.
# On ARM (Jetson), realsense2_camera versions before 4.59.2 name the parameter
# 'pointcloud__neon_.enable', which rs_launch.py does not accept as an argument,
# so it is set once the camera node is up.
# The decimation filter is set the same way. It reduces the depth image, and with it the
# pointcloud, by 'decimation' in each axis (3: about 9 times fewer points). On the Jetson,
# the full pointcloud only reached 2.6 Hz with 0.7 s of delay; with 3 it reaches 23 Hz.

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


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

    # The node declares its parameters when it detects the camera, so retry until then.
    def set_when_ready(name, params, missing_msg):
        """Sets params in order, each one once /camera/camera accepts it (up to 30 s)."""
        # The commands run in the background and the script waits for them: so Ctrl+C (SIGINT
        # from the launch) ends it at once instead of after the 'ros2 param set' in progress.
        script = ['out=$(mktemp); trap \'kill $! 2>/dev/null; rm -f $out; exit 0\' INT TERM; ']
        for param, value in params:
            script += [
                'ok=0; for i in $(seq 30); do ',
                f'ros2 param set /camera/camera {param} ', value, ' > $out 2>&1 & wait $!; ',
                'if grep -q successful $out; ',
                f'then echo "{param} set to "', value, '; ok=1; break; fi; sleep 1 & wait $!; done; ',
                f'[ $ok = 1 ] || {{ echo "{param} {missing_msg}"; rm -f $out; exit 0; }}; ']
        script += ['rm -f $out']
        return ExecuteProcess(cmd=['bash', '-c', script], name=name, output='screen')

    set_neon_param = set_when_ready(
        'set_neon_param',
        [('pointcloud__neon_.enable', 'true')],
        'not available in this realsense2_camera')

    decimation_arg = DeclareLaunchArgument(
        'decimation',
        default_value='3',
        description='Decimation filter magnitude (2-8): the pointcloud has about decimation^2 fewer points',
    )
    set_decimation = set_when_ready(
        'set_decimation_filter',
        [('decimation_filter.enable', 'true'),
         ('decimation_filter.filter_magnitude', LaunchConfiguration('decimation'))],
        'could not be set: the pointcloud is not decimated')

    return LaunchDescription([
        LogInfo(msg=f'ROS_DISTRO={ros_distro}: setting {pointcloud_param}:=true'),
        decimation_arg,
        realsense_launch,
        set_neon_param,
        set_decimation,
    ])
