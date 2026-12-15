# پروژه SCARA --- فاز ۱: بزرگ کردن Workcell

**ROS 2:** Jazzy\
**Gazebo Sim:** 8.15.0 (Harmonic)\
**Workspace:** `~/scara_ws`

## هدف این فاز

در این فاز فقط محیط شبیه‌سازی را بزرگ‌تر و مختصات آن را مرتب می‌کنیم.
ساختار ربات SCARA، فایل URDF، محاسبات D-H، کنترلرهای بازو و روش اجرای
قبلی حفظ می‌شوند.

مواردی که تغییر می‌کنند:

-   بزرگ‌تر شدن زمین و میز
-   بزرگ‌تر شدن صفحه ثابت نوار نقاله
-   تغییر اندازه و محل سه برد
-   بزرگ‌تر شدن دو سینی
-   تعریف شش محل قرارگیری برای هر سینی
-   هماهنگ کردن Waypoint مقصد اول با محل جدید سینی PASS

**در این فاز گریپر، Attach/Detach و Pick & Place فیزیکی ساخته نمی‌شوند.**
نوار نقاله نیز ثابت است و حرکت نمی‌کند.

------------------------------------------------------------------------

## ۱. اندازه‌های جدید

تمام اندازه‌ها در SDF برحسب متر هستند.

  قسمت                          اندازه قبلی            اندازه جدید
  ----------------- ----------------------- ----------------------
  Ground Plane                      4 × 4 m                5 × 5 m
  میز                           1.6 × 1.4 m            2.0 × 1.8 m
  صفحه نقاله ثابت             0.14 × 0.34 m          0.30 × 1.00 m
  هر سینی                     0.44 × 0.47 m          0.52 × 0.55 m
  هر برد              0.06 × 0.04 × 0.008 m   0.10 × 0.16 × 0.02 m
  جرم هر برد                       0.030 kg               0.180 kg

نام مدل `pick_pad` را در فایل SDF عوض نمی‌کنیم؛ فقط ابعادش را بزرگ می‌کنیم
تا ساختار قبلی World حفظ شود. از این مرحله به بعد این مدل نقش صفحه ثابت
نوار نقاله را دارد.

### محل میز و زمین

-   میز در مرکز جهان باقی می‌ماند.
-   سطح بالایی میز در ارتفاع `z = 0.000 m` است.
-   صفحه زمین بزرگ‌تر می‌شود و سطح بالایی آن با زیر میز هم‌ارتفاع می‌شود.
-   هیچ تغییری در ارتفاع پایه ربات یا URDF ایجاد نمی‌کنیم.

------------------------------------------------------------------------

## ۲. محل نوار نقاله و بردها

مرکز صفحه نقاله:

``` text
x = -0.470 m
y =  0.000 m
```

اندازه صفحه:

``` text
X = 0.300 m
Y = 1.000 m
Z = 0.014 m
```

مرکز صفحه در ارتفاع `z = 0.007 m` است؛ بنابراین سطح بالایی آن در ارتفاع
`z = 0.014 m` قرار می‌گیرد.

سه برد روی صفحه قرار می‌گیرند:

  برد         X مرکز   Y مرکز   Z مرکز
  --------- -------- -------- --------
  board_1     -0.470   -0.300    0.024
  board_2     -0.470    0.000    0.024
  board_3     -0.470    0.300    0.024

ابعاد هر برد:

``` text
X = 0.100 m
Y = 0.160 m
Z = 0.020 m
Mass = 0.180 kg
```

کف برد در ارتفاع `z = 0.014 m` است؛ یعنی روی صفحه نقاله قرار می‌گیرد.

------------------------------------------------------------------------

## ۳. محل دو سینی

مرکز سینی PASS:

``` text
x = 0.430 m
y = 0.340 m
```

مرکز سینی FAIL:

``` text
x = 0.430 m
y = -0.340 m
```

اندازه هر سینی:

``` text
X = 0.520 m
Y = 0.550 m
```

هر سینی شش نشانگر محل قرارگیری دارد: سه ستون در راستای X و دو ردیف در
راستای Y.

آفست محل‌ها نسبت به مرکز سینی:

``` text
X = -0.130, 0.000, +0.130 m
Y = -0.100, +0.100 m
```

### مختصات شش محل PASS

  محل            X       Y
  -------- ------- -------
  PASS 1     0.300   0.240
  PASS 2     0.430   0.240
  PASS 3     0.560   0.240
  PASS 4     0.300   0.440
  PASS 5     0.430   0.440
  PASS 6     0.560   0.440

### مختصات شش محل FAIL

  محل            X        Y
  -------- ------- --------
  FAIL 1     0.300   -0.240
  FAIL 2     0.430   -0.240
  FAIL 3     0.560   -0.240
  FAIL 4     0.300   -0.440
  FAIL 5     0.430   -0.440
  FAIL 6     0.560   -0.440

نشانگرهای دایره‌ای داخل سینی‌ها فقط محل مرکز هر برد را نشان می‌دهند؛ دیواره
فیزیکی جداکننده بین خانه‌ها نیستند.

### بررسی Reach

بیشترین فاصله مرکز یک محل سینی تا مرکز ربات:

``` text
sqrt(0.560² + 0.440²) = 0.712 m
```

Reach هندسی مدل فعلی با بازوهای ۴۰۰ و ۳۵۰ میلی‌متری برابر ۰٫۷۵۰ متر است؛
بنابراین مراکز هر ۱۲ محل داخل محدوده شعاعی قرار می‌گیرند.

با اجرای محاسبه IK فعلی پروژه، برای هر ۱۲ نقطه سینی در وضعیت Z آزمایشی
فعلی دو جواب IK پیدا شد. این تست فقط نقاط انتهایی را بررسی می‌کند و تأیید
مسیر بدون برخورد نیست.

------------------------------------------------------------------------

## ۴. ارتفاع صفحه‌ها و برد

ارتفاع سطح نقاله:

``` text
0.014 m
```

مرکز برد روی نقاله:

``` text
0.014 + 0.020 / 2 = 0.024 m
```

ارتفاع کف سینی فعلی:

``` text
0.012 m
```

مرکز برد روی سینی:

``` text
0.012 + 0.020 / 2 = 0.022 m
```

پس سطح برد روی نقاله و سینی فقط ۲ میلی‌متر اختلاف ارتفاع دارد. تنظیم
نهایی TCP و ارتفاع تماس گریپر را در فاز مربوط به گریپر انجام می‌دهیم؛ در
این فاز به ارتفاع‌های حرکتی بازو دست نمی‌زنیم.

------------------------------------------------------------------------

## ۵. فایل‌هایی که تغییر می‌کنند

  -------------------------------------------------------------------------------
  فایل                                               تغییر
  -------------------------------------------------- ----------------------------
  `src/scara_workcell/worlds/scara_workcell.sdf`     اندازه میز، زمین، نقاله،
                                                     بردها و سینی‌ها

  `src/scara_workcell/scara_workcell/waypoints.py`   مختصات مقصد اول و فهرست نقاط
                                                     سینی
  -------------------------------------------------------------------------------

فایل‌های زیر عمداً تغییر نمی‌کنند:

-   `src/scara_description/urdf/scara.urdf`
-   `src/scara_description/config/scara_controllers.yaml`
-   `src/scara_description/launch/scara_state.launch.py`
-   `src/scara_dh/`
-   `src/scara_kinematics/`

------------------------------------------------------------------------

## ۶. اسکریپت اعمال تغییرات

اسکریپت زیر از فایل‌های اصلی نسخه پشتیبان می‌گیرد و سپس SDF و Waypointها
را تغییر می‌دهد.

نام فایل:

``` text
SCARA_Phase1_Resize_Workcell.py
```

محل ذخیره در Workspace:

``` text
~/scara_ws/tools/SCARA_Phase1_Resize_Workcell.py
```

### کد کامل

``` python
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
```

برای جلوگیری از خطای کپی، فایل Python مستقل نیز همراه این راهنما ارائه
شده است. محتوای فایل مستقل را دقیقاً در مسیر بالا ذخیره کن.

------------------------------------------------------------------------

## ۷. اجرای فاز یک

### مرحله ۱ --- بستن برنامه‌های قبلی

اگر Gazebo یا Nodeهای ROS قبلی باز هستند، در ترمینال‌های مربوطه `Ctrl+C`
بزن تا بسته شوند.

### مرحله ۲ --- رفتن به Workspace

``` bash
cd ~/scara_ws
```

`cd` مسیر ترمینال را به Workspace تغییر می‌دهد.

### مرحله ۳ --- ساخت پوشه tools

``` bash
mkdir -p tools
```

-   `mkdir` پوشه می‌سازد.
-   `-p` یعنی اگر پوشه از قبل وجود داشته باشد، خطا ندهد.

### مرحله ۴ --- ساخت فایل اسکریپت

``` bash
nano tools/SCARA_Phase1_Resize_Workcell.py
```

کد فایل Python مستقل را در این فایل قرار بده.

در محیط `nano`:

-   `Ctrl+O`: ذخیره
-   `Enter`: تأیید نام فایل
-   `Ctrl+X`: خروج

### مرحله ۵ --- اجرای اسکریپت

``` bash
python3 tools/SCARA_Phase1_Resize_Workcell.py
```

معنی دستور:

-   `python3`: اجرای مفسر Python نسخه ۳
-   `tools/SCARA_Phase1_Resize_Workcell.py`: فایل تغییر دهنده Workcell

اسکریپت قبل از تغییر، از دو فایل اصلی نسخه پشتیبان می‌سازد:

``` text
scara_workcell.sdf.phase1.bak
waypoints.py.phase1.bak
```

اگر فایل پشتیبان از قبل وجود داشته باشد، دوباره بازنویسی نمی‌شود.

خروجی موفق باید شبیه این باشد:

``` text
PASS: table 2.00 x 1.80 m; ground 5.00 x 5.00 m.
PASS: fixed conveyor 0.30 x 1.00 m.
PASS: 3 boards 100 x 160 x 20 mm, 180 g each.
PASS: 2 trays resized; 6 slot markers on each tray.
PASS: maximum slot-center radius = 0.712 m (< 0.750 m).
PASS: SDF XML and waypoints updated.
NOTE: Gazebo appearance and contact still need local testing.
```

اگر خطا دریافت کردی، ادامه نده و متن کامل خطا را ارسال کن.

### مرحله ۶ --- بررسی تغییرات Git

``` bash
git status
```

این دستور فایل‌های تغییرکرده را نشان می‌دهد.

برای خلاصه تغییرات:

``` bash
git diff --stat
```

برای بررسی اختلاف فایل World:

``` bash
git diff -- src/scara_workcell/worlds/scara_workcell.sdf
```

برای بررسی Waypointها:

``` bash
git diff -- src/scara_workcell/scara_workcell/waypoints.py
```

### مرحله ۷ --- بررسی XML فایل SDF

``` bash
gz sdf -k src/scara_workcell/worlds/scara_workcell.sdf
```

این دستور فایل SDF را با ابزار خود Gazebo بررسی می‌کند. اگر خطای XML یا
ساختار SDF وجود داشته باشد، باید قبل از اجرای World برطرف شود.

### مرحله ۸ --- Build پکیج Workcell

``` bash
source /opt/ros/jazzy/setup.bash

colcon build --symlink-install --packages-select scara_workcell
```

-   `source`: محیط ROS 2 را فعال می‌کند.
-   `colcon build`: پکیج را می‌سازد.
-   `--symlink-install`: برای توسعه مناسب است و فایل‌های منبع را از طریق
    لینک در دسترس نگه می‌دارد.
-   `--packages-select scara_workcell`: فقط پکیج Workcell را Build
    می‌کند.

بعد از Build موفق:

``` bash
source ~/scara_ws/install/setup.bash
```

این دستور Workspace را به محیط ROS اضافه می‌کند.

------------------------------------------------------------------------

## ۸. اجرای Gazebo

روش اجرای قبلی حفظ شده است.

### ترمینال ۱ --- Robot State Publisher

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

این دستور مدل ربات و وضعیت Linkها را در ROS منتشر می‌کند. ترمینال را باز
نگه دار.

### ترمینال ۲ --- اجرای World

``` bash
source /opt/ros/jazzy/setup.bash

bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

این اسکریپت Gazebo Server و پنجره GUI را اجرا می‌کند و فایل World را از
مسیر پروژه می‌خواند.

### ترمینال ۳ --- اضافه کردن ربات به Gazebo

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

معنی بخش‌های مهم:

-   `ros2 run`: اجرای یک برنامه از یک پکیج ROS
-   `ros_gz_sim create`: ساخت یک مدل در Gazebo
-   `--world scara_workcell`: انتخاب World
-   `--file`: فایل URDF ربات
-   `--name`: نام مدل در Gazebo
-   `-x -y -z`: محل اولیه قرارگیری ربات

### بررسی کنترلرها

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

این دستور وضعیت کنترلرها را نشان می‌دهد. در این فاز کنترلر جدیدی اضافه
نمی‌کنیم.

وضعیت مطلوب:

``` text
joint_state_broadcaster    active
scara_controller           active
```

اگر فعال نبودند:

``` bash
ros2 run controller_manager spawner \
  joint_state_broadcaster \
  --controller-manager /controller_manager

ros2 run controller_manager spawner \
  scara_controller \
  --controller-manager /controller_manager
```

`spawner` کنترلر را در Controller Manager بارگذاری و فعال می‌کند.


### اجرای Motion Demo قبلی

``` bash
ros2 run scara_workcell task_demo --duration 5
```

این برنامه حرکت بازو به نقاط تعریف‌شده را آزمایش می‌کند. هنوز قطعه را
نمی‌گیرد و انتقال فیزیکی انجام نمی‌دهد.

------------------------------------------------------------------------

## ۹. چک‌لیست فاز یک

### تغییرات طراحی‌شده و در اسکریپت اعمال‌شده

   [x] بزرگ کردن Ground Plane به ۵ × ۵ متر
    -   [x] بزرگ کردن میز به ۲ × ۱٫۸ متر
    -   [x] بزرگ کردن صفحه ثابت نقاله به ۰٫۳۰ × ۱ متر
    -   [x] حفظ نام مدل قبلی `pick_pad`
    -   [x] تنظیم سه برد با ابعاد ۱۰۰ × ۱۶۰ × ۲۰ میلی‌متر
    -   [x] تنظیم جرم بردها به ۱۸۰ گرم
    -   [x] بزرگ کردن هر دو سینی به ۰٫۵۲ × ۰٫۵۵ متر
    -   [x] تعریف شش نشانگر در سینی PASS
    -   [x] تعریف شش نشانگر در سینی FAIL
    -   [x] تنظیم مختصات بردها و سینی‌ها
    -   [x] هماهنگ کردن Waypoint اول با PASS 1
    -   [x] بررسی شعاعی محل ۱۲ جایگاه

### تست‌هایی که باید روی سیستم تو انجام شوند

-   [ ] اجرای اسکریپت در `~/scara_ws`
-   [ ] بررسی خروجی `git diff`
-   [ ] اجرای `gz sdf -k`
-   [ ] Build موفق پکیج `scara_workcell`
-   [ ] اجرای Robot State Publisher
-   [ ] اجرای Gazebo World
-   [ ] مشاهده میز و نوار نقاله بزرگ‌تر
-   [ ] مشاهده سه برد روی نوار
-   [ ] مشاهده دو سینی با شش نشانگر در هرکدام
-   [ ] Spawn موفق ربات
-   [ ] اجرای موفق Motion Demo

### خارج از محدوده فاز یک

-   [ ] طراحی گریپر دو فک موازی
-   [ ] کنترل باز و بسته شدن گریپر
-   [ ] Attach و Detach قطعه
-   [ ] تنظیم TCP واقعی
-   [ ] محاسبه ارتفاع تماس نهایی
-   [ ] اجرای Pick & Place فیزیکی
-   [ ] بررسی برخورد کل مسیر

------------------------------------------------------------------------

## ۱۰. نکته مهم درباره نتیجه تست

اسکریپت روی کپی فایل‌های فعلی بررسی شده است:

-   XML فایل SDF با parser پایتون خوانده شد.
-   تعداد نشانگرهای هر سینی شش عدد شد.
-   ابعاد و جرم هر سه برد بررسی شد.
-   Syntax فایل Python بررسی شد.
-   برای ۱۲ مرکز جایگاه، دو جواب IK در وضعیت Z آزمایشی فعلی به دست آمد.

این تست‌ها جای اجرای Gazebo روی لپ‌تاپ را نمی‌گیرند. تأیید نهایی فاز یک
زمانی است که World روی سیستم تو بالا بیاید و چیدمان را در GUI ببینی.
