from glob import glob

from setuptools import setup

package_name = 'ros_launch'

setup(
    name=package_name,
    version='0.0.0',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='vatel',
    maintainer_email='vatelvandell@gmail.com',
    description='Launch files that bring up the Feline Follower robot',
    license='TODO: License declaration',
)
