from setuptools import setup
import os
from glob import glob

package_name = 'avl_cam_bev'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'transforms3d'],
    zip_safe=True,
    maintainer='Chris Musonda',
    maintainer_email='cbmusonda@avl.edu',
    description='Multi-camera BEV perception for AVL autonomous vehicle',
    license='MIT',
    entry_points={
        'console_scripts': [
            'bev_node = avl_cam_bev.bev_node:main',
        ],
    },
)
