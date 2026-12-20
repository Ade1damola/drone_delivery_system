import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from master_ros2_interface.msg import DronePosition, DroneBattery
from rcl_interfaces.msg import SetParametersResult

class SubscriberNode(Node):
    def __init__(self):
        super().__init__('flight_monitor')
        
        self.declare_parameter('battery_warn_pct', 30.0)
        
        qos_profile = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            reliability=ReliabilityPolicy.BEST_EFFORT,
        )
        
        self.drone_position_subscriber_ = self.create_subscription(DronePosition, '/drone/position', self.position_callback, qos_profile)
        self.drone_battery_subscriber_ = self.create_subscription(DroneBattery, '/drone/battery', self.battery_callback, qos_profile)

    def position_callback(self, msg):
        self.get_logger().info(f"Received Drone Position: {msg}")

    def battery_callback(self, msg):
        battery_warn_pct = self.get_parameter('battery_warn_pct').value
        if msg.charge <= battery_warn_pct:
            self.get_logger().warn(f"Battery low: {msg.charge}% remaining!")
        self.get_logger().info(f"Received Drone Battery: {msg}")
        
def main(args=None):
    rclpy.init(args=args)
    node = SubscriberNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.get_logger().info("Shutting down Flight Monitor Node...")
            node.destroy_node()
            rclpy.shutdown()
        
if __name__ == '__main__':
    main()