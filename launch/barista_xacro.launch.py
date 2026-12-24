import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node, SetParameter
from launch.conditions import IfCondition
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import PythonExpression

# ROS2 Launch System will look for this function definition #
def generate_launch_description():

    ####### DATA INPUT ##########
    urdf_file = 'barista_robot_model.urdf.xacro'
    rviz_file = 'view_bot.rviz'
    package_description = 'barista_robot_description'
    ####### DATA INPUT END ##########

    pkg = get_package_share_directory(package_description)
    robot_desc_path = os.path.join(pkg, 'xacro', urdf_file)
    rviz_config_dir = os.path.join(get_package_share_directory(package_description), 'rviz', 'view_bot.rviz')
    rviz_no_laser = os.path.join(pkg, 'rviz', 'view_bot_no_laser.rviz')
    world_path = os.path.join(pkg, 'world', 'barista_land.sdf')

    # Start Gazebo #
    set_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH', value=os.path.dirname(pkg))

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'),
            'launch', 'gz_sim.launch.py')),
            launch_arguments={'gz_args': f'-r {world_path}'}.items())

    # Robot State Publisher #
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        emulate_tty=True,
        parameters=[{'robot_description': ParameterValue(
            Command(['xacro ', robot_desc_path,
                     ' include_laser:=', LaunchConfiguration('include_laser')]),
            value_type=str)}],
        output='screen')

    # Spawn the Robot #
    declare_spawn_model_name = DeclareLaunchArgument(
        'model_name', default_value='barista_robot', description='Model Spawn Name')
    declare_spawn_x = DeclareLaunchArgument('x', default_value='0.0')
    declare_spawn_y = DeclareLaunchArgument('y', default_value='0.0')
    declare_spawn_z = DeclareLaunchArgument('z', default_value='0.11')
    declare_spawn_yaw = DeclareLaunchArgument('yaw', default_value='0.0')
    declare_include_laser = DeclareLaunchArgument('include_laser', default_value='true')

    gz_spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        name='barista_spawn',
        arguments=[
            '-name', LaunchConfiguration('model_name'),
            '-allow_renaming', 'true',
            '-topic', 'robot_description',
            '-x', LaunchConfiguration('x'),
            '-y', LaunchConfiguration('y'),
            '-z', LaunchConfiguration('z'),
            '-Y', LaunchConfiguration('yaw'),
        ],
        output='screen')

    # ROS-Gazebo Bridge #
    gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='gz_bridge',
        arguments=[
            "/clock" + "@rosgraph_msgs/msg/Clock" + "[gz.msgs.Clock",
            "/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
            "/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            "/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
        ],
        output='screen')

    scan_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='scan_bridge',
        arguments=['/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'],
        condition=IfCondition(LaunchConfiguration('include_laser')),
        output='screen')

    # RVIZ #
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz_node',
        arguments=['-d', PythonExpression([
            "'", rviz_config_dir, "' if '", LaunchConfiguration('include_laser'),
            "' == 'true' else '", rviz_no_laser, "'"])],
        output='screen')

    return LaunchDescription([
        SetParameter(name='use_sim_time', value=True),
        declare_spawn_model_name,
        declare_spawn_x,
        declare_spawn_y,
        declare_spawn_z,
        declare_spawn_yaw,
        declare_include_laser,
        set_resource_path,
        gazebo,
        robot_state_publisher_node,
        gz_spawn_entity,
        gz_bridge,
        rviz_node,
        scan_bridge,
    ])