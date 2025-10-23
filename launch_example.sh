#!/bin/bash

# Example launch scripts for joint_state_publisher

# Example 1: Run with default parameters
# python3 joint_state_publisher.py

# Example 2: Run with custom serial port (USB0)
# ros2 run hand_vis joint_state_publisher --ros-args -p port:=/dev/ttyUSB0

# Example 3: Run with all custom parameters
# ros2 run hand_vis joint_state_publisher --ros-args \
#   -p port:=/dev/ttyUSB0 \
#   -p baudrate:=115200 \
#   -p publish_rate:=50.0 \
#   -p num_joints:=5

# Example 4: Run and monitor the topic in split terminals
# Terminal 1: Run the node
# python3 joint_state_publisher.py

# Terminal 2: Echo the joint_states topic
# ros2 topic echo /joint_states

# Example 5: Get topic info
# ros2 topic info /joint_states

# Example 6: Run with logging enabled
# ROS_LOG_DIR=/tmp ros2 run hand_vis joint_state_publisher --ros-args -p port:=/dev/ttyUSB0 --log-level info

# For development: Run directly from Python
# PYTHONPATH=/path/to/hand_vis python3 joint_state_publisher.py

echo "Please see comments in this script for example usage"
