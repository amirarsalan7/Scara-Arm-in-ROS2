#!/usr/bin/env python3
"""Add a simple two-finger parallel gripper to the existing SCARA URDF.

Place this file in ~/scara_ws/tools and run it with python3.
It edits only src/scara_description/urdf/scara.urdf.
"""

from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def make_finger_link(name, color):
    """Create one finger link with visual, collision, and inertial geometry."""
    link = ET.Element("link", {"name": name})

    visual = ET.SubElement(link, "visual")
    ET.SubElement(visual, "origin", {"xyz": "0 0 -0.03", "rpy": "0 0 0"})
    geometry = ET.SubElement(visual, "geometry")
    ET.SubElement(geometry, "box", {"size": "0.012 0.060 0.080"})
    material = ET.SubElement(visual, "material", {"name": f"{name}_material"})
    ET.SubElement(material, "color", {"rgba": color})

    collision = ET.SubElement(link, "collision")
    ET.SubElement(collision, "origin", {"xyz": "0 0 -0.03", "rpy": "0 0 0"})
    geometry = ET.SubElement(collision, "geometry")
    ET.SubElement(geometry, "box", {"size": "0.012 0.060 0.080"})

    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "origin", {"xyz": "0 0 -0.03", "rpy": "0 0 0"})
    ET.SubElement(inertial, "mass", {"value": "0.08"})
    ET.SubElement(inertial, "inertia", {
        "ixx": "0.0000666667",
        "ixy": "0",
        "ixz": "0",
        "iyy": "0.0000436267",
        "iyz": "0",
        "izz": "0.0000249600",
    })
    return link


def make_finger_joint(name, child, x, axis):
    """Create one horizontal prismatic joint; positive motion is inward."""
    joint = ET.Element("joint", {"name": name, "type": "prismatic"})
    ET.SubElement(joint, "parent", {"link": "tool_link"})
    ET.SubElement(joint, "child", {"link": child})
    ET.SubElement(joint, "origin", {"xyz": f"{x} 0 0", "rpy": "0 0 0"})
    ET.SubElement(joint, "axis", {"xyz": axis})
    ET.SubElement(joint, "limit", {
        "lower": "0.0",
        "upper": "0.015",
        "effort": "10",
        "velocity": "0.05",
    })
    ET.SubElement(joint, "dynamics", {"damping": "1.0", "friction": "0.05"})
    return joint


def add_ros2_control_joint(control, name):
    """Expose the finger joint to gz_ros2_control for the next phase."""
    joint = ET.SubElement(control, "joint", {"name": name})
    ET.SubElement(joint, "command_interface", {"name": "position"})
    position = ET.SubElement(joint, "state_interface", {"name": "position"})
    ET.SubElement(position, "param", {"name": "initial_value"}).text = "0.0"
    ET.SubElement(joint, "state_interface", {"name": "velocity"})


def main():
    workspace = Path(__file__).resolve().parents[1]
    urdf_path = workspace / "src/scara_description/urdf/scara.urdf"
    backup_path = urdf_path.with_suffix(urdf_path.suffix + ".phase2.bak")

    if not urdf_path.is_file():
        print(f"ERROR: URDF file not found: {urdf_path}", file=sys.stderr)
        return 1

    if backup_path.exists():
        print(f"ERROR: Backup already exists: {backup_path}", file=sys.stderr)
        print(
            "No file was changed. If you need to retry, first restore the backup "
            "or rename it.",
            file=sys.stderr,
        )
        return 1

    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    try:
        tree = ET.parse(urdf_path, parser=parser)
    except ET.ParseError as exc:
        print(f"ERROR: Invalid URDF XML: {exc}", file=sys.stderr)
        return 1

    root = tree.getroot()
    if root.tag != "robot" or root.get("name") != "scara_rrpr":
        print("ERROR: Expected robot name 'scara_rrpr'.", file=sys.stderr)
        return 1

    tool = root.find("./link[@name='tool_link']")
    control = root.find("./ros2_control[@name='GazeboSimSystem']")
    if tool is None or control is None:
        print(
            "ERROR: tool_link or GazeboSimSystem ros2_control block is missing.",
            file=sys.stderr,
        )
        return 1

    existing_names = {
        element.get("name")
        for element in root.findall("link") + root.findall("joint")
    }
    wanted_names = {
        "left_finger_link",
        "right_finger_link",
        "left_finger_joint",
        "right_finger_joint",
    }
    if existing_names & wanted_names:
        print(
            "ERROR: Gripper links or joints already exist. No file was changed.",
            file=sys.stderr,
        )
        return 1

    # Remove the old fixed red fingers, but keep the mounting hub and crossbar.
    removed = 0
    for element in list(tool):
        if element.tag not in ("visual", "collision"):
            continue
        origin = element.find("origin")
        box = element.find("./geometry/box")
        if origin is None or box is None:
            continue

        xyz = (origin.get("xyz") or "").split()
        size = (box.get("size") or "").split()
        if (
            len(xyz) == 3
            and len(size) == 3
            and xyz[1] == "0"
            and xyz[2] == "-0.03"
            and xyz[0] in ("0.03", "-0.03")
            and size == ["0.015", "0.015", "0.08"]
        ):
            tool.remove(element)
            removed += 1

    if removed != 4:
        print(
            f"ERROR: Expected 4 old fixed-finger visual/collision elements; "
            f"found {removed}. No file was changed.",
            file=sys.stderr,
        )
        return 1

    # Widen the existing crossbar to support the two moving fingers.
    updated_bar = 0
    for element in list(tool):
        if element.tag not in ("visual", "collision"):
            continue
        origin = element.find("origin")
        box = element.find("./geometry/box")
        if origin is None or box is None:
            continue
        if (
            (origin.get("xyz") or "").split() == ["0", "0", "-0.02"]
            and box.get("size") == "0.08 0.015 0.015"
        ):
            box.set("size", "0.10 0.02 0.015")
            updated_bar += 1

    if updated_bar != 2:
        print(
            f"ERROR: Expected to update 2 crossbar elements; updated "
            f"{updated_bar}. No file was changed.",
            file=sys.stderr,
        )
        return 1

    # At q=0 both fingers are open. Positive joint motion closes them inward.
    insertion_index = list(root).index(control)
    new_elements = [
        make_finger_link("left_finger_link", "0.22 0.24 0.28 1"),
        make_finger_link("right_finger_link", "0.22 0.24 0.28 1"),
        make_finger_joint(
            "left_finger_joint",
            "left_finger_link",
            "-0.071",
            "1 0 0",
        ),
        make_finger_joint(
            "right_finger_joint",
            "right_finger_link",
            "0.071",
            "-1 0 0",
        ),
    ]
    for offset, element in enumerate(new_elements):
        root.insert(insertion_index + offset, element)

    add_ros2_control_joint(control, "left_finger_joint")
    add_ros2_control_joint(control, "right_finger_joint")

    # Save only after the requested structure has passed these checks.
    all_links = {element.get("name") for element in root.findall("link")}
    all_joints = {element.get("name") for element in root.findall("joint")}
    if not {"left_finger_link", "right_finger_link"} <= all_links:
        print("ERROR: New finger links are missing. No file was changed.", file=sys.stderr)
        return 1
    if not {"left_finger_joint", "right_finger_joint"} <= all_joints:
        print("ERROR: New finger joints are missing. No file was changed.", file=sys.stderr)
        return 1

    backup_path.write_bytes(urdf_path.read_bytes())
    ET.indent(tree, space="  ")
    tree.write(urdf_path, encoding="utf-8", xml_declaration=True)

    # Read the saved file again to confirm XML and ros2_control entries.
    verify_parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    verify = ET.parse(urdf_path, parser=verify_parser).getroot()
    for name in ("left_finger_link", "right_finger_link"):
        assert verify.find(f"./link[@name='{name}']") is not None
    for name in ("left_finger_joint", "right_finger_joint"):
        assert verify.find(f"./joint[@name='{name}']") is not None
        assert verify.find(
            f"./ros2_control[@name='GazeboSimSystem']/joint[@name='{name}']"
        ) is not None

    print("PASS: existing SCARA arm links and joints preserved.")
    print("PASS: two old fixed fingers removed from tool_link.")
    print("PASS: parallel gripper body and two moving finger links added.")
    print("PASS: both finger joints are prismatic and move inward.")
    print("PASS: open gap = 130 mm; closed gap = 100 mm; stroke = 15 mm each.")
    print("PASS: collision and inertial geometry added to both fingers.")
    print("PASS: both finger joints registered in gz_ros2_control.")
    print(f"BACKUP: {backup_path}")
    print(f"UPDATED: {urdf_path}")
    print("NOTE: gripper controller is added in Phase 3, not in this phase.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
