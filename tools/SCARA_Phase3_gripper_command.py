#!/usr/bin/env python3
"""Command the SCARA two-finger gripper through its ROS 2 position controller."""
import argparse
import sys
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

OPEN_POSITION = 0.0
CLOSED_POSITION = 0.015
HALF_POSITION = 0.0075
COMMAND_TOPIC = "/gripper_controller/commands"


def main():
    parser = argparse.ArgumentParser(description="Open or close the SCARA gripper.")
    parser.add_argument("action", choices=("open", "half", "close"))
    parser.add_argument("--position", type=float, default=None,
                        help="Custom symmetric position in metres.")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    preset = {"open": OPEN_POSITION, "half": HALF_POSITION,
              "close": CLOSED_POSITION}
    position = preset[args.action] if args.position is None else args.position

    if not 0.0 <= position <= CLOSED_POSITION:
        print(f"Position must be between 0 and {CLOSED_POSITION} metres.",
              file=sys.stderr)
        return 2
    if args.timeout <= 0:
        print("Timeout must be greater than zero.", file=sys.stderr)
        return 2

    rclpy.init()
    node = Node("scara_gripper_command")
    publisher = node.create_publisher(Float64MultiArray, COMMAND_TOPIC, 10)
    try:
        deadline = time.monotonic() + args.timeout
        while publisher.get_subscription_count() == 0 and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)

        if publisher.get_subscription_count() == 0:
            node.get_logger().error(
                f"No subscriber on {COMMAND_TOPIC}; is gripper_controller active?"
            )
            return 1

        msg = Float64MultiArray()
        msg.data = [position, position]
        publisher.publish(msg)
        rclpy.spin_once(node, timeout_sec=0.2)
        node.get_logger().info(
            f"Sent {args.action}: left={position:.4f} m, right={position:.4f} m"
        )
        return 0
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
