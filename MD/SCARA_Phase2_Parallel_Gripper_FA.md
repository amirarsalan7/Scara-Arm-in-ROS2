# پروژه SCARA --- فاز ۲: ساخت گریپر دو فک موازی

**ROS 2:** Jazzy\
**Gazebo Sim:** 8.15.0\
**Workspace:** `~/scara_ws`

## هدف فاز ۲

در فاز ۱ محیط Workcell بزرگ شد. حالا می‌خواهیم گریپر موقت و ثابت انتهای
ربات را به یک گریپر دو فک موازی تبدیل کنیم.

در این فاز: - بدنه گریپر حفظ و کمی اصلاح می‌شود. - دو فک متحرک چپ و راست
ساخته می‌شوند. - برای هر فک یک `Prismatic Joint` تعریف می‌شود. - ابعاد،
محدوده حرکت و سرعت فک‌ها مشخص می‌شود. - برای هر فک `visual`، `collision` و
`inertial` تعریف می‌شود. - دو مفصل به بخش `ros2_control` معرفی می‌شوند تا
در فاز کنترل بتوانیم آن‌ها را فرمان بدهیم.

**در این فاز هنوز فرمان باز و بسته شدن نمی‌سازیم.** این کار مربوط به فاز
۳ است. در پایان فاز ۲، گریپر در Gazebo دیده می‌شود و در حالت باز قرار
دارد؛ کنترل حرکتی آن را در فاز بعد اضافه می‌کنیم.

------------------------------------------------------------------------

## ۱. فایل واقعی فعلی چه وضعیتی دارد؟

در فایل فعلی `src/scara_description/urdf/scara.urdf` زنجیره ربات این
است:

``` text
world
 └── base_link
      └── link1
           └── link2
                └── slider_link
                     └── tool_link
```

چهار مفصل اصلی ربات عبارت‌اند از:

-   `joint1`: چرخش بازوی اول
-   `joint2`: چرخش بازوی دوم
-   `joint3`: حرکت خطی محور Z
-   `joint4`: چرخش ابزار

در `tool_link` یک بدنه کوچک و دو قطعه قرمز ثابت وجود دارد. این دو قطعه
ثابت، گریپر واقعی نیستند؛ در این فاز آن‌ها را حذف می‌کنیم و به‌جای آن دو
Link متحرک می‌سازیم.

ساختار جدید:

``` text
tool_link
 ├── left_finger_joint  (Prismatic)
 │    └── left_finger_link
 └── right_finger_joint (Prismatic)
      └── right_finger_link
```

به این ترتیب، زنجیره اصلی بازو تغییر نمی‌کند و فقط دو شاخه جدید به انتهای
ابزار اضافه می‌شوند.

------------------------------------------------------------------------

## ۲. ابعاد و جهت گریپر

برد فعلی در Workcell ابعاد زیر را دارد:

``` text
X = 100 mm
Y = 160 mm
Z = 20 mm
```

برای ساده نگه داشتن طراحی، دو فک را در دو سمت عرض ۱۰۰ میلی‌متری برد قرار
می‌دهیم. بنابراین حرکت فک‌ها در راستای محور X محلی `tool_link` است.

### ابعاد هر فک

  مشخصه               مقدار
  --------------- ---------
  ضخامت در X          12 mm
  عرض تماس در Y       60 mm
  ارتفاع در Z         80 mm
  جرم هر فک         0.08 kg

هر فک یک جعبه ساده است. بعداً در صورت نیاز می‌توانیم روی سطح داخلی آن پد
لاستیکی اضافه کنیم؛ فعلاً برای جلوگیری از پیچیدگی، همان Collision ساده را
نگه می‌داریم.

### فاصله فک‌ها

در حالت باز:

-   مرکز فک چپ: `x = -71 mm`
-   مرکز فک راست: `x = +71 mm`
-   ضخامت هر فک در راستای X: `12 mm`
-   فاصله داخلی دو فک: `130 mm`

در حالت بسته:

-   هر فک ۱۵ میلی‌متر به سمت مرکز حرکت می‌کند.
-   مرکز فک چپ به `-56 mm` می‌رسد.
-   مرکز فک راست به `+56 mm` می‌رسد.
-   فاصله داخلی دو فک: `100 mm`

نمای ساده از بالا:

``` text
حالت باز — فاصله داخلی 130 mm

[ فک چپ ]  <--------- 130 mm --------->  [ فک راست ]
     -71 mm                                  +71 mm


حالت بسته — فاصله داخلی 100 mm

[ فک چپ ]  <---------- 100 mm ----------> [ فک راست ]
     -56 mm                                  +56 mm
```

این فاصله با عرض ۱۰۰ میلی‌متری برد هماهنگ شده است. در فاز کنترل، نقطه
فرمان بسته‌شدن را با توجه به تماس واقعی و رفتار فیزیکی Gazebo تنظیم
می‌کنیم.

### محدوده حرکت مفصل‌ها

``` text
lower = 0.000 m
upper = 0.015 m
velocity = 0.05 m/s
effort = 10 N
```

در این طراحی، مقدار صفر یعنی فک‌ها باز هستند. مقدار مثبت باعث حرکت هر دو
فک به سمت مرکز می‌شود.

-   محور فک چپ: `+X`
-   محور فک راست: `-X`

بنابراین با ارسال مقدار یکسان به دو مفصل، حرکت متقارن ایجاد می‌شود.

------------------------------------------------------------------------

## ۳. چرا در URDF چند بخش برای هر فک می‌نویسیم؟

هر فک سه بخش اصلی دارد:

### الف) Visual

این بخش شکل قابل مشاهده در RViz و Gazebo را تعریف می‌کند.

مثلاً:

``` xml
<visual>
  <origin xyz="0 0 -0.03" rpy="0 0 0"/>
  <geometry>
    <box size="0.012 0.060 0.080"/>
  </geometry>
</visual>
```

`box size` اندازه جعبه را به ترتیب X، Y و Z مشخص می‌کند.

### ب) Collision

این بخش شکل مورد استفاده موتور فیزیک Gazebo برای برخورد را تعریف می‌کند.

``` xml
<collision>
  <origin xyz="0 0 -0.03" rpy="0 0 0"/>
  <geometry>
    <box size="0.012 0.060 0.080"/>
  </geometry>
</collision>
```

اگر فقط Visual بسازیم، فک دیده می‌شود اما شکل برخورد فیزیکی ندارد. برای
شبیه‌سازی گرفتن قطعه، Collision لازم است.

### ج) Inertial

این بخش جرم و ممان اینرسی فک را مشخص می‌کند.

برای یک مکعب مستطیلی با جرم (m) و ابعاد (a,b,c):

\[ I\_{xx}=`\frac{m}{12}`{=tex}(b^2+c^2) \]

\[ I\_{yy}=`\frac{m}{12}`{=tex}(a^2+c^2) \]

\[ I\_{zz}=`\frac{m}{12}`{=tex}(a^2+b^2) \]

برای فک ما:

``` text
m = 0.08 kg
a = 0.012 m
b = 0.060 m
c = 0.080 m
```

مقادیر استفاده‌شده در URDF:

``` text
Ixx = 0.0000666667
Iyy = 0.0000436267
Izz = 0.0000249600
```

این اعداد برای جعبه ساده فک محاسبه شده‌اند.

------------------------------------------------------------------------

## ۴. Prismatic Joint چیست؟

`Prismatic Joint` اجازه حرکت خطی بین دو Link را می‌دهد.

در این پروژه:

-   Parent هر دو مفصل: `tool_link`
-   Child مفصل چپ: `left_finger_link`
-   Child مفصل راست: `right_finger_link`

نمونه مفصل چپ:

``` xml
<joint name="left_finger_joint" type="prismatic">
  <parent link="tool_link"/>
  <child link="left_finger_link"/>
  <origin xyz="-0.071 0 0" rpy="0 0 0"/>
  <axis xyz="1 0 0"/>
  <limit lower="0.0" upper="0.015"
         effort="10" velocity="0.05"/>
</joint>
```

معنی قسمت‌ها:

-   `type="prismatic"`: مفصل خطی است.
-   `parent`: لینک والد.
-   `child`: لینک متحرک.
-   `origin`: محل نصب مفصل نسبت به بدنه گریپر.
-   `axis`: جهت حرکت.
-   `lower` و `upper`: حداقل و حداکثر جابه‌جایی برحسب متر.
-   `effort`: حد نیروی مفصل برحسب نیوتن.
-   `velocity`: حداکثر سرعت خطی برحسب متر بر ثانیه.

مفصل راست همین ساختار را دارد، اما محور آن در جهت منفی X است.

------------------------------------------------------------------------

## ۵. فایل‌هایی که در این فاز تغییر می‌کنند

  -----------------------------------------------------------------------------
  فایل                                      تغییر
  ----------------------------------------- -----------------------------------
  `src/scara_description/urdf/scara.urdf`   جایگزینی فک‌های ثابت با دو فک متحرک
                                            و معرفی مفصل‌ها

  -----------------------------------------------------------------------------

فایل‌های زیر عمداً تغییر نمی‌کنند:

-   `src/scara_description/config/scara_controllers.yaml`
-   `src/scara_description/launch/scara_state.launch.py`
-   `src/scara_workcell/worlds/scara_workcell.sdf`
-   `src/scara_workcell/scara_workcell/waypoints.py`
-   `src/scara_dh/`
-   `src/scara_kinematics/`

در فایل URDF، دو مفصل جدید به بخش موجود `ros2_control` اضافه می‌شوند تا
رابط‌های Position و State آن‌ها در Gazebo در دسترس باشند.

**چرا YAML را تغییر نمی‌دهیم؟** چون هنوز کنترلر گریپر را در این فاز
نمی‌سازیم. در فاز ۳ یک کنترلر جداگانه برای همین دو مفصل اضافه خواهیم کرد.
کنترلر فعلی بازو همچنان فقط `joint1` تا `joint4` را کنترل می‌کند.

------------------------------------------------------------------------

## ۶. اسکریپت اعمال تغییرات

برای جلوگیری از ویرایش دستی XML طولانی، یک اسکریپت Python می‌سازیم. این
اسکریپت:

1.  فایل URDF فعلی را می‌خواند.
2.  از آن نسخه پشتیبان می‌سازد.
3.  دو فک ثابت قدیمی را از `tool_link` حذف می‌کند.
4.  بدنه گریپر را حفظ می‌کند و میله اتصال را کمی بزرگ‌تر می‌کند.
5.  دو Link جدید با Visual، Collision و Inertial می‌سازد.
6.  دو Prismatic Joint را اضافه می‌کند.
7.  رابط‌های دو مفصل را به `ros2_control` اضافه می‌کند.
8.  XML ذخیره‌شده را دوباره می‌خواند و وجود اجزای جدید را بررسی می‌کند.

نام فایل:

``` text
SCARA_Phase2_Parallel_Gripper.py
```

محل ذخیره:

``` text
~/scara_ws/tools/SCARA_Phase2_Parallel_Gripper.py
```

### کد کامل اسکریپت

``` python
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
```

------------------------------------------------------------------------

## ۷. اجرای فاز ۲ روی Workspace

### مرحله ۱ --- بستن برنامه‌های قبلی

اگر Gazebo یا Nodeهای ROS قبلی باز هستند، در ترمینال‌های مربوطه `Ctrl+C`
بزن.

### مرحله ۲ --- رفتن به Workspace

``` bash
cd ~/scara_ws
```

`cd` مسیر ترمینال را به Workspace تغییر می‌دهد.

### مرحله ۳ --- ساخت پوشه tools در صورت نیاز

``` bash
mkdir -p tools
```

`mkdir` پوشه می‌سازد و `-p` باعث می‌شود اگر پوشه از قبل وجود دارد، خطا
ندهد.

### مرحله ۴ --- ساخت فایل Python

``` bash
nano tools/SCARA_Phase2_Parallel_Gripper.py
```

کد کامل بخش قبل را داخل فایل کپی کن.

در nano:

-   `Ctrl+O`: ذخیره
-   `Enter`: تأیید نام فایل
-   `Ctrl+X`: خروج

### مرحله ۵ --- اجرای اسکریپت

``` bash
python3 tools/SCARA_Phase2_Parallel_Gripper.py
```

`python3` مفسر Python نسخه ۳ را اجرا می‌کند و مسیر بعد از آن نام اسکریپت
است.

خروجی موفق باید شبیه این باشد:

``` text
PASS: existing SCARA arm links and joints preserved.
PASS: two old fixed fingers removed from tool_link.
PASS: parallel gripper body and two moving finger links added.
PASS: both finger joints are prismatic and move inward.
PASS: open gap = 130 mm; closed gap = 100 mm; stroke = 15 mm each.
PASS: collision and inertial geometry added to both fingers.
PASS: both finger joints registered in gz_ros2_control.
BACKUP: .../scara.urdf.phase2.bak
UPDATED: .../scara.urdf
NOTE: gripper controller is added in Phase 3, not in this phase.
```

اسکریپت اگر Backup قبلی را پیدا کند، متوقف می‌شود تا فایل اصلی ناخواسته
دوباره تغییر نکند.

### مرحله ۶ --- بررسی URDF

ابتدا محیط ROS را فعال کن:

``` bash
source /opt/ros/jazzy/setup.bash
```

سپس:

``` bash
check_urdf src/scara_description/urdf/scara.urdf
```

این دستور ساختار URDF را بررسی می‌کند.

درخت خروجی باید در انتهای ربات دو شاخه جدید داشته باشد:

``` text
tool_link
 ├── left_finger_link
 └── right_finger_link
```

### مرحله ۷ --- بررسی نام مفصل‌های جدید

``` bash
grep -nE 'left_finger|right_finger' \
  src/scara_description/urdf/scara.urdf
```

`grep` خطوطی را که نام مفصل‌ها یا Linkهای جدید را دارند نمایش می‌دهد.

### مرحله ۸ --- بررسی Syntax اسکریپت

``` bash
python3 -m py_compile \
  tools/SCARA_Phase2_Parallel_Gripper.py
```

این دستور Syntax فایل Python را بررسی می‌کند. اگر خروجی نداشت، یعنی خطای
Syntax پیدا نشده است.

### مرحله ۹ --- Build پکیج Description

``` bash
colcon build --symlink-install \
  --packages-select scara_description
```

این دستور فقط پکیجی را که فایل URDF در آن قرار دارد Build می‌کند.

بعد از Build موفق:

``` bash
source ~/scara_ws/install/setup.bash
```

------------------------------------------------------------------------

## ۸. اجرای کل سیستم در Gazebo

در این مرحله باید محیط فاز ۱ و ربات دارای گریپر جدید را ببینی.

### ترمینال ۱ --- اجرای Robot State Publisher

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

این Node فایل URDF را می‌خواند و وضعیت Linkها را در ROS منتشر می‌کند.
ترمینال را باز نگه دار.

### ترمینال ۲ --- اجرای World

``` bash
source /opt/ros/jazzy/setup.bash

bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

این اسکریپت Gazebo Server و GUI را اجرا می‌کند و World فاز ۱ را بارگذاری
می‌کند.

### ترمینال ۳ --- Spawn ربات

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

ros2 run ros_gz_sim create \
  --world scara_workcell \
  --file ~/scara_ws/src/scara_description/urdf/scara.urdf \
  --name scara_rrpr \
  -x 0 -y 0 -z 0
```

این دستور ربات را از URDF جدید می‌سازد و داخل World قرار می‌دهد.

### مرحله ۴ --- بررسی کنترلرهای فعلی بازو

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

اگر کنترلرها فعال نیستند، آن‌ها را اجرا کن:

``` bash
ros2 run controller_manager spawner \
  joint_state_broadcaster \
  --controller-manager /controller_manager
```

``` bash
ros2 run controller_manager spawner \
  scara_controller \
  --controller-manager /controller_manager
```

دوباره بررسی کن:

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

در این فاز باید `joint_state_broadcaster` و `scara_controller` فعال
باشند.

### مرحله ۵ --- بررسی رابط‌های مفصل گریپر

``` bash
ros2 control list_hardware_interfaces \
  --controller-manager /controller_manager
```

باید رابط‌های مربوط به این دو مفصل را ببینی:

``` text
left_finger_joint/position
left_finger_joint/velocity
right_finger_joint/position
right_finger_joint/velocity
```

رابط فرمان Position فک‌ها فعلاً آزاد و بدون کنترلر است. این وضعیت در فاز ۲
طبیعی است.

### مرحله ۶ --- بررسی Joint State

``` bash
ros2 topic echo /joint_states --once
```

در فهرست `name` باید این دو نام هم دیده شوند:

``` text
left_finger_joint
right_finger_joint
```

مقدار اولیه هر دو باید نزدیک صفر باشد؛ یعنی گریپر در حالت باز قرار دارد.

### مرحله ۷ --- اجرای حرکت قبلی بازو

بعد از فعال بودن `scara_controller`:

``` bash
ros2 run scara_workcell task_demo --duration 5
```

این برنامه حرکت قبلی بازو را اجرا می‌کند. گریپر جدید همراه بازو حرکت
می‌کند، اما فک‌ها هنوز باز و ثابت می‌مانند.

**نتیجه مورد انتظار در Gazebo:**

-   میز، نوار و سینی‌های فاز ۱
-   ربات SCARA با همان چهار مفصل اصلی
-   بدنه گریپر در انتهای محور ابزار
-   دو فک موازی در حالت باز
-   حرکت بازوی SCARA در Motion Demo

------------------------------------------------------------------------

## ۹. بازگردانی تغییرات در صورت بروز مشکل

اسکریپت قبل از تغییر فایل، این Backup را می‌سازد:

``` text
src/scara_description/urdf/scara.urdf.phase2.bak
```

برای بازگردانی:

``` bash
cd ~/scara_ws

cp \
  src/scara_description/urdf/scara.urdf.phase2.bak \
  src/scara_description/urdf/scara.urdf
```

`cp` نسخه پشتیبان را روی فایل فعلی کپی می‌کند.

اگر بخواهی اسکریپت را دوباره اجرا کنی، بعد از بازگردانی Backup را به نام
دیگری منتقل کن تا اسکریپت با فایل پشتیبان قبلی برخورد نکند:

``` bash
mv \
  src/scara_description/urdf/scara.urdf.phase2.bak \
  src/scara_description/urdf/scara.urdf.phase2.bak.saved
```

------------------------------------------------------------------------

## ۱۰. چک‌لیست فاز ۲

### کارهای طراحی و کدنویسی

-   [x] بررسی URDF واقعی ارسالی
-   [x] بررسی `tool_link` و فک‌های ثابت قبلی
-   [x] انتخاب جهت گرفتن برد از دو سمت عرض ۱۰۰ میلی‌متری
-   [x] طراحی ابعاد بدنه و دو فک
-   [x] تعیین فاصله باز و بسته فک‌ها
-   [x] تعیین دو Prismatic Joint
-   [x] محاسبه ممان اینرسی هر فک
-   [x] اضافه کردن Visual و Collision
-   [x] اضافه کردن Inertial
-   [x] آماده‌سازی اسکریپت اعمال تغییرات
-   [x] آزمایش اسکریپت روی کپی URDF ارسالی و بررسی ساختار XML
-   [ ] اجرای اسکریپت روی Workspace اصلی
-   [ ] موفقیت `check_urdf`
-   [ ] Build موفق `scara_description`
-   [ ] مشاهده گریپر جدید در Gazebo
-   [ ] مشاهده دو مفصل در `/joint_states`
-   [ ] اجرای موفق Motion Demo با گریپر جدید

### فازهای بعدی

-   [ ] فاز ۳: کنترل باز و بسته شدن دو فک با ROS 2 Control
-   [ ] فاز ۴: Attach و Detach قطعه در Gazebo
-   [ ] فاز ۵: تنظیم TCP و ارتفاع تماس
-   [ ] فاز ۶: اجرای Pick & Place و بررسی برخورد مسیر

------------------------------------------------------------------------

## ۱۱. نکته درباره اعتبارسنجی

اسکریپت روی کپی فایل واقعی `scara.urdf` ارسالی آزمایش شد. ساختار XML،
وجود دو Link و دو Joint جدید، اتصال هر دو فک به `tool_link`، و رابط‌های
`ros2_control` بررسی شدند.

این آزمایش معادل اجرای `check_urdf` یا اجرای Gazebo روی لپ‌تاپ نیست.
تأیید نهایی فاز ۲ زمانی است که تو دستورات بخش ۷ و ۸ را روی سیستم خودت
اجرا کنی و تصویر Gazebo و خروجی ترمینال را بفرستی.

**در این فاز هیچ تغییری در D-H، FK/IK، مفصل‌های اصلی ربات، World یا
Waypointهای فاز ۱ انجام نمی‌شود.**
