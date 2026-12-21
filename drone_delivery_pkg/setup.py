from glob import glob
import os
from setuptools import find_packages, setup

package_name = 'drone_delivery_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ubuntu24',
    maintainer_email='ubuntu24@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'telemetry_publisher = drone_delivery_pkg.telemetry_publisher:main',
            'flight_monitor = drone_delivery_pkg.flight_monitor:main',
            'mission_validator = drone_delivery_pkg.mission_validator:main',
            'delivery_server = drone_delivery_pkg.delivery_server:main',
            'ground_control = drone_delivery_pkg.ground_control:main',
        ],
    },
)
