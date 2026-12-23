import uuid
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from master_ros2_interface.srv import ValidateAddress
from master_ros2_interface.action import DeliverPackage


class GroundControl(Node):
    def __init__(self):
        super().__init__('ground_control')

        self.declare_parameter('address', '45 Marina Street, Lagos Island')
        self.declare_parameter('payload_kg', 2.5)
        self.declare_parameter('priority', 'express')
        self.declare_parameter('cancel_after_sec', 15.0)

        self.validator = self.create_client(ValidateAddress, '/validate_address')
        self.action_client = ActionClient(self, DeliverPackage, '/deliver_package')

        self.delivery_id = uuid.uuid4().hex[:8]
        self.cancel_timer = None
        self.done = False

    def _clear_timer(self):
        if self.cancel_timer is not None:
            self.cancel_timer.cancel()
            self.cancel_timer.destroy()
            self.cancel_timer = None

    def run_mission(self) -> bool:
        if not self.validator.wait_for_service(timeout_sec=5.0):
            self.get_logger().error('Mission Validator not available')
            return False

        request = ValidateAddress.Request()
        request.address = str(self.get_parameter('address').value)
        request.payload = float(self.get_parameter('payload_kg').value)
        request.priority = str(self.get_parameter('priority').value)
        
        self.get_logger().info(f'Validating mission [{self.delivery_id}]: address: "{request.address}", payload= {request.payload} kg, priority: {request.priority}')

        future = self.validator.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
        if not future.done():
            self.get_logger().error('Validation timed out after 5 s.')
            return False
        result = future.result()

        if result is None or not result.is_valid:
            reason = result.reason if result else 'no response'
            self.get_logger().warn(f'Validation failed: {reason}')
            return False

        self.get_logger().info(f'Mission Validated. The estimated flight time is {result.estimated_flight_time:.0f}s.')

        if not self.action_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error('Delivery Server not available')
            return False

        goal = DeliverPackage.Goal()
        goal.delivery_id = self.delivery_id
        goal.address = request.address
        goal.payload = request.payload
        goal.priority = request.priority

        send_future = self.action_client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback,
        )
        send_future.add_done_callback(self.goal_callback)
        return True

    def goal_callback(self, future):
        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().warn('Goal rejected.')
            self.done = True
            return

        self.get_logger().info(f'Delivery with ID {self.delivery_id} accepted.')

        cancel_after = float(self.get_parameter('cancel_after_sec').value)
        if cancel_after > 0.0:
            self.cancel_timer = self.create_timer(
                cancel_after,
                lambda h=goal_handle: self.cancel_callback(h),
            )

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)

    def cancel_callback(self, goal_handle):
        self._clear_timer()
        if not self.done:
            self.get_logger().info('Requesting cancellation...')
            goal_handle.cancel_goal_async()

    def feedback_callback(self, feedback_msg):
        fb = feedback_msg.feedback
        self.get_logger().info(
            f'Phase: {fb.phase}, Distance: {fb.distance:.1f}m, Battery Percentage: {fb.battery_percentage}%, Elasped Time:{fb.elapsed_time}s'
        )

    def result_callback(self, future):
        self._clear_timer()
        wrapped = future.result()
        if wrapped is not None:
            r = wrapped.result
            self.get_logger().info(
                f'Outcome: Delivery ID: {r.delivery_id}, Duration: {r.duration}s, Note: {r.notes}'
            )
        self.done = True


def main(args=None):
    rclpy.init(args=args)
    node = GroundControl()
    try:
        if node.run_mission():
            while rclpy.ok() and not node.done:
                rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        node._clear_timer()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
