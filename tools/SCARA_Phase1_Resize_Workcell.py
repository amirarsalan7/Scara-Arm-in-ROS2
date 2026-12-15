#!/usr/bin/env python3
"""Apply the simple SCARA Workcell size/layout update to the existing workspace."""
from pathlib import Path
import math
import re
import shutil
import xml.etree.ElementTree as ET

WS = Path(__file__).resolve().parents[1]
SDF = WS / "src/scara_workcell/worlds/scara_workcell.sdf"
WAYPOINTS = WS / "src/scara_workcell/scara_workcell/waypoints.py"


def get_model(root, name):
    node = root.find(f".//model[@name='{name}']")
    if node is None:
        raise RuntimeError(f"Model not found: {name}")
    return node


def set_pose(node, values):
    pose = node.find("pose")
    if pose is None:
        pose = ET.SubElement(node, "pose")
    pose.text = " ".join(f"{v:.6f}" for v in values)


def set_box(link, part, size):
    node = link.find(f"./{part}/geometry/box/size")
    if node is None:
        raise RuntimeError(f"Box geometry not found: {link.get('name')}/{part}")
    node.text = " ".join(f"{v:.6f}" for v in size)


def update_board(root, name, y):
    board = get_model(root, name)
    set_pose(board, (-0.47, y, 0.024, 0, 0, 0))
    link = board.find("./link[@name='pcb']")
    for part in ("visual", "collision"):
        set_box(link, part, (0.10, 0.16, 0.02))
    link.find("./inertial/mass").text = "0.180"
    inertia = link.find("./inertial/inertia")
    inertia.find("ixx").text = "0.000390"
    inertia.find("iyy").text = "0.000156"
    inertia.find("izz").text = "0.000534"


def add_slot(tray, index, x, y, color):
    link = ET.SubElement(tray, "link", {"name": f"slot_marker_{index}"})
    visual = ET.SubElement(link, "visual", {"name": "visual"})
    ET.SubElement(visual, "pose").text = f"{x} {y} 0.014 0 0 0"
    geometry = ET.SubElement(visual, "geometry")
    cylinder = ET.SubElement(geometry, "cylinder")
    ET.SubElement(cylinder, "radius").text = "0.025"
    ET.SubElement(cylinder, "length").text = "0.002"
    material = ET.SubElement(visual, "material")
    ET.SubElement(material, "ambient").text = color
    ET.SubElement(material, "diffuse").text = color


def update_tray(root, name, center_y, color):
    tray = get_model(root, name)
    set_pose(tray, (0.43, center_y, 0, 0, 0, 0))
    floor = tray.find("./link[@name='tray_floor']")
    for part in ("visual", "collision"):
        set_box(floor, part, (0.52, 0.55, 0.012))

    rails = {
        "rail_upper": ((0, 0.269, 0.027, 0, 0, 0), (0.52, 0.012, 0.03)),
        "rail_lower": ((0, -0.269, 0.027, 0, 0, 0), (0.52, 0.012, 0.03)),
        "rail_left": ((-0.254, 0, 0.027, 0, 0, 0), (0.012, 0.55, 0.03)),
        "rail_right": ((0.254, 0, 0.027, 0, 0, 0), (0.012, 0.55, 0.03)),
    }
    for name_, (pose, size) in rails.items():
        link = tray.find(f"./link[@name='{name_}']")
        for part in ("visual", "collision"):
            link.find(f"./{part}/pose").text = " ".join(map(str, pose))
            set_box(link, part, size)

    # Replace the old 3 markers with 6 marker points: 3 columns x 2 rows.
    for link in list(tray.findall("link")):
        if link.get("name", "").startswith("slot_marker_"):
            tray.remove(link)
    for i, (x, y) in enumerate(
        ((-0.13, -0.10), (0.0, -0.10), (0.13, -0.10),
         (-0.13, 0.10), (0.0, 0.10), (0.13, 0.10)), start=1
    ):
        add_slot(tray, i, x, y, color)


def main():
    for path in (SDF, WAYPOINTS):
        if not path.is_file():
            raise FileNotFoundError(path)
        backup = path.with_name(path.name + ".phase1.bak")
        if not backup.exists():
            shutil.copy2(path, backup)
        print("Backup:", backup)

    tree = ET.parse(SDF)
    root = tree.getroot()

    # Make the ground plane meet the bottom of the table.
    ground = get_model(root, "ground_plane")
    set_pose(ground, (0, 0, -0.06, 0, 0, 0))
    for part in ("visual", "collision"):
        set_box(ground.find("./link[@name='body']"), part, (5.0, 5.0, 0.02))

    table = get_model(root, "worktable")
    for part in ("visual", "collision"):
        set_box(table.find("./link[@name='body']"), part, (2.0, 1.8, 0.05))

    # Keep the original model name 'pick_pad' so the World structure stays familiar.
    conveyor = get_model(root, "pick_pad")
    set_pose(conveyor, (-0.47, 0, 0.007, 0, 0, 0))
    for part in ("visual", "collision"):
        set_box(conveyor.find("./link[@name='body']"), part, (0.30, 1.0, 0.014))

    update_board(root, "board_1", -0.30)
    update_board(root, "board_2", 0.00)
    update_board(root, "board_3", 0.30)
    update_tray(root, "tray_healthy", 0.34, "0.72 0.92 0.72 1")
    update_tray(root, "tray_reject", -0.34, "1 0.77 0.77 1")

    ET.indent(tree, space="  ")
    temp = SDF.with_suffix(".sdf.tmp")
    tree.write(temp, encoding="utf-8", xml_declaration=True)
    ET.parse(temp)  # Basic XML check before replacing the original.
    temp.replace(SDF)

    text = WAYPOINTS.read_text(encoding="utf-8")
    text, n1 = re.subn(
        r"^PLACE_XY\s*=.*$",
        "PLACE_XY = (0.300, 0.240)  # first healthy tray slot",
        text, count=1, flags=re.MULTILINE,
    )
    points = '''WORKSPACE_POINTS = {
    "robot_center": (0.000, 0.000),
    "pick_board_1": (-0.470, -0.300),
    "pick_board_2": (-0.470, 0.000),
    "pick_board_3": (-0.470, 0.300),
    "via_upper": (0.000, 0.500),
    "via_right": (0.550, 0.000),
    "healthy_1": (0.300, 0.240),
    "healthy_2": (0.430, 0.240),
    "healthy_3": (0.560, 0.240),
    "healthy_4": (0.300, 0.440),
    "healthy_5": (0.430, 0.440),
    "healthy_6": (0.560, 0.440),
    "reject_1": (0.300, -0.240),
    "reject_2": (0.430, -0.240),
    "reject_3": (0.560, -0.240),
    "reject_4": (0.300, -0.440),
    "reject_5": (0.430, -0.440),
    "reject_6": (0.560, -0.440),
}'''
    text, n2 = re.subn(
        r"^WORKSPACE_POINTS\s*=\s*\{.*?^\}", points, text,
        count=1, flags=re.MULTILINE | re.DOTALL,
    )
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Could not update PLACE_XY / WORKSPACE_POINTS in waypoints.py")
    WAYPOINTS.write_text(text, encoding="utf-8")

    # Check that all 12 slot centers remain within the 750 mm radial reach.
    max_radius = max(math.hypot(0.43 + x, cy + y)
                     for cy in (0.34, -0.34)
                     for y in (-0.10, 0.10)
                     for x in (-0.13, 0.0, 0.13))
    if max_radius >= 0.75:
        raise RuntimeError(f"A tray slot exceeds 750 mm reach: {max_radius:.3f} m")

    print("PASS: table 2.00 x 1.80 m; ground 5.00 x 5.00 m.")
    print("PASS: fixed conveyor 0.30 x 1.00 m.")
    print("PASS: 3 boards 100 x 160 x 20 mm, 180 g each.")
    print("PASS: 2 trays resized; 6 slot markers on each tray.")
    print(f"PASS: maximum slot-center radius = {max_radius:.3f} m (< 0.750 m).")
    print("PASS: SDF XML and waypoints updated.")
    print("NOTE: Gazebo appearance and contact still need local testing.")


if __name__ == "__main__":
    main()
