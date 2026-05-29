from setuptools import find_packages, setup

package_name = 'seat_presence_detector'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='your name',
    maintainer_email='ritalike4399@gmail.com',
    description='Study Buddy Pupper: pressure-sensor seat-presence detection node.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'seat_detector = seat_presence_detector.seat_presence:main',
            'study_buddy = seat_presence_detector.study_buddy_fsm:main',
        ],
    },
)
