from glob import glob

from setuptools import find_packages, setup

package_name = 'ros_imu'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='vatel',
    maintainer_email='vatelvandell@gmail.com',
    description='Publishes MPU-6500 gyro and accelerometer readings',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'imu_node = ros_imu.imu_node:main',
        ],
    },
)
