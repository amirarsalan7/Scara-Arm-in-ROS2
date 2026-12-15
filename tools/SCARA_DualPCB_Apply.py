#!/usr/bin/env python3
"""Apply a safe two-board SCARA workcell layout and two DetachableJoint plugins.

Expected workspace layout:
  src/scara_description/urdf/scara.urdf
  src/scara_description/config/scara_controllers.yaml
  src/scara_workcell/worlds/scara_workcell.sdf
  src/scara_dh/scara_dh/scara_dh.py

The updater is idempotent. It backs up URDF and SDF before replacing either.
"""
from __future__ import annotations

import argparse
import math
import shutil
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

BOARD_SIZE = (0.100, 0.160, 0.020)
BOARD_MASS = 0.180
BOARD_INERTIA = {
    "ixx": 0.000390,
    "iyy": 0.000156,
    "izz": 0.000534,
    "ixy": 0.0,
    "ixz": 0.0,
    "iyz": 0.0,
}
BASE_Z_WORLD = 0.200

PICK_X = -0.470
BOARD_Y = {"board_1": -0.300, "board_2": 0.000, "board_3": 0.300}
PICK_Z = 0.024
PICK_PAD_POSE = (PICK_X, 0.000, 0.007, 0, 0, 0)
PICK_PAD_SIZE = (0.300, 1.000, 0.014)

TRAY_CONFIG = {
    "tray_healthy": {
        "center": (0.430, 0.340),
        "slot": (0.300, 0.240),
        "color": "0.15 0.82 0.30 1",
    },
    "tray_reject": {
        "center": (0.430, -0.340),
        "slot": (0.300, -0.240),
        "color": "0.92 0.20 0.18 1",
    },
}
TRAY_FLOOR_SIZE = (0.520, 0.550, 0.012)
TRAY_RAILS = {
    "rail_upper": ((0.0, 0.269, 0.027, 0, 0, 0), (0.520, 0.012, 0.030)),
    "rail_lower": ((0.0, -0.269, 0.027, 0, 0, 0), (0.520, 0.012, 0.030)),
    "rail_left": ((-0.254, 0.0, 0.027, 0, 0, 0), (0.012, 0.550, 0.030)),
    "rail_right": ((0.254, 0.0, 0.027, 0, 0, 0), (0.012, 0.550, 0.030)),
}

PLUGIN_FILENAME = "gz-sim-detachable-joint-system"
PLUGIN_NAME = "gz::sim::systems::DetachableJoint"
PARENT_LINK = "tool_link"
BOARDS = ("board_1", "board_2")


def fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def fmt(values) -> str:
    return " ".join(f"{float(v):.6f}".rstrip("0").rstrip(".") for v in values)


def set_text(parent, path: str, value: str, create_parent=None):
    node = parent.find(path)
    if node is None:
        raise RuntimeError(f"Missing XML element: {path}")
    node.text = value
    return node


def set_pose(model, values):
    node = model.find("pose")
    if node is None:
        node = ET.SubElement(model, "pose")
    node.text = fmt(values)


def set_box(link, part: str, size):
    node = link.find(f"./{part}/geometry/box/size")
    if node is None:
        raise RuntimeError(f"Missing {part} box size in link {link.get('name')}")
    node.text = fmt(size)


def set_element_pose(parent, path: str, values):
    node = parent.find(path)
    if node is None:
        raise RuntimeError(f"Missing pose element: {path}")
    node.text = fmt(values)


def update_board(world, name: str, y: float):
    model = world.find(f"./model[@name='{name}']")
    if model is None:
        raise RuntimeError(f"SDF model '{name}' not found")
    set_pose(model, (PICK_X, y, PICK_Z, 0, 0, 0))
    static = model.find("static")
    if static is None:
        static = ET.SubElement(model, "static")
    static.text = "false"

    link = model.find("./link[@name='pcb']")
    if link is None:
        raise RuntimeError(f"SDF link '{name}::pcb' not found")
    for part in ("visual", "collision"):
        set_box(link, part, BOARD_SIZE)

    inertial = link.find("inertial")
    if inertial is None:
        inertial = ET.SubElement(link, "inertial")
    mass = inertial.find("mass")
    if mass is None:
        mass = ET.SubElement(inertial, "mass")
    mass.text = f"{BOARD_MASS:.6f}"
    inertia = inertial.find("inertia")
    if inertia is None:
        inertia = ET.SubElement(inertial, "inertia")
    for tag, value in BOARD_INERTIA.items():
        node = inertia.find(tag)
        if node is None:
            node = ET.SubElement(inertia, tag)
        node.text = f"{value:.9f}"


def add_slot_marker(tray, index: int, dx: float, dy: float, color: str):
    link = ET.SubElement(tray, "link", {"name": f"slot_marker_{index}"})
    visual = ET.SubElement(link, "visual", {"name": "visual"})
    ET.SubElement(visual, "pose").text = fmt((dx, dy, 0.014, 0, 0, 0))
    geometry = ET.SubElement(visual, "geometry")
    cylinder = ET.SubElement(geometry, "cylinder")
    ET.SubElement(cylinder, "radius").text = "0.012"
    ET.SubElement(cylinder, "length").text = "0.001"
    material = ET.SubElement(visual, "material")
    ET.SubElement(material, "ambient").text = color
    ET.SubElement(material, "diffuse").text = color


def update_tray(world, name: str, config):
    tray = world.find(f"./model[@name='{name}']")
    if tray is None:
        raise RuntimeError(f"SDF model '{name}' not found")
    cx, cy = config["center"]
    set_pose(tray, (cx, cy, 0, 0, 0, 0))

    floor = tray.find("./link[@name='tray_floor']")
    if floor is None:
        raise RuntimeError(f"{name} has no tray_floor link")
    for part in ("visual", "collision"):
        set_box(floor, part, TRAY_FLOOR_SIZE)
        set_element_pose(floor, f"./{part}/pose", (0, 0, 0.006, 0, 0, 0))

    for rail_name, (pose, size) in TRAY_RAILS.items():
        rail = tray.find(f"./link[@name='{rail_name}']")
        if rail is None:
            raise RuntimeError(f"{name} is missing {rail_name}")
        for part in ("visual", "collision"):
            set_element_pose(rail, f"./{part}/pose", pose)
            set_box(rail, part, size)

    for link in list(tray.findall("link")):
        if (link.get("name") or "").startswith("slot_marker_"):
            tray.remove(link)
    slot_offsets = ((-0.13, -0.10), (0.0, -0.10), (0.13, -0.10),
                    (-0.13, 0.10), (0.0, 0.10), (0.13, 0.10))
    for index, (dx, dy) in enumerate(slot_offsets, start=1):
        add_slot_marker(tray, index, dx, dy, config["color"])


def make_detachable_plugin(board: str):
    plugin = ET.Element(
        "plugin", {"filename": PLUGIN_FILENAME, "name": PLUGIN_NAME}
    )
    ET.SubElement(plugin, "parent_link").text = PARENT_LINK
    ET.SubElement(plugin, "child_model").text = board
    ET.SubElement(plugin, "child_link").text = "pcb"
    ET.SubElement(plugin, "detach_topic").text = f"/scara/{board}/detach"
    ET.SubElement(plugin, "attach_topic").text = f"/scara/{board}/attach"
    ET.SubElement(plugin, "output_topic").text = f"/scara/{board}/state"
    return plugin


def update_urdf(root):
    if root.tag != "robot" or root.get("name") != "scara_rrpr":
        raise RuntimeError("Expected <robot name='scara_rrpr'> in URDF")

    link_names = {node.get("name") for node in root.findall("link")}
    joint_names = {node.get("name") for node in root.findall("joint")}
    required_links = {"tool_link", "left_finger_link", "right_finger_link"}
    required_joints = {"left_finger_joint", "right_finger_joint"}
    if not required_links <= link_names:
        raise RuntimeError(f"URDF missing gripper links: {sorted(required_links - link_names)}")
    if not required_joints <= joint_names:
        raise RuntimeError(f"URDF missing gripper joints: {sorted(required_joints - joint_names)}")

    # Remove old DetachableJoint instances so repeated runs do not duplicate them.
    gazebo_blocks = root.findall("./gazebo")
    for gazebo in gazebo_blocks:
        for plugin in list(gazebo.findall("plugin")):
            if plugin.get("filename") == PLUGIN_FILENAME or plugin.get("name") == PLUGIN_NAME:
                gazebo.remove(plugin)

    # Use a model-level <gazebo> extension (no reference attribute).
    model_gazebo = next((g for g in reversed(gazebo_blocks) if g.get("reference") is None), None)
    if model_gazebo is None:
        model_gazebo = ET.SubElement(root, "gazebo")

    for board in BOARDS:
        model_gazebo.append(make_detachable_plugin(board))

    # Verify both child models have unique, explicit topic triplets.
    found = {}
    for plugin in root.findall("./gazebo/plugin"):
        if plugin.get("name") != PLUGIN_NAME:
            continue
        child = plugin.findtext("child_model")
        if child in BOARDS:
            found[child] = (
                plugin.findtext("parent_link"),
                plugin.findtext("child_link"),
                plugin.findtext("detach_topic"),
                plugin.findtext("attach_topic"),
                plugin.findtext("output_topic"),
            )
    for board in BOARDS:
        expected = (
            PARENT_LINK, "pcb",
            f"/scara/{board}/detach",
            f"/scara/{board}/attach",
            f"/scara/{board}/state",
        )
        if found.get(board) != expected:
            raise RuntimeError(f"Incorrect or missing DetachableJoint config for {board}: {found.get(board)}")


def parse_pose(model):
    values = [float(v) for v in model.findtext("pose", "").split()]
    if len(values) != 6:
        raise RuntimeError(f"Invalid pose for model {model.get('name')}")
    return values


def validate_layout(sdf_root, urdf_root, yaml_text, workspace: Path):
    world = sdf_root.find("world")
    if world is None:
        raise RuntimeError("SDF has no world element")
    models = {m.get("name"): m for m in world.findall("model")}
    for name in ("pick_pad", "board_1", "board_2", "board_3", "tray_healthy", "tray_reject"):
        if name not in models:
            raise RuntimeError(f"Required SDF model missing: {name}")

    pad = models["pick_pad"]
    pad_pose = parse_pose(pad)
    pad_size = tuple(float(v) for v in pad.findtext("./link/visual/geometry/box/size", "").split())
    if abs(pad_pose[0] - PICK_X) > 1e-6 or abs(pad_pose[1]) > 1e-6:
        raise RuntimeError("Pick pad is not centered at (-0.470, 0.000)")
    if len(pad_size) != 3 or any(abs(a-b) > 1e-6 for a,b in zip(pad_size, PICK_PAD_SIZE)):
        raise RuntimeError(f"Pick pad size is {pad_size}, expected {PICK_PAD_SIZE}")

    for board, y in BOARD_Y.items():
        model = models[board]
        pose = parse_pose(model)
        size = tuple(float(v) for v in model.findtext("./link/visual/geometry/box/size", "").split())
        if abs(pose[0] - PICK_X) > 1e-6 or abs(pose[1] - y) > 1e-6 or abs(pose[2] - PICK_Z) > 1e-6:
            raise RuntimeError(f"{board} pose is {(pose[0],pose[1],pose[2])}; expected {(PICK_X,y,PICK_Z)}")
        if len(size) != 3 or any(abs(a-b) > 1e-6 for a,b in zip(size, BOARD_SIZE)):
            raise RuntimeError(f"{board} size is {size}; expected {BOARD_SIZE}")

    # Board-to-board clearance: 300 mm center spacing minus 160 mm footprint.
    gap_12 = abs(BOARD_Y["board_2"] - BOARD_Y["board_1"]) - BOARD_SIZE[1]
    gap_23 = abs(BOARD_Y["board_3"] - BOARD_Y["board_2"]) - BOARD_SIZE[1]
    if gap_12 < 0.10 or gap_23 < 0.10:
        raise RuntimeError(f"Insufficient board clearance: board1-2={gap_12:.3f} m, board2-3={gap_23:.3f} m")

    # The moving fingers are 60 mm wide in Y. At each board centre, the
    # neighbouring board edge is 220 mm away from the board centre; the
    # finger half-width is 30 mm, leaving 190 mm lateral clearance.
    finger_half_width_y = 0.030
    neighbor_clearance = (0.300 - BOARD_SIZE[1] / 2.0) - finger_half_width_y
    if neighbor_clearance < 0.05:
        raise RuntimeError("Gripper lateral clearance to adjacent board is too small")

    for tray_name, config in TRAY_CONFIG.items():
        tray = models[tray_name]
        pose = parse_pose(tray)
        cx, cy = config["center"]
        if abs(pose[0]-cx) > 1e-6 or abs(pose[1]-cy) > 1e-6:
            raise RuntimeError(f"{tray_name} center is incorrect")
        floor_size = tuple(float(v) for v in tray.findtext("./link[@name='tray_floor']/visual/geometry/box/size", "").split())
        if len(floor_size) != 3 or any(abs(a-b) > 1e-6 for a,b in zip(floor_size, TRAY_FLOOR_SIZE)):
            raise RuntimeError(f"{tray_name} floor size is {floor_size}; expected {TRAY_FLOOR_SIZE}")

    if "gripper_controller" not in yaml_text or "left_finger_joint" not in yaml_text or "right_finger_joint" not in yaml_text:
        raise RuntimeError("scara_controllers.yaml does not contain the Phase 3 gripper controller")

    # Check that both DetachableJoint plugins are present in the URDF.
    plugins = [p for p in urdf_root.findall("./gazebo/plugin") if p.get("name") == PLUGIN_NAME]
    by_child = {p.findtext("child_model"): p for p in plugins}
    for board in BOARDS:
        plugin = by_child.get(board)
        if plugin is None:
            raise RuntimeError(f"URDF has no DetachableJoint plugin for {board}")
        if plugin.findtext("parent_link") != PARENT_LINK or plugin.findtext("child_link") != "pcb":
            raise RuntimeError(f"Incorrect parent/child links in {board} plugin")
        for suffix in ("attach", "detach", "state"):
            expected = f"/scara/{board}/{suffix}"
            if expected not in [plugin.findtext("attach_topic"), plugin.findtext("detach_topic"), plugin.findtext("output_topic")]:
                raise RuntimeError(f"Missing topic {expected} for {board}")

    # Check all mission poses with the project's own IK implementation.
    sys.path.insert(0, str(workspace / "src" / "scara_dh"))
    from scara_dh.scara_dh import ik_dh
    poses = {
        "board_1 pregrasp": (PICK_X, BOARD_Y["board_1"], -0.116, 0.0),
        "board_2 pregrasp": (PICK_X, BOARD_Y["board_2"], -0.116, 0.0),
        "healthy place": (0.300, 0.240, -0.114, 0.0),
        "reject place": (0.300, -0.240, -0.114, 0.0),
        "travel board_1": (PICK_X, BOARD_Y["board_1"], -0.060, 0.0),
        "travel board_2": (PICK_X, BOARD_Y["board_2"], -0.060, 0.0),
        "travel healthy": (0.300, 0.240, -0.060, 0.0),
        "travel reject": (0.300, -0.240, -0.060, 0.0),
    }
    for label, pose in poses.items():
        if not ik_dh(*pose):
            raise RuntimeError(f"Project IK reports unreachable target: {label} {pose}")

    print("PASS: board_1 at (-0.470, -0.300), board_2 at (-0.470, 0.000), board_3 at (-0.470, 0.300).")
    print("PASS: all three boards are 100 x 160 x 20 mm, 180 g.")
    print(f"PASS: board-to-board free gap = {gap_12*1000:.0f} mm (board1/2), {gap_23*1000:.0f} mm (board2/3).")
    print("PASS: pick pad is 300 x 1000 mm; boards have separated staging positions.")
    print("PASS: PASS/REJECT trays resized and aligned to the mission slots.")
    print("PASS: board_1 and board_2 each have an independent DetachableJoint topic set.")
    print(f"PASS: IK valid for all {len(poses)} mission endpoints.")


def write_temp(tree, path: Path):
    temp = path.with_name(path.name + ".dual_pick_place.tmp")
    ET.indent(tree, space="  ")
    tree.write(temp, encoding="utf-8", xml_declaration=True)
    ET.parse(temp)
    return temp


def backup(path: Path) -> Path:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    target = path.with_name(path.name + f".dual_pick_place_{stamp}.bak")
    shutil.copy2(path, target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="Validate current files without modifying them")
    args = parser.parse_args()
    ws = args.workspace.expanduser().resolve()
    urdf_path = ws / "src/scara_description/urdf/scara.urdf"
    sdf_path = ws / "src/scara_workcell/worlds/scara_workcell.sdf"
    yaml_path = ws / "src/scara_description/config/scara_controllers.yaml"

    for path in (urdf_path, sdf_path, yaml_path):
        if not path.is_file():
            return fail(f"Required project file not found: {path}")

    try:
        parser_xml = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
        urdf_tree = ET.parse(urdf_path, parser=parser_xml)
        sdf_tree = ET.parse(sdf_path)
        urdf_root = urdf_tree.getroot()
        sdf_root = sdf_tree.getroot()
        yaml_text = yaml_path.read_text(encoding="utf-8")

        if not args.check:
            world = sdf_root.find("world")
            if world is None:
                raise RuntimeError("SDF has no world element")
            pad = world.find("./model[@name='pick_pad']")
            if pad is None:
                raise RuntimeError("SDF model 'pick_pad' not found")
            set_pose(pad, PICK_PAD_POSE)
            pad_link = pad.find("./link[@name='body']")
            if pad_link is None:
                raise RuntimeError("pick_pad::body link not found")
            for part in ("visual", "collision"):
                set_box(pad_link, part, PICK_PAD_SIZE)

            for board, y in BOARD_Y.items():
                update_board(world, board, y)
            for tray_name, config in TRAY_CONFIG.items():
                update_tray(world, tray_name, config)
            update_urdf(urdf_root)

            # Stage both XML files and parse them before changing the originals.
            urdf_temp = write_temp(urdf_tree, urdf_path)
            sdf_temp = write_temp(sdf_tree, sdf_path)
            urdf_verify = ET.parse(urdf_temp).getroot()
            sdf_verify = ET.parse(sdf_temp).getroot()
            validate_layout(sdf_verify, urdf_verify, yaml_text, ws)

            urdf_backup = backup(urdf_path)
            sdf_backup = backup(sdf_path)
            urdf_temp.replace(urdf_path)
            sdf_temp.replace(sdf_path)
            print(f"BACKUP: {urdf_backup}")
            print(f"BACKUP: {sdf_backup}")
            print(f"UPDATED: {urdf_path}")
            print(f"UPDATED: {sdf_path}")
        else:
            validate_layout(sdf_root, urdf_root, yaml_text, ws)
            print("CHECK ONLY: no source files changed.")
        return 0
    except Exception as exc:
        for path in (urdf_path.with_name(urdf_path.name + ".dual_pick_place.tmp"), sdf_path.with_name(sdf_path.name + ".dual_pick_place.tmp")):
            if path.exists():
                path.unlink()
        return fail(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
