#!/usr/bin/env bash
# Activate the Agni UAV Simulation environment (Python venv + ROS 2 Jazzy + Gazebo).
# Usage: source scripts/env.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"

if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "$REPO_ROOT/.venv/bin/activate"
fi

if [ -f "/opt/ros/jazzy/setup.bash" ]; then
    # shellcheck disable=SC1091
    source "/opt/ros/jazzy/setup.bash"
fi

export GZ_SIM_RESOURCE_PATH="$REPO_ROOT/gazebo/models:$REPO_ROOT/gazebo/worlds:${GZ_SIM_RESOURCE_PATH:-}"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
