"""Launch the first ROS 2 graph directly, without requiring colcon installation."""
import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, RegisterEventHandler, Shutdown
from launch.event_handlers import OnProcessExit
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "guardian_ros.py")
    arguments = [DeclareLaunchArgument("bind", default_value="127.0.0.1"),
                 DeclareLaunchArgument("port", default_value="8082"),
                 DeclareLaunchArgument("source", default_value="http://127.0.0.1:8080/stream.mjpg")]
    processes = [ExecuteProcess(cmd=["python3", "-u", script, role, "--bind", LaunchConfiguration("bind"),
                                    "--port", LaunchConfiguration("port"), "--source", LaunchConfiguration("source")],
                                name="guardian_" + role, output="screen")
                 for role in ("camera", "detector", "tracker", "viewer")]
    handlers = [RegisterEventHandler(OnProcessExit(target_action=process,
                                                  on_exit=[Shutdown(reason="Guardian node exited")]))
                for process in processes]
    return LaunchDescription(arguments + handlers + processes)
