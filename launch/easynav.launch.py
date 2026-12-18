# Copyright 2026 Intelligent Robotics Lab

# Launches the EasyNav system with the drainy params.
#
# maps_manager_node.<plugin>.map_path may use environment variables ($HOME, ${DRAINY_WS},
# ...) and '~'. DRAINY_WS defaults to the workspace folder (the parent of install/) when
# it is not exported. A path that is still relative is resolved against that folder. The
# folder is created if needed, so that the savemap service never points to a missing
# directory.
#
# use_sim_time applies to every EasyNav node. By default it follows DRAINY_SIM: true in
# simulation (DRAINY_SIM defined and not 'false'), false on the real drone.

import os
import re

import yaml
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


_ENV_VAR = re.compile(r'\$\{(\w+)\}|\$(\w+)')


def sim_mode():
    """Simulation if DRAINY_SIM is defined with any value but 'false'; real drone if it is
    not defined, empty or 'false'."""
    value = os.environ.get('DRAINY_SIM', '').strip()
    return value != '' and value.lower() != 'false'


def get_workspace_dir():
    path = get_package_prefix('drainy')
    while os.path.basename(path) != 'install' and path != os.path.dirname(path):
        path = os.path.dirname(path)
    return os.path.dirname(path)


def expand_path(path):
    env = dict(os.environ)
    env.setdefault('DRAINY_WS', get_workspace_dir())

    def lookup(match):
        name = match.group(1) or match.group(2)
        if name not in env:
            raise RuntimeError(f'map_path "{path}": environment variable {name} is not defined')
        return env[name]

    return _ENV_VAR.sub(lookup, os.path.expanduser(path))


def resolve_map_path(params_file):
    with open(params_file, 'r') as f:
        params = yaml.safe_load(f) or {}
    node_params = params.get('maps_manager_node', {}).get('ros__parameters', {})
    overrides = {}
    for plugin in node_params.get('map_types', []):
        map_path = node_params.get(plugin, {}).get('map_path')
        if not map_path:
            continue
        map_path = expand_path(map_path)
        if not os.path.isabs(map_path):
            map_path = os.path.join(get_workspace_dir(), map_path)
        map_path = os.path.join(os.path.normpath(map_path), '')  # trailing '/'
        os.makedirs(map_path, exist_ok=True)
        overrides[plugin + '.map_path'] = map_path
    return overrides


def launch_setup(context, *args, **kwargs):
    params_file = LaunchConfiguration('params_file').perform(context)
    overrides = resolve_map_path(params_file)

    easynav = Node(
        package='easynav_system',
        executable='system_main',
        output='screen',
        parameters=[
            params_file,
            overrides,
            {'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)},
        ],
    )

    logs = [LogInfo(msg=f'Maps are saved in {p}') for p in overrides.values()]
    logs.append(LogInfo(msg='use_sim_time: ' + LaunchConfiguration('use_sim_time').perform(context)))
    return logs + [easynav]


def generate_launch_description():
    pkg_path = get_package_share_directory('drainy')

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=os.path.join(pkg_path, 'config', 'easynav.params.yaml'),
        description='EasyNav params file',
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value=str(sim_mode()).lower(),
        description='Clock of the simulation (/clock). Default: true if DRAINY_SIM is defined and not false',
    )

    return LaunchDescription([
        params_file_arg,
        use_sim_time_arg,
        OpaqueFunction(function=launch_setup),
    ])
