#!/usr/bin/env python3
"""
Example ROS 2 Subscriber for joint_states
Demonstrates how to consume the JointState messages from joint_state_publisher
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import JointState


class JointStateSubscriber(Node):
    def __init__(self):
        super().__init__('joint_state_subscriber')
        
        self.get_logger().info("Joint State Subscriber started")
        
        # Create QoS profile
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        # Subscribe to joint_states topic
        self.subscription = self.create_subscription(
            JointState,
            '/joint_states',
            self.listener_callback,
            qos_profile
        )
    
    def listener_callback(self, msg: JointState):
        """Callback function called when a JointState message is received"""
        
        self.get_logger().info(
            f"\n{'='*60}\n"
            f"Received JointState message:\n"
            f"{'='*60}"
        )
        
        # Print header information
        self.get_logger().info(
            f"Timestamp: {msg.header.stamp.sec}.{msg.header.stamp.nanosec}\n"
            f"Frame ID: {msg.header.frame_id}"
        )
        
        # Print joint information
        self.get_logger().info(f"\nNumber of joints: {len(msg.name)}")
        self.get_logger().info("\nJoint Details:")
        self.get_logger().info(f"{'Joint Name':<15} {'Position':<15} {'Velocity':<15} {'Effort':<15}")
        self.get_logger().info("-" * 60)
        
        for i, name in enumerate(msg.name):
            position = msg.position[i] if i < len(msg.position) else 0.0
            velocity = msg.velocity[i] if i < len(msg.velocity) else 0.0
            effort = msg.effort[i] if i < len(msg.effort) else 0.0
            
            self.get_logger().info(
                f"{name:<15} {position:<15.2f} {velocity:<15.2f} {effort:<15.2f}"
            )
        
        self.get_logger().info(f"{'='*60}\n")


def main(args=None):
    rclpy.init(args=args)
    
    try:
        subscriber = JointStateSubscriber()
        print("\nSubscriber is waiting for joint_states messages...")
        print("Press Ctrl+C to exit\n")
        rclpy.spin(subscriber)
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
