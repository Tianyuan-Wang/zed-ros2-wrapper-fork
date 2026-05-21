#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, NotSubstitution, AndSubstitution
from launch.conditions import IfCondition
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    ld = LaunchDescription()

    is_servo_pub_tf_arg = DeclareLaunchArgument('is_servo_pub_tf', default_value='true',  choices=['true', 'false'], description='Choose to let the onboard servo publish TF or the ZED X publish TF.')
    is_skip_servo_arg   = DeclareLaunchArgument('is_skip_servo',   default_value='false', choices=['true', 'false'], description='Whether to skip launching the servo control node.')
    namespace_arg       = DeclareLaunchArgument('namespace',       default_value='',      description='Namespace passed through to the ZED wrapper launch.')
    # camera_name_arg     = DeclareLaunchArgument('camera_name',     default_value='zed',   description='Camera name passed through to the ZED wrapper launch.')
    # node_name_arg       = DeclareLaunchArgument('node_name',       default_value='zed_node', description='Node name passed through to the ZED wrapper launch.')

    for action in [
        is_servo_pub_tf_arg,
        is_skip_servo_arg,
        namespace_arg,
        # camera_name_arg,
        # node_name_arg,
    ]:
        ld.add_action(action)

    # 如果 servo 没有被跳过，并且选择 servo 发布 TF，则 servo 发布 TF
    is_servo_publish_tf = AndSubstitution(
        LaunchConfiguration('is_servo_pub_tf'),
        NotSubstitution(LaunchConfiguration('is_skip_servo'))
    )

    # 如果不选择 servo 发布 TF，则由 ZED 发布 TF
    is_zed_publish_tf = NotSubstitution(
        LaunchConfiguration('is_servo_pub_tf')
    )

    zed_wrapper_launch_path = PathJoinSubstitution([FindPackageShare('zed_wrapper'), 'launch', 'zed_camera.launch.py'])

    zed_cam_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(zed_wrapper_launch_path),
        launch_arguments={
            'camera_model':   'zedx',
            'namespace':      LaunchConfiguration('namespace'),
            # 'camera_name':    LaunchConfiguration('camera_name'),
            # 'node_name':      LaunchConfiguration('node_name'),
            'publish_tf':     is_zed_publish_tf,
            'publish_map_tf': 'true',
            'publish_imu_tf': 'false',
        }.items()
    )
    ld.add_action(zed_cam_launch)

    """
    ZED 相机相对于 shaft_centre 的静态 TF.

    情况 1:
    ZED 发布自身 TF 时:
        zed_camera_link -> shaft_centre

    情况 2:
    Servo 发布 TF 时:
        shaft_centre -> zed_camera_link
    """

    static_tf_zed_x_do_pub = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='depth_camera_static_tf_zed_parent',
        arguments=[
            '-0.08932572', '0.0', '0.03334841',
            '0', '-0.2513', '0',
            'zed_camera_link',
            'shaft_centre'
        ],
        condition=IfCondition(is_zed_publish_tf),
        output='screen'
    )
    ld.add_action(static_tf_zed_x_do_pub)

    static_tf_zed_x_no_pub = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='depth_camera_static_tf_servo_parent',
        arguments=[
            '0.08932572', '0.0', '-0.03334841',
            '0', '0.2513', '0',
            'shaft_centre',
            'zed_camera_link'
        ],
        condition=IfCondition(is_servo_publish_tf),
        output='screen'
    )
    ld.add_action(static_tf_zed_x_no_pub)

    return ld
