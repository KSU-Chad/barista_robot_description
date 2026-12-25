import os
from ament_index_python.packages import (get_package_prefix, get_package_share_directory)
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.substitutions import (PathJoinSubstitution, Command)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import SetParameter, Node
from launch_ros.parameter_descriptions import ParameterValue

# ROS2 Launch System will look for this function definition #
def generate_launch_description():

    # Get Package Directory #
    pkg_barista = get_package_share_directory('barista_robot_description')
    gz_sim_pkg = get_package_share_directory("ros_gz_sim")

    # Set the Path to Robot Mesh Models for Loading in Gazebo Sim #
    # NOTE: Do this BEFORE launching Gazebo Sim #
    install_dir_path = (get_package_prefix('barista_robot_description') + "/share")
    meshes_path = os.path.join(pkg_barista, "meshes")
    gazebo_resource_paths = [install_dir_path, meshes_path]
    if "GZ_SIM_RESOURCE_PATH" in os.environ:
        for resource_path in gazebo_resource_paths:
            if resource_path not in os.environ["GZ_SIM_RESOURCE_PATH"]:
                os.environ["GZ_SIM_RESOURCE_PATH"] += (':' + resource_path)
    else:
        os.environ["GZ_SIM_RESOURCE_PATH"] = (':'.join(gazebo_resource_paths))

    # Setup to launch the simulator and Gazebo world
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_sim_pkg, 'launch', 'gz_sim.launch.py')),
            launch_arguments={'gz_args': [
            '-r ',  # <-- start unpaused
            PathJoinSubstitution([pkg_barista, 'world', 'barista_land.sdf'])
        ]}.items(),
    )

    # Define the robot model files to be used
    robot_desc_file = "barista_robot_model.urdf.xacro"
    robot_desc_path = os.path.join(pkg_barista, "xacro", robot_desc_file)

    robot_name_1 = "rick"
    robot_name_2 = "morty"

    # Load Robot State Publisher 1
    rsp_robot1 = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        namespace=robot_name_1,
        parameters=[{'frame_prefix': robot_name_1 + '/',
                    'robot_description': ParameterValue(Command(['xacro ', robot_desc_path, ' robot_name:=', robot_name_1, ' color:=red']), value_type=str)}],
        output="screen"
    )

    # Load Robot State Publisher 2
    rsp_robot2 = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher_node',
        namespace=robot_name_2,
        parameters=[{'frame_prefix': robot_name_2 + '/',
                    'robot_description': ParameterValue(Command(['xacro ', robot_desc_path, ' robot_name:=', robot_name_2, ' color:=blue']), value_type=str)}],
        output="screen"
    )

    # Spawn Robot 1
    spawn_robot1 = Node(
        package="ros_gz_sim",
        executable="create",
        name="my_robot_spawn",
        namespace=robot_name_1,
        arguments=[
            "-name", robot_name_1,
            "-allow_renaming", "true",
            "-topic", "/" + robot_name_1 + "/robot_description",
            "-x", "0.0",
            "-y", "0.0",
            "-z", "0.11",
            "-Y", "0.0",
        ],
        output="screen",
    )

    # Spawn Robot 2
    spawn_robot2 = Node(
        package="ros_gz_sim",
        executable="create",
        name="my_robot_spawn",
        namespace=robot_name_2,
        arguments=[
            "-name", robot_name_2,
            "-allow_renaming", "true",
            "-topic", "/" + robot_name_2 + "/robot_description",
            "-x", "1.0",
            "-y", "0.0",
            "-z", "0.11",
            "-Y", "0.0",
        ],
        output="screen",
    )

    # Static TF: world -> odom (x must match the spawn pose above)
    odom_tf_robot1 = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="rick_odom_tf",
        arguments=["--x", "0.0", "--frame-id", "world", "--child-frame-id", robot_name_1 + "/odom"],
    )

    odom_tf_robot2 = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="morty_odom_tf",
        arguments=["--x", "1.0", "--frame-id", "world", "--child-frame-id", robot_name_2 + "/odom"],
    )

    # ROS-Gazebo Bridge
    gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="gz_bridge",
        arguments=[
            "/clock" + "@rosgraph_msgs/msg/Clock" + "[gz.msgs.Clock",
            "/tf" + "@tf2_msgs/msg/TFMessage" + "[gz.msgs.Pose_V",
            "/rick/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            "/morty/cmd_vel" + "@geometry_msgs/msg/Twist" + "@gz.msgs.Twist",
            "/rick/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            "/morty/odom" + "@nav_msgs/msg/Odometry" + "[gz.msgs.Odometry",
            "/rick/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
            "/morty/joint_states" + "@sensor_msgs/msg/JointState" + "[gz.msgs.Model",
            "/rick/scan" + "@sensor_msgs/msg/LaserScan" + "[gz.msgs.LaserScan",
            "/morty/scan" + "@sensor_msgs/msg/LaserScan" + "[gz.msgs.LaserScan",
        ],
        output="screen",
    )


    # RViz
    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz_node",
        arguments=["-d", os.path.join(pkg_barista, "rviz", "view_two_bots.rviz")],
        output="screen",
    )

    # Create and Return the Launch Description Object #
    return LaunchDescription(
        [
            # Sets use_sim_time for all nodes started below #
            SetParameter(name="use_sim_time", value=True),
            gz_sim,
            rsp_robot1,
            rsp_robot2,
            spawn_robot1,
            spawn_robot2,
            odom_tf_robot1,
            odom_tf_robot2,
            gz_bridge,
            rviz_node
        ]
    )