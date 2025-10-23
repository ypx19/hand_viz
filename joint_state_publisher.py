#!/usr/bin/env python3
"""
ROS 2 Node for publishing joint states from Arduino multi-rotary encoder
Reads encoder positions from serial port and publishes as JointState messages
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import JointState
from geometry_msgs.msg import TransformStamped
import threading
import re
from datetime import datetime
import math

try:
    from serial import Serial, SerialException
    from serial.tools import list_ports
except ImportError:
    print("Error: pyserial is not installed. Please install it with:")
    print("  pip install pyserial")
    exit(1)

# debug: scroll joint positions by one, because encoder0 is currently not able to mount on the hand.
scroll_joint_positions = True


class JointStatePublisher(Node):
    def __init__(self):
        super().__init__('joint_state_publisher')
        
        # Declare parameters
        self.declare_parameter('port', '/dev/cu.usbmodem1301')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('publish_rate', 50.0)  # Hz
        self.declare_parameter('num_joints', 5)
        
        # Get parameters
        self.serial_port = self.get_parameter('port').value
        self.baudrate = self.get_parameter('baudrate').value
        self.publish_rate = self.get_parameter('publish_rate').value
        self.num_joints = self.get_parameter('num_joints').value
        
        self.get_logger().info(f"Serial port: {self.serial_port}")
        self.get_logger().info(f"Baudrate: {self.baudrate}")
        self.get_logger().info(f"Publish rate: {self.publish_rate} Hz")
        self.get_logger().info(f"Number of joints: {self.num_joints}")
        
        # Initialize joint states
        self.joint_positions = [0.0] * self.num_joints
        self.joint_names = [f'joint_{i}' for i in range(self.num_joints)]
        self.lock = threading.Lock()
        
        # Create JointState publisher
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        self.publisher = self.create_publisher(
            JointState, 
            '/joint_states', 
            qos_profile
        )
        
        # Create timer for publishing
        period = 1.0 / self.publish_rate
        self.timer = self.create_timer(period, self.publish_joint_state)
        
        # Serial port setup
        self.ser = None
        self.serial_thread = None
        self.running = True
        
        # Connect to serial port
        self.connect_serial()
        
    def connect_serial(self):
        """Connect to serial port and start reading thread"""
        try:
            self.ser = Serial(
                port=self.serial_port,
                baudrate=self.baudrate,
                timeout=1.0
            )
            self.get_logger().info(f"Connected to {self.serial_port} at {self.baudrate} baud")
            
            # Start serial reading thread
            self.serial_thread = threading.Thread(
                target=self.read_serial_data,
                daemon=True
            )
            self.serial_thread.start()
            
        except SerialException as e:
            self.get_logger().error(f"Failed to open serial port: {e}")
            self.get_logger().error(f"Available ports: {list_ports.comports()}")
    
    def read_serial_data(self):
        """Read data from serial port in a separate thread"""
        # Regex pattern for encoder position: "Encoder #<number> -> <position>"
        encoder_pattern = re.compile(r'Encoder #(\d+)\s*->\s*([-\d]+)')
        # Regex pattern for button press: "Encoder #<number> pressed"
        press_pattern = re.compile(r'Encoder #(\d+)\s+pressed')
        
        while self.running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8').strip()
                    
                    if not line:
                        continue
                    
                    # Try to match encoder position
                    match = encoder_pattern.search(line)
                    if match:
                        enc_id = int(match.group(1))
                        position = float(match.group(2))
                        
                        if 0 <= enc_id < self.num_joints:
                            with self.lock:
                                self.joint_positions[enc_id] = position
                            self.get_logger().debug(
                                f"Updated joint_{enc_id}: {position}"
                            )
                    
                    # Try to match button press
                    press_match = press_pattern.search(line)
                    if press_match:
                        enc_id = int(press_match.group(1))
                        self.get_logger().info(f"Button pressed on encoder {enc_id}")
                    
            except UnicodeDecodeError:
                self.get_logger().warn("Failed to decode serial data")
                continue
            except Exception as e:
                self.get_logger().error(f"Error reading serial data: {e}")
                continue
    
    def publish_joint_state(self):
        """Publish current joint state"""
        try:
            joint_state = JointState()
            joint_state.header.stamp = self.get_clock().now().to_msg()
            joint_state.header.frame_id = 'world'
            
            joint_state.name = self.joint_names
            
            with self.lock:
                # Convert encoder positions to radians
                # Each tick = 360/24 = 15 degrees
                # Convert to radians: degrees * π/180 = ticks * (360/24) * (π/180) = ticks * π/12
                # mod tick with 24 ticks per revolution 
                self.joint_positions = [tick % 24 for tick in self.joint_positions]
                # if tick is less than -12, add 24
                self.joint_positions = [tick + 24 if tick < -12 else tick for tick in self.joint_positions]
                # if tick is greater than 12, subtract 24
                self.joint_positions = [tick if -12 <= tick <= 12 else int(tick - 24) for tick in self.joint_positions]

                # debug: scroll joint positions by one
                if scroll_joint_positions:
                    self.joint_positions = self.joint_positions[1:] + self.joint_positions[:1]

                assert all(-12 <= tick <= 12 for tick in self.joint_positions), "Joint positions are not within -12 to 12"

                joint_state.position = [tick * math.pi / 12.0 for tick in self.joint_positions]
            
            # Optional: set velocity and effort to zeros
            joint_state.velocity = [0.0] * self.num_joints
            joint_state.effort = [0.0] * self.num_joints
            
            self.publisher.publish(joint_state)
            self.get_logger().debug("Published joint state")
            
        except Exception as e:
            self.get_logger().error(f"Error publishing joint state: {e}")
    
    def destroy_node(self):
        """Clean up resources"""
        self.running = False
        if self.ser and self.ser.is_open:
            self.ser.close()
            self.get_logger().info("Serial port closed")
        
        if self.serial_thread:
            self.serial_thread.join(timeout=2.0)
        
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    
    node = None
    try:
        node = JointStatePublisher()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None and rclpy.ok():
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
