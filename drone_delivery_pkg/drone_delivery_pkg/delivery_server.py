import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from master_ros2_interface.action import DeliverPackage


class DeliveryServer(Node):
    def __init__(self):
        super().__init__('delivery_server')

        self.declare_parameter('total_distance_m', 3500.0)
        self.declare_parameter('flight_speed_ms', 12.5)
        self.declare_parameter('min_battery_pct', 15.0)

        self._callback_group = ReentrantCallbackGroup()
        self._action_server = ActionServer(self,DeliverPackage,'/deliver_package',
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=self._callback_group,
        )
        self.get_logger().info('Started Delivery Server')

    def goal_callback(self, goal_request):
        self.get_logger().info(f'Goal received: id = {goal_request.delivery_id}, address = {goal_request.address}, payload = {goal_request.payload}kg, priority = {goal_request.priority}')
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        self.get_logger().info('Cancel request accepted.')
        return CancelResponse.ACCEPT

    def execute_callback(self, goal_handle):
        phases = [('Ascending', 5),('En route', 20),('Descending', 5),('Returning', 15),]
        total_steps = sum(sec for _, sec in phases)

        battery = 100.0
        step = 0
        start = time.monotonic()
        delivery_id = goal_handle.request.delivery_id

        feedback = DeliverPackage.Feedback()
        result = DeliverPackage.Result()
        result.delivery_id = delivery_id

        for phase_name, phase_sec in phases:
            for i in range(phase_sec):
                if goal_handle.is_cancel_requested:
                    goal_handle.canceled()
                    result.success = False
                    result.duration = int(round(time.monotonic() - start))
                    result.notes = 'Cancelled by ground control client'
                    return result

                min_battery = float(self.get_parameter('min_battery_pct').value)
                if battery < min_battery:
                    goal_handle.abort()
                    result.success = False
                    result.duration = int(round(time.monotonic() - start))
                    result.notes = f'Aborted: battery at {battery:.1f} %'
                    return result

                step += 1
                total_distance = float(self.get_parameter('total_distance_m').value)
                speed = float(self.get_parameter('flight_speed_ms').value)
                distance_left = max(0.0, total_distance * (1.0 - step / total_steps)) 

                feedback.phase = phase_name
                feedback.distance = distance_left
                feedback.battery_percentage = int(round(battery))
                feedback.elapsed_time = step
                goal_handle.publish_feedback(feedback)

                time.sleep(1.0)
                battery = max(0.0, battery - 1.2)

        goal_handle.succeed()
        result.success = True
        result.duration = int(round(time.monotonic() - start))
        result.notes = 'Delivered'
        return result


def main(args=None):
    rclpy.init(args=args)
    node = DeliveryServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
