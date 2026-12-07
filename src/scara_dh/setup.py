from setuptools import find_packages, setup

package_name = 'scara_dh'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='SCARA Project',
    maintainer_email='maintainer@example.com',
    description='Standalone SCARA RRPR FK/IK using the modified DH convention in Modern Robotics Appendix C',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'demo_dh = scara_dh.demo_dh:main',
            'fk_dh = scara_dh.cli_dh:fk_main',
            'ik_dh = scara_dh.cli_dh:ik_main',
            'menu_dh = scara_dh.menu_cli:main',

        ],
    },
)
