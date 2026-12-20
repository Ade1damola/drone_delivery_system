import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from master_ros2_interface.msg import DronePosition, DroneBattery
from rcl_interfaces.msg import SetParametersResult, ParameterDescriptor, ParameterType

import math

class PublisherNode(Node):
    def __init__(self):
        super().__init__('telemetry_publisher')
        
        self.heading = 0.0
        self.charge = 100.0
        self.timer = None

        self.declare_parameter('drone_id', 'drone_alpha')
        descriptor = ParameterDescriptor(dynamic_typing=True)
        self.declare_parameter('publish_rate_hz', 5.0, descriptor)
        
        qos_profile = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            reliability=ReliabilityPolicy.BEST_EFFORT,
        )
        
        self.drone_position_publisher_ = self.create_publisher(DronePosition, '/drone/position', qos_profile)
        self.drone_battery_publisher_ = self.create_publisher(DroneBattery, '/drone/battery', qos_profile)
        
        self.add_on_set_parameters_callback(self.parameter_callback)
        
        self.reset_timer(self.get_parameter('publish_rate_hz').value)
        
    def reset_timer(self, publish_rate_hz):
        if self.timer is not None:
            self.timer.cancel()
            self.timer.destroy()
        self.timer = self.create_timer(1.0 / publish_rate_hz, self.publish_messages)

    def parameter_callback(self, params):
        for param in params:
            if param.name == 'publish_rate_hz':
                if param.type_ not in (Parameter.Type.DOUBLE, Parameter.Type.INTEGER) or float(param.value) <= 0.0:
                    return SetParametersResult(
                        successful=False, 
                        reason="publish_rate_hz must be a positive number (integer or float) greater than 0."
                    )
                    
            new_rate = float(param.value)
            self.get_logger().info(f"Updating publish rate to {new_rate} Hz")
            self.reset_timer(new_rate)
        return SetParametersResult(successful=True)
        
    def publish_messages(self):
        self.publish_position()
        self.publish_battery()

    def publish_position(self):
        position_msg = DronePosition()
        position_msg.drone_id = str(self.get_parameter('drone_id').value)
        position_msg.latitude = 6.5244 + math.sin(math.radians(self.heading)) * 0.001
        position_msg.longitude = 3.3792 + math.cos(math.radians(self.heading)) * 0.001
        position_msg.altitude = 120.0
        position_msg.speed = 12.5
        position_msg.heading = self.heading % 360.0
        position_msg.timestamp = self.get_clock().now().to_msg()
        
        self.drone_position_publisher_.publish(position_msg)
        self.get_logger().info(f"Publishing Drone Position: {position_msg}")
            
        self.heading += 2.0
            
            
    def publish_battery(self):
        battery_msg = DroneBattery()
        battery_msg.drone_id = str(self.get_parameter('drone_id').value)
        battery_msg.charge = self.charge
        battery_msg.voltage = 22.2 * (self.charge / 100.0)
        battery_msg.estimated_range = int(5000 * (self.charge / 100.0))
        battery_msg.timestamp = self.get_clock().now().to_msg()
            
        self.drone_battery_publisher_.publish(battery_msg)
        self.get_logger().info(f"Publishing Drone Battery: {battery_msg}")
            
        self.charge -= 0.05
        if self.charge <= 0:
            self.charge = 0.0
  
def main(args=None):
    rclpy.init(args=args)
    node = PublisherNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.get_logger().info("Shutting down Telemetry Publisher Node...")
            node.destroy_node()
            rclpy.shutdown()
        
if __name__ == '__main__':
    main()
