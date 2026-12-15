#!/usr/bin/env python3
"""Safely add the Gazebo Sim 8 DetachableJoint plugin for orange board_2.

Run from anywhere after placing this file in ~/scara_ws/tools:
    python3 ~/scara_ws/tools/SCARA_Phase4_Apply.py

Only scara_description/urdf/scara.urdf is modified.
A .phase4.bak backup is created before writing.
"""
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

WORKSPACE = Path(__file__).resolve().parents[1]
URDF = WORKSPACE / "src/scara_description/urdf/scara.urdf"
SDF = WORKSPACE / "src/scara_workcell/worlds/scara_workcell.sdf"
YAML = WORKSPACE / "src/scara_description/config/scara_controllers.yaml"
BACKUP = URDF.with_name(URDF.name + ".phase4.bak")
TEMP = URDF.with_name(URDF.name + ".phase4.tmp")

PLUGIN_FILENAME = "gz-sim-detachable-joint-system"
PLUGIN_NAME = "gz::sim::systems::DetachableJoint"
PARENT_LINK = "tool_link"
CHILD_MODEL = "board_2"
CHILD_LINK = "pcb"
DETACH_TOPIC = "/scara/board_2/detach"
ATTACH_TOPIC = "/scara/board_2/attach"
OUTPUT_TOPIC = "/scara/board_2/state"


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def parse_pose(model):
    pose = model.find("pose")
    if pose is None or not pose.text:
        raise RuntimeError(f"{model.get('name')} has no model pose")
    values = [float(v) for v in pose.text.split()]
    if len(values) != 6:
        raise RuntimeError(f"{model.get('name')} pose must have 6 values")
    return values


def validate_workcell():
    if not SDF.is_file():
        raise RuntimeError(f"Workcell SDF not found: {SDF}")
    root = ET.parse(SDF).getroot()
    board = root.find(".//model[@name='board_2']")
    if board is None:
        raise RuntimeError("SDF model 'board_2' was not found")
    pcb = board.find("./link[@name='pcb']")
    if pcb is None:
        raise RuntimeError("board_2::pcb link was not found")

    x, y, z, *_ = parse_pose(board)
    if abs(x + 0.470) > 1e-6 or abs(y - 0.0) > 1e-6:
        raise RuntimeError(
            f"board_2 is at ({x:.3f}, {y:.3f}); expected (-0.470, 0.000). "
            "Do not attach this plugin until the target model is confirmed."
        )
    size_node = pcb.find("./visual/geometry/box/size")
    mass_node = pcb.find("./inertial/mass")
    if size_node is None or mass_node is None:
        raise RuntimeError("board_2 needs visual box geometry and inertial mass")
    size = tuple(float(v) for v in size_node.text.split())
    mass = float(mass_node.text)
    expected = (0.100, 0.160, 0.020)
    if len(size) != 3 or any(abs(a-b) > 1e-6 for a, b in zip(size, expected)):
        raise RuntimeError(f"board_2 dimensions {size} differ from {expected}")
    if abs(mass - 0.180) > 1e-6:
        raise RuntimeError(f"board_2 mass is {mass}; expected 0.180 kg")
    print("PASS: target is orange board_2 at (-0.470, 0.000), size 100x160x20 mm.")


def make_plugin_block():
    gazebo = ET.Element("gazebo")
    plugin = ET.SubElement(
        gazebo, "plugin",
        {"filename": PLUGIN_FILENAME, "name": PLUGIN_NAME}
    )
    ET.SubElement(plugin, "parent_link").text = PARENT_LINK
    ET.SubElement(plugin, "child_model").text = CHILD_MODEL
    ET.SubElement(plugin, "child_link").text = CHILD_LINK
    ET.SubElement(plugin, "detach_topic").text = DETACH_TOPIC
    ET.SubElement(plugin, "attach_topic").text = ATTACH_TOPIC
    ET.SubElement(plugin, "output_topic").text = OUTPUT_TOPIC
    return gazebo


def main():
    for path in (URDF, YAML):
        if not path.is_file():
            return fail(f"Required file not found: {path}")

    try:
        validate_workcell()
    except Exception as exc:
        return fail(str(exc))

    yaml_text = YAML.read_text(encoding="utf-8")
    required_yaml = (
        "gripper_controller",
        "left_finger_joint",
        "right_finger_joint",
    )
    missing_yaml = [item for item in required_yaml if item not in yaml_text]
    if missing_yaml:
        return fail(
            "Phase 3 gripper controller configuration is incomplete: "
            + ", ".join(missing_yaml)
        )
    print("PASS: Phase 3 gripper controller names found in YAML.")

    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    try:
        tree = ET.parse(URDF, parser=parser)
    except ET.ParseError as exc:
        return fail(f"URDF XML is invalid: {exc}")

    root = tree.getroot()
    if root.tag != "robot" or root.get("name") != "scara_rrpr":
        return fail("Expected <robot name='scara_rrpr'>.")

    required_links = (PARENT_LINK, "left_finger_link", "right_finger_link")
    required_joints = ("left_finger_joint", "right_finger_joint")
    link_names = {e.get("name") for e in root.findall("link")}
    joint_names = {e.get("name") for e in root.findall("joint")}

    missing_links = [n for n in required_links if n not in link_names]
    missing_joints = [n for n in required_joints if n not in joint_names]
    if missing_links or missing_joints:
        return fail(
            f"URDF is missing links {missing_links} or joints {missing_joints}"
        )

    existing = [
        p for p in root.findall(".//plugin")
        if p.get("name") == PLUGIN_NAME
        or p.get("filename") == PLUGIN_FILENAME
    ]
    if existing:
        plugin = existing[0]
        values = {
            "parent_link": plugin.findtext("parent_link"),
            "child_model": plugin.findtext("child_model"),
            "child_link": plugin.findtext("child_link"),
            "detach_topic": plugin.findtext("detach_topic"),
            "attach_topic": plugin.findtext("attach_topic"),
            "output_topic": plugin.findtext("output_topic"),
        }
        expected = {
            "parent_link": PARENT_LINK,
            "child_model": CHILD_MODEL,
            "child_link": CHILD_LINK,
            "detach_topic": DETACH_TOPIC,
            "attach_topic": ATTACH_TOPIC,
            "output_topic": OUTPUT_TOPIC,
        }
        if values != expected:
            return fail(
                "A DetachableJoint plugin already exists but its settings differ. "
                f"Found: {values}"
            )
        print("PASS: matching DetachableJoint plugin is already present; no edit needed.")
        return 0

    if BACKUP.exists():
        return fail(
            f"Backup already exists: {BACKUP}. No file changed. "
            "Inspect it before renaming or restoring it."
        )

    root.append(make_plugin_block())

    try:
        ET.indent(tree, space="  ")
        tree.write(TEMP, encoding="utf-8", xml_declaration=True)
        ET.parse(TEMP)  # Verify the generated XML before replacing the original.
        shutil.copy2(URDF, BACKUP)
        TEMP.replace(URDF)
    except Exception as exc:
        if TEMP.exists():
            TEMP.unlink()
        return fail(f"Could not safely write URDF: {exc}")

    # Re-open and verify the saved plugin.
    verify = ET.parse(URDF).getroot()
    plugin = next(
        p for p in verify.findall(".//plugin")
        if p.get("name") == PLUGIN_NAME
    )
    assert plugin.findtext("parent_link") == PARENT_LINK
    assert plugin.findtext("child_model") == CHILD_MODEL
    assert plugin.findtext("child_link") == CHILD_LINK
    assert plugin.findtext("detach_topic") == DETACH_TOPIC
    assert plugin.findtext("attach_topic") == ATTACH_TOPIC
    assert plugin.findtext("output_topic") == OUTPUT_TOPIC

    print("PASS: DetachableJoint plugin added to the SCARA model.")
    print(f"  Parent: {PARENT_LINK}")
    print(f"  Child:  {CHILD_MODEL}::{CHILD_LINK}")
    print(f"  Detach: {DETACH_TOPIC}")
    print(f"  Attach: {ATTACH_TOPIC}")
    print(f"  State:  {OUTPUT_TOPIC} (gz.msgs.StringMsg)")
    print(f"BACKUP: {BACKUP}")
    print(f"UPDATED: {URDF}")
    print("NOTE: Gazebo Sim 8 starts this plugin attached; run startup-detach after Spawn.")
    print("NOTE: This phase uses a fixed joint; it does not simulate friction-based grasping.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
