from launch import LaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    params_file = PathJoinSubstitution([
        FindPackageShare('drone_delivery_pkg'),
        'config',
        'drone_params.yaml',
    ])

    return LaunchDescription([
        Node(
            package='drone_delivery_pkg',
            executable='telemetry_publisher',
            name='telemetry_publisher',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='drone_delivery_pkg',
            executable='mission_validator',
            name='mission_validator',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='drone_delivery_pkg',
            executable='delivery_server',
            name='delivery_server',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='drone_delivery_pkg',
            executable='flight_monitor',
            name='flight_monitor',
            parameters=[params_file],
            output='screen',
        ),
    ])
