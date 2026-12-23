import rclpy
from rclpy.node import Node
from master_ros2_interface.srv import ValidateAddress
from rcl_interfaces.msg import SetParametersResult

class MissionValidator(Node):
    def __init__(self):
        super().__init__('mission_validator')
        
        self.declare_parameter('serviceable_zones', ['Lagos Island', 'Victoria Island', 'Lekki', 'Ikoyi', 'Yaba'])
        self.declare_parameter('max_payload_kg', 5.0)
        self.declare_parameter('base_flight_time_sec', 180.0)
        self.declare_parameter('express_multiplier', 0.7)
        self.declare_parameter('emergency_multiplier', 0.5)
        self.declare_parameter('max_flight_time_sec', 600.0)
        
        self.srv = self.create_service(ValidateAddress, '/validate_address', self.handle_validate_address)
        self.get_logger().info('Started Address Validator Server')
        
        self.add_on_set_parameters_callback(self.parameter_callback)

    def parameter_callback(self, params):
        for param in params:
            if param.name == 'serviceable_zones':
                if len(param.value) == 0:
                    return SetParametersResult(
                        successful=False,
                        reason='Zones list cannot be empty'
                    )

            elif param.name == 'max_payload_kg':
                if param.value <= 0:
                    return SetParametersResult(
                        successful=False,
                        reason='max_payload_kg must be greater than 0'
                    )

            elif param.name == 'base_flight_time_sec':
                if param.value <= 0:
                    return SetParametersResult(
                        successful=False,
                        reason='base_flight_time_sec must be greater than 0'
                    )

            elif param.name == 'express_multiplier':
                if param.value <= 0:
                    return SetParametersResult(
                        successful=False,
                        reason='express_multiplier must be greater than 0'
                    )

            elif param.name == 'emergency_multiplier':
                if param.value <= 0:
                    return SetParametersResult(
                        successful=False,
                        reason='emergency_multiplier must be greater than 0'
                    )

            elif param.name == 'max_flight_time_sec':
                if param.value <= 0:
                    return SetParametersResult(
                        successful=False,
                        reason='max_flight_time_sec must be greater than 0'
                    )

        return SetParametersResult(successful=True)

    def handle_validate_address(self, request, response):
        serviceable_zones = self.get_parameter('serviceable_zones').value
        max_payload_kg = float(self.get_parameter('max_payload_kg').value)
        base_flight_time_sec = float(self.get_parameter('base_flight_time_sec').value)
        express_multiplier = float(self.get_parameter('express_multiplier').value)
        emergency_multiplier = float(self.get_parameter('emergency_multiplier').value)
        max_flight_time_sec = float(self.get_parameter('max_flight_time_sec').value)
        
        response.max_payload = max_payload_kg
        
        address = request.address.lower().strip()
        if not any(zone.lower() in address for zone in serviceable_zones):
            response.is_valid = False
            response.reason = f"Address '{request.address}' is not in a serviceable zone."
            response.estimated_flight_time = 0
            return response
        
        payload = request.payload
        if payload > max_payload_kg:
            response.is_valid = False
            response.reason = f"Payload weight {payload} kg exceeds the maximum allowed {max_payload_kg} kg."
            response.estimated_flight_time = 0
            return response
        
        priority = request.priority.lower()
        if priority not in ['standard', 'express', 'emergency']:
            response.is_valid = False
            response.reason = f"Priority '{priority}' is not valid. Must be 'standard', 'express', or 'emergency'."
            response.estimated_flight_time = 0
            return response
        if priority == 'emergency':
            flight_time_sec = base_flight_time_sec * emergency_multiplier
        elif priority == 'express':
            flight_time_sec = base_flight_time_sec * express_multiplier
        else:
            flight_time_sec = base_flight_time_sec
        
        if flight_time_sec > max_flight_time_sec:
            response.is_valid = False
            response.reason = f"Estimated flight time {flight_time_sec} sec exceeds the limit of {max_flight_time_sec} sec."
            response.estimated_flight_time = 0
            return response
        
        response.is_valid = True
        response.reason = "Validated"
        response.estimated_flight_time = int(round(flight_time_sec))
        return response
    
def main(args=None):
    rclpy.init(args=args)
    node = MissionValidator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        
if __name__ == '__main__':
    main()