FROM ubuntu:22.04 as base

# Labels
LABEL maintainer="Juan S. Cely"
LABEL contact="juanscelyg@gmail.com"
LABEL description="Drainy Docker"

ARG ROS_VERSION="humble"

# ==
# Disable dialog frontend
# ==
ARG DEBIAN_FRONTEND=noninteractive

# ==
# Select shell
# ==
SHELL ["/bin/bash", "-c"]

# Stages: base -> humble -> ros -> core -> sim   (thirdparty.repos, plus thirdparty_sim.repos in sim)
#                               -> dev            (core + sim in one go, from thirdparty_dev.repos)
#                        -> viz                   (only RViz and the messages of Drainy)
FROM base as humble

ENV DEBIAN_FRONTEND=noninteractive

RUN apt update && apt install curl dpkg -y

RUN export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F'"' '{print $4}') \
    && curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb" \
    && dpkg -i /tmp/ros2-apt-source.deb

RUN apt update && apt upgrade -y \
    && apt install -y ros-humble-ros-base \
    && apt install -y ros-dev-tools \
    && source /opt/ros/humble/setup.bash \
    && source "/root/.bashrc" \
    && rosdep init && rosdep update \
    && apt update && apt upgrade -y

# ==
# Visualization: RViz connected to the robot or to the simulation through the network
# ==
FROM humble as viz

RUN apt update \
    && apt install -y ros-humble-desktop \
                        ros-humble-rmw-cyclonedds-cpp \
                        ros-humble-mavros-msgs \
                        ros-humble-realsense2-camera-msgs \
    && rm -rf /var/lib/apt/lists/*

ENV DRAINY_WS=/root/ws/drainy_ws

COPY thirdparty.repos /tmp/thirdparty.repos

# Messages without apt package: only these two packages are built, the rest of the code is removed
RUN mkdir -p /tmp/msgs/src ${DRAINY_WS} \
    && cd /tmp/msgs && vcs import --shallow src < /tmp/thirdparty.repos \
    && source /opt/ros/humble/setup.bash \
    && colcon build --install-base ${DRAINY_WS}/install \
                    --packages-select easynav_interfaces roboligo_interfaces \
                    --cmake-args -DBUILD_TESTING=OFF \
    && rm -rf /tmp/msgs

RUN echo "source ${DRAINY_WS}/install/setup.bash" >> ~/.bashrc

WORKDIR ${DRAINY_WS}

# Loads ROS 2 and the messages before any command of the container
ENTRYPOINT ["/bin/bash", "-c", "source $DRAINY_WS/install/setup.bash && exec \"$@\"", "--"]
CMD ["rviz2"]

FROM humble as ros

RUN apt update \
    && apt install -y wget curl gnupg lsb-release git build-essential nano \
    && apt install -y ros-humble-ament-cmake* \
                        ros-humble-rclcpp \
                        ros-humble-realsense2* \
                        ros-humble-ouster* \
                        ros-humble-mavros* \
                        ros-humble-micro-ros-msgs \
                        ros-humble-vision-msgs \
                        ros-humble-rviz* \
                        ros-humble-octomap* \
                        ros-humble-robot-localization

RUN /opt/ros/humble/lib/mavros/install_geographiclib_datasets.sh

# ==
# Workspace: same path as the default of scripts/drainy_setup.bash ($HOME/ws/drainy_ws)
# and same third-party layout as a native install (thirdparty.repos)
# ==
ENV DRAINY_WS=/root/ws/drainy_ws

FROM ros as core

COPY thirdparty.repos /tmp/thirdparty.repos

RUN mkdir -p ${DRAINY_WS}/src \
    && cd ${DRAINY_WS} && vcs import --recursive src < /tmp/thirdparty.repos

RUN cd ${DRAINY_WS} && rosdep install --from-paths src --ignore-src -y -r

RUN source /opt/ros/humble/setup.bash && cd ${DRAINY_WS} && colcon build --symlink-install

RUN rm -rf /var/lib/apt/lists/*

# drainy is mounted at runtime: use its setup script when present (sources the
# workspace and exports ROS_DOMAIN_ID=32), otherwise only the third-party install
RUN echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc \
    && echo 'if [ -f "$DRAINY_WS/src/drainy/scripts/drainy_setup.bash" ]; then source "$DRAINY_WS/src/drainy/scripts/drainy_setup.bash"; else source "$DRAINY_WS/install/setup.bash"; export ROS_DOMAIN_ID=32; fi' >> ~/.bashrc

WORKDIR ${DRAINY_WS}

ENV DEBIAN_FRONTEND=dialog

FROM core as sim

ENV DEBIAN_FRONTEND=noninteractive

COPY thirdparty_sim.repos /tmp/thirdparty_sim.repos

# The PX4 fork has a submodule without URL in .gitmodules (src/drivers/ins/microstrain/mip_sdk),
# so "vcs import --recursive" aborts. Initialise only the paths listed in .gitmodules and check two SITL needs.
RUN cd ${DRAINY_WS} && vcs import src < /tmp/thirdparty_sim.repos \
    && cd src/ThirdParty/robots/drone/PX4-Autopilot \
    && git config -f .gitmodules --get-regexp '\.path$' | awk '{print $2}' \
       | xargs git submodule update --init --recursive -- \
    && test -f src/drivers/gps/devices/CMakeLists.txt \
    && test -f Tools/simulation/gz/README.md

# PX4 dependencies and Gazebo Harmonic (bash, so that --no-nuttx reaches the script)
RUN apt update \
    && cd ${DRAINY_WS} && bash src/ThirdParty/robots/drone/PX4-Autopilot/Tools/setup/ubuntu.sh --no-nuttx

RUN cd ${DRAINY_WS} && rosdep install --from-paths src --ignore-src -y -r

# ROS 2 <-> Gazebo bridge built for Gazebo Harmonic (ros-humble-ros-gz targets Fortress)
RUN apt update && apt install -y ros-humble-ros-gzharmonic

# World used by default in the simulation
RUN gz fuel download -u "https://fuel.gazebosim.org/1.0/OpenRobotics/models/NIOSH SR Course Section 11"

RUN source /opt/ros/humble/setup.bash && cd ${DRAINY_WS} && colcon build --symlink-install

RUN rm -rf /var/lib/apt/lists/*

ENV DEBIAN_FRONTEND=dialog

# ==
# Development: everything in core and sim, but all the third-party code comes from thirdparty_dev.repos
# ==
FROM ros as dev

COPY thirdparty_dev.repos /tmp/thirdparty_dev.repos

# Same PX4 submodule workaround as in sim. The other repositories may have submodules too, hence the loop.
RUN mkdir -p ${DRAINY_WS}/src \
    && cd ${DRAINY_WS} && vcs import src < /tmp/thirdparty_dev.repos \
    && for repo in $(find src/ThirdParty -name .gitmodules -not -path '*/PX4-Autopilot/*' -printf '%h\n'); do \
           git -C $repo submodule update --init --recursive || exit 1; \
       done \
    && cd src/ThirdParty/robots/drone/PX4-Autopilot \
    && git config -f .gitmodules --get-regexp '\.path$' | awk '{print $2}' \
       | xargs git submodule update --init --recursive -- \
    && test -f src/drivers/gps/devices/CMakeLists.txt \
    && test -f Tools/simulation/gz/README.md

# PX4 dependencies and Gazebo Harmonic (bash, so that --no-nuttx reaches the script)
RUN apt update \
    && cd ${DRAINY_WS} && bash src/ThirdParty/robots/drone/PX4-Autopilot/Tools/setup/ubuntu.sh --no-nuttx

RUN apt update && cd ${DRAINY_WS} && rosdep install --from-paths src --ignore-src -y -r

# ROS 2 <-> Gazebo bridge built for Gazebo Harmonic (ros-humble-ros-gz targets Fortress)
RUN apt update && apt install -y ros-humble-ros-gzharmonic

# World used by default in the simulation
RUN gz fuel download -u "https://fuel.gazebosim.org/1.0/OpenRobotics/models/NIOSH SR Course Section 11"

RUN source /opt/ros/humble/setup.bash && cd ${DRAINY_WS} && colcon build --symlink-install

RUN rm -rf /var/lib/apt/lists/*

RUN echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc \
    && echo 'if [ -f "$DRAINY_WS/src/drainy/scripts/drainy_setup.bash" ]; then source "$DRAINY_WS/src/drainy/scripts/drainy_setup.bash"; else source "$DRAINY_WS/install/setup.bash"; export ROS_DOMAIN_ID=32; fi' >> ~/.bashrc

WORKDIR ${DRAINY_WS}

ENV DEBIAN_FRONTEND=dialog
