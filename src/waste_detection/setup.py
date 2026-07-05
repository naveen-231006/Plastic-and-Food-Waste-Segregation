import os
from glob import glob
from setuptools import setup

package_name = 'waste_detection'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Install launch files
        (os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
        # Install model directory README
        (os.path.join('share', package_name, 'model'),
            glob(os.path.join('model', '*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='naveen-231006',
    maintainer_email='naveen231006@gmail.com',
    description='YOLOv11 waste detection and classification node',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'yolo_detection_node = waste_detection.yolo_detection_node:main',
            'trt_detection_node = waste_detection.trt_detection_node:main',
            'mock_detection_node = waste_detection.mock_detection_node:main',
            'sensor_fusion_node = waste_detection.sensor_fusion_node:main',
            'load_cell_sim_node = waste_detection.load_cell_sim_node:main',
        ],
    },
)
