from setuptools import setup
from glob import glob
import os

package_name = 'scara_workcell'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.sdf')),
        (os.path.join('share', package_name, 'scripts'), glob('scripts/*.sh')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='scara_user',
    maintainer_email='scara@example.invalid',
    description='Gazebo SCARA workcell and D-H IK trajectory demonstration',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'task_demo = scara_workcell.task_demo:main',
        ],
    },
)
