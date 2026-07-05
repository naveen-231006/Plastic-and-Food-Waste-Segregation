import os
from glob import glob
from setuptools import setup

package_name = 'waste_sorting_controller'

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
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='naveen-231006',
    maintainer_email='naveen231006@gmail.com',
    description='Waste sorting servo flap controller',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'sorting_node = waste_sorting_controller.sorting_node:main',
        ],
    },
)
