# آزمایشگاه اصول رباتیک | بازسازی و کنترل ربات SCARA با ROS 2 Jazzy

**راهنمای دانشجو — نسخهٔ Markdown قابل استفاده در VS Code و GitHub**  
**سیستم هدف:** Ubuntu 24.04 LTS · ROS 2 Jazzy · Gazebo Harmonic · Python 3  
**ربات:** SCARA چهاردرجه‌آزادی، با ساختار **RRPR** (دورانی، دورانی، کشویی، دورانی)

> **روش استفاده:** توضیحات را به‌ترتیب بخوانید؛ هر قطعه‌کد با برچسب `bash` را در ترمینال Ubuntu/VS Code کپی کنید. لازم نیست کدهای بزرگ URDF، کنترلرها یا سینماتیک را دوباره تایپ کنید: آن‌ها در فایل‌های پروژه موجودند و در هر بخش به مسیرشان ارجاع داده شده است. این راهنما بر اساس نسخهٔ Jupyter Notebook همین آزمایشگاه بازنویسی شده است.

**مخزن پروژه:** [Scara-Arm-in-ROS2](https://github.com/amirarsalan7/Scara-Arm-in-ROS2)  
**مطالعهٔ ریاضی:** *Modern Robotics*، Lynch و Park، فصل‌های ۳ و ۴ و ۶ و پیوست C (Denavit–Hartenberg).

---

## هدف آزمایشگاه

در پایان تمرین، دانشجو می‌تواند با مفهوم Node، Topic، Service و Action کار کند؛ Package و Workspace بسازد؛ فایل URDF را بررسی کند؛ ربات را در RViz2 و Gazebo ببیند؛ چهار مفصل را با `ros2_control` و RQT حرکت دهد؛ و FK/IK را با روش D–H از ترمینال محاسبه و مقایسه کند.

**ترتیب:** آماده‌سازی سیستم → ROS 2 → ساخت پکیج → دریافت پروژه → URDF → RViz2 → Gazebo → کنترلرها → FK/IK → تمرین نهایی.

> برای جلوگیری از تغییر پروژهٔ شخصی مدرس، تمام دستورهای دانشجویی از پوشهٔ **`~/scara_course_ws`** استفاده می‌کنند. این Workspace را با Workspace مدرس (`~/scara_ws`) اشتباه نگیرید.

## ۰. انتخاب سیستم عامل و آماده‌سازی

ترکیب پیشنهادی کلاس: **Ubuntu Desktop 24.04 LTS (64-bit)**، **ROS 2 Jazzy** و **Gazebo Harmonic**. نصب Ubuntu در کنار سیستم عامل دیگر به پشتیبان‌گیری و بررسی پارتیشن‌ها نیاز دارد؛ در این جزوه عمداً دستوری برای تغییر دیسک ارائه نشده است.

نسخهٔ سیستم و Python را بررسی کنید:

```bash
lsb_release -a
uname -m
python3 --version
```

برای محیط گرافیکی Gazebo، شتاب‌دهی گرافیکی توصیه می‌شود. نصب درایور NVIDIA جزو مراحل اجباری کلاس نیست.

## ۱. نصب ROS 2 Jazzy و ابزارهای مورد نیاز

اگر ROS 2 و Gazebo را از قبل نصب کرده‌اید، از نصب مجدد صرف‌نظر کنید و فقط بخش «بررسی نصب» را اجرا کنید.

### ۱.۱. آماده‌سازی Ubuntu

```bash
sudo apt update
sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LANG=en_US.UTF-8
sudo add-apt-repository universe
```

### ۱.۲. افزودن مخزن رسمی ROS 2

این بخش برای **Ubuntu 24.04** و نصب بسته‌های DEB است. در صورت تغییر روش نصب رسمی، ابتدا [راهنمای ROS 2 Jazzy](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html) را بررسی کنید.

```bash
export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F '"tag_name"' | awk -F'"' '{print $4}')

echo "$ROS_APT_SOURCE_VERSION"

curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"

sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update
```

### ۱.۳. نصب ابزارهای درس

```bash
sudo apt install -y \
  ros-jazzy-desktop ros-dev-tools \
  ros-jazzy-xacro ros-jazzy-robot-state-publisher \
  ros-jazzy-joint-state-publisher-gui \
  ros-jazzy-ros-gz ros-jazzy-gz-ros2-control \
  ros-jazzy-controller-manager \
  ros-jazzy-joint-state-broadcaster \
  ros-jazzy-joint-trajectory-controller \
  ros-jazzy-rqt-joint-trajectory-controller \
  liburdfdom-tools python3-colcon-common-extensions \
  python3-venv git
```

### ۱.۴. بررسی نصب

```bash
source /opt/ros/jazzy/setup.bash
ros2 --help
gz sim --version
ros2 pkg prefix ros_gz_sim
ros2 pkg prefix gz_ros2_control
```

برای فعال‌شدن ROS در ترمینال‌های Bash جدید، **فقط یک بار** اجرا کنید:

```bash
grep -qxF 'source /opt/ros/jazzy/setup.bash' ~/.bashrc || echo 'source /opt/ros/jazzy/setup.bash' >> ~/.bashrc
```

**نکته:** در این پروژه افزونهٔ شبیه‌سازی `gz_ros2_control` مخصوص Gazebo Harmonic استفاده می‌شود، نه `gazebo_ros2_control` مربوط به Gazebo Classic.

## ۲. آشنایی عملی با ROS 2

**Node** یک برنامهٔ ROS، **Topic** مسیر انتشار پیوستهٔ پیام، **Service** رابط درخواست/پاسخ، و **Action** مناسب عملیات طولانی و قابل پیگیری است. برای مثال، کنترل مسیر ربات از Action به نام `FollowJointTrajectory` استفاده می‌کند.

**ترمینال A — ناشر:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_cpp talker
```

**ترمینال B — مشترک:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_py listener
```

**ترمینال C — بررسی پیام‌ها:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 node list
ros2 topic list
ros2 topic echo /chatter --once
ros2 topic info /chatter
ros2 interface show std_msgs/msg/String
ros2 service list | head
ros2 action list
```

**انتظار:** در ترمینال B پیام `I heard` دیده شود. در پایان با `Ctrl+C` دو برنامهٔ نمونه را ببندید.

## ۳. Workspace و ساخت یک Package آزمایشی

Workspace شامل فایل‌های منبع (`src/`)، خروجی ساخت (`build/`)، فایل‌های نصب‌شده (`install/`) و گزارش‌ها (`log/`) است. برای یادگیری `ros2 pkg create`، یک پکیج آزمایشی جداگانه می‌سازیم:

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ros2_practice_ws/src
cd ~/ros2_practice_ws/src

ros2 pkg create ros2_intro_py \
  --build-type ament_python \
  --license Apache-2.0 \
  --node-name hello_node \
  --dependencies rclpy

cd ~/ros2_practice_ws
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix ros2_intro_py
ros2 run ros2_intro_py hello_node
```

فایل برنامهٔ آزمایشی در `~/ros2_practice_ws/src/ros2_intro_py/ros2_intro_py/hello_node.py` است. این پوشهٔ تمرینی از پروژهٔ اصلی SCARA جداست.

## ۴. دریافت سورس SCARA از GitHub

برای اینکه دانشجو نیاز نداشته باشد صدها خط URDF و Python را تایپ کند، سورس پروژه را دریافت می‌کنیم:

```bash
cd ~
git clone https://github.com/amirarsalan7/Scara-Arm-in-ROS2.git scara_course_ws
cd ~/scara_course_ws
ls src
code ~/scara_course_ws
```

**پکیج‌های اصلی موجود در سورس:**

| پکیج | وظیفه |
|---|---|
| `scara_description` | فایل URDF، مشخصات کنترلر و Launch |
| `scara_kinematics` | سینماتیک FK/IK بر پایهٔ PoE و کتابخانهٔ Modern Robotics |
| `scara_dh` | سینماتیک FK/IK با روش Modified D–H و ضرب دستی ماتریس‌ها |

**منابع کد برای مطالعه (بدون بازنویسی در این جزوه):**

- [مدل ربات — `src/scara_description/urdf/scara.urdf`](https://github.com/amirarsalan7/Scara-Arm-in-ROS2/blob/main/src/scara_description/urdf/scara.urdf)
- [پیکربندی کنترلر — `scara_controllers.yaml`](https://github.com/amirarsalan7/Scara-Arm-in-ROS2/blob/main/src/scara_description/config/scara_controllers.yaml)
- [Launch انتشار مدل — `scara_state.launch.py`](https://github.com/amirarsalan7/Scara-Arm-in-ROS2/blob/main/src/scara_description/launch/scara_state.launch.py)
- [کد محاسبات D–H — پوشهٔ `src/scara_dh`](https://github.com/amirarsalan7/Scara-Arm-in-ROS2/tree/main/src/scara_dh)
- [کد PoE — پوشهٔ `src/scara_kinematics`](https://github.com/amirarsalan7/Scara-Arm-in-ROS2/tree/main/src/scara_kinematics)

### ۴.۱. تنظیم مسیرهای مخصوص رایانهٔ دانشجو

در نسخهٔ اولیهٔ پروژه، مسیر فایل کنترلر در URDF و مسیر مدل در Launch برای Workspace سازنده نوشته شده‌اند. دستورهای زیر آن‌ها را با `~/scara_course_ws` فعلی هماهنگ می‌کنند. **فقط یک بار، بعد از Clone، اجرا کنید.**

```bash
# Set the Gazebo controller YAML path for this user's home directory
sed -i "s|/home/arsalan/scara_ws/|$HOME/scara_course_ws/|g" \
  ~/scara_course_ws/src/scara_description/urdf/scara.urdf

# Set the robot_state_publisher launch file's URDF path
sed -i 's|scara_ws/src/scara_description/urdf/scara.urdf|scara_course_ws/src/scara_description/urdf/scara.urdf|g' \
  ~/scara_course_ws/src/scara_description/launch/scara_state.launch.py

# Optional but useful for compatibility with the RQT XML parser:
# Remove an XML declaration if it is the first line.
sed -i '1{/^<?xml /d;}' \
  ~/scara_course_ws/src/scara_description/urdf/scara.urdf
```

سپس پکیج‌ها را Build کنید:

```bash
cd ~/scara_course_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source ~/scara_course_ws/install/setup.bash
ros2 pkg list | grep -E '^scara_(description|dh|kinematics)$'
```

**نکته:** برای استفاده از `ros2 launch scara_description ...` باید فایل‌های Launch در `CMakeLists.txt` نصب شده باشند. نسخهٔ اولیهٔ مخزن چنین قاعده‌ای ندارد؛ در این راهنما فعلاً فایل Launch را **با مسیر مستقیم** اجرا می‌کنیم تا لازم نباشد کد CMake را تغییر دهید.

## ۵. بررسی URDF و مفاهیم Link/Joint

ربات چهار مفصل متحرک دارد: `joint1` و `joint2` و `joint4` دورانی هستند؛ `joint3` یک مفصل کشویی است. `world_to_base` ثابت است و درجهٔ آزادی جدیدی ایجاد نمی‌کند.

در VS Code فایل `src/scara_description/urdf/scara.urdf` را باز و این سه تگ را پیدا کنید:

- `visual`: هندسه و رنگ قابل نمایش؛
- `collision`: هندسهٔ برخورد برای فیزیک Gazebo؛
- `inertial`: جرم، مرکز جرم و ممان اینرسی.

**اعتبارسنجی فایل:**

```bash
source /opt/ros/jazzy/setup.bash
check_urdf ~/scara_course_ws/src/scara_description/urdf/scara.urdf

gz sdf -p ~/scara_course_ws/src/scara_description/urdf/scara.urdf \
  > /tmp/scara_course_preview.sdf
```

**انتظار:** `check_urdf` مدل را بپذیرد و زنجیرهٔ `world → base_link → link1 → link2 → slider_link → tool_link` را نشان دهد.

**تمرین مطالعه:** طول بازوها (`0.30` و `0.25` متر)، بازهٔ مفصل کشویی (`0–0.08` متر) و محور هر Joint را در URDF بیابید. می‌توانید مدل را بعداً به Xacro تبدیل کنید؛ در این نسخه، مرجع مستقیم ما `scara.urdf` است.

## ۶. نمایش SCARA در RViz2

در این مرحله فقط نمایش هندسی و کنترل نمایشی مفصل‌ها را انجام می‌دهیم؛ هنوز فرمانی به Gazebo نمی‌فرستیم.

**ترمینال R1 — انتشار مدل (باز بماند):**

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
ros2 launch ~/scara_course_ws/src/scara_description/launch/scara_state.launch.py
```

**ترمینال R2 — اسلایدرهای مفصلی:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 run joint_state_publisher_gui joint_state_publisher_gui
```

**ترمینال R3 — RViz:**

```bash
source /opt/ros/jazzy/setup.bash
rviz2
```

در RViz مقدار **Fixed Frame = `world`** قرار دهید؛ سپس `Add → RobotModel` و `Description Source = Topic` و `Description Topic = /robot_description` را انتخاب کنید. با چهار اسلایدر موقعیت نمایشی مفصل‌ها را تغییر دهید.

**مهم:** پیش از کنترل واقعی در Gazebo، برنامهٔ `joint_state_publisher_gui` را متوقف کنید تا `/joint_states` توسط کنترلر واقعی منتشر شود.

## ۷. اجرای Gazebo Harmonic

در بعضی سیستم‌ها اجرای هم‌زمان GUI/Server صفحهٔ سفید ایجاد می‌کند. در این صورت، دو فرایند را در دو ترمینال مجزا با **مقادیر یکسان `GZ_PARTITION` و `GZ_IP`** راه‌اندازی کنید. فقط **یک Server** باز باشد.

**ترمینال G1 — سرور World نمونه:**

```bash
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
gz sim -s -r -v 4 shapes.sdf
```

**ترمینال G2 — GUI:**

```bash
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
QT_QPA_PLATFORM=xcb gz sim -g -v 4
```

در سیستم هیبریدی Intel/NVIDIA **فقط در صورت نیاز** می‌توان خط آخر را با این دستور جایگزین کرد:

```bash
QT_QPA_PLATFORM=xcb __NV_PRIME_RENDER_OFFLOAD=1 \
  __GLX_VENDOR_LIBRARY_NAME=nvidia gz sim -g -v 4
```

**ترمینال G3 — کنترل اتصال:**

```bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
gz service -l | grep -E '^/gazebo/worlds$|^/world/'
```

**انتظار:** در ابتدا شکل‌های سه‌بعدی World `shapes` دیده شوند. تا زمانی که این مرحله موفق نشده، ربات را Spawn نکنید.

## ۸. ورود SCARA به Gazebo و راه‌اندازی ros2_control

`gz_ros2_control` رابط بین مفصل‌های شبیه‌سازی و Controller Manager است. **`robot_state_publisher` باید روشن باشد** تا Topic `/robot_description` منتشر شود؛ اگر ترمینال R1 را بسته‌اید، آن را دوباره اجرا کنید.

**ترمینال جدید — Spawn ربات:**

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1

ros2 run ros_gz_sim create --world shapes \
  --file ~/scara_course_ws/src/scara_description/urdf/scara.urdf \
  --name scara_rrpr -x 0 -y -2 -z 0
```

**بررسی و فعال‌سازی کنترلرها:**

```bash
ros2 topic info /robot_description
ros2 control list_controllers --controller-manager /controller_manager
```

اگر کنترلرها هنوز `active` نیستند، **هر کدام را فقط یک بار** فعال کنید:

```bash
ros2 run controller_manager spawner joint_state_broadcaster \
  --controller-manager /controller_manager

ros2 run controller_manager spawner scara_controller \
  --controller-manager /controller_manager

ros2 control list_controllers --controller-manager /controller_manager
ros2 control list_hardware_interfaces --controller-manager /controller_manager
```

**انتظار:** هر دو کنترلر `joint_state_broadcaster` و `scara_controller` در وضعیت `active` باشند.

## ۹. فرمان حرکت و کنترل گرافیکی با RQT

فرمان زیر از طریق `joint_trajectory_controller` چهار مفصل را به مقادیر هدف می‌برد. واحد مفصل‌های دورانی **رادیان** و مفصل کشویی **متر** است.

```bash
source /opt/ros/jazzy/setup.bash

ros2 topic pub --once /scara_controller/joint_trajectory \
  trajectory_msgs/msg/JointTrajectory \
  "{joint_names: ['joint1', 'joint2', 'joint3', 'joint4'], points: [{positions: [0.4, -0.6, 0.04, 0.8], time_from_start: {sec: 4}}]}"

ros2 topic echo /joint_states --once
ros2 action list | grep follow_joint_trajectory
```

**RQT — کنترل اسلایدری:**

```bash
ros2 run rqt_joint_trajectory_controller \
  rqt_joint_trajectory_controller
```

در پنجرهٔ RQT ابتدا `/controller_manager` و سپس `scara_controller` را انتخاب کنید. از GUI و فرمان‌های خودکار ترمینالی **به‌صورت هم‌زمان برای یک کنترلر** استفاده نکنید.

## ۱۰. FK و IK با روش D–H — بدون کپی کدهای بلند

در درس، مفهوم تبدیل همگن را با ماتریس‌های `4×4` بررسی می‌کنیم. قرارداد D–H مورد استفاده در این پروژه، مطابق **Appendix C کتاب Modern Robotics** است:

\[
A_i=R_x(\alpha_{i-1})\,T_x(a_{i-1})\,T_z(d_i)\,R_z(\phi_i)
\]

\[
T_{base,tool}=T_z(0.20)A_1A_2A_3A_4
\]

**به‌جای رونویسی کد:** فایل‌های `src/scara_dh/scara_dh/dh_math.py` و `src/scara_dh/scara_dh/scara_dh.py` را باز کنید؛ ضرب ماتریس، جدول D–H، FK و حل تحلیلی IK در همین فایل‌ها پیاده‌سازی شده‌اند. این پکیج برای این محاسبات به NumPy یا `modern_robotics` وابسته نیست.

**اجرای مثال‌ها:**

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash

ros2 run scara_dh demo_dh
ros2 run scara_dh fk_dh 0.4 -0.6 0.04 0.8
ros2 run scara_dh ik_dh 0.521335 0.067158 0.10 0.6
```

**نمونه‌های اضافی:**

```bash
ros2 run scara_dh fk_dh 0.2 0.8 0.02 -0.4
ros2 run scara_dh fk_dh -0.7 -0.9 0.06 0.5
```

**منوی تعاملی محاسبات، برای هر تعداد موقعیت دلخواه:**

```bash
ros2 run scara_dh menu_dh
```

در منو: گزینهٔ `1` برای FK (ورودی مفصل‌ها)، گزینهٔ `2` برای IK (ورودی `x y z yaw`) و `0` برای خروج است.

**خروجی مرجع برای مثال اول:**

```text
Tool pose: x ≈ 0.521335 m, y ≈ 0.067158 m,
           z = 0.100000 m, yaw = 0.600000 rad
```

دو جواب IK ممکن است به **یک ماتریس موقعیت و جهت مشترک** برسند؛ به این دو حالت معمولاً Elbow-up و Elbow-down گفته می‌شود. این پکیج قبل از پذیرش جواب، محدودیت‌های مفصل و خطای بازسازی FK را هم بررسی می‌کند. جابه‌جایی محاسبه‌شده در این بخش **به‌صورت خودکار** به Gazebo فرمان داده نمی‌شود؛ برای آن یک Motion Client جدا نیاز است.

### مطالعهٔ اختیاری: روش PoE

در پکیج `scara_kinematics` نسخهٔ دیگری از FK/IK با روش **Product of Exponentials** وجود دارد. کد آن را در `src/scara_kinematics/scara_kinematics/fk.py` و `ik.py` بخوانید. برای اجرای آن از یک محیط مجازی استفاده کنید:

```bash
/usr/bin/python3 -m venv --system-site-packages ~/scara_course_ws/.venv
source ~/scara_course_ws/.venv/bin/activate
python -m pip install numpy modern_robotics
source ~/scara_course_ws/install/setup.bash
python -m scara_kinematics.demo
```

هدف آموزشی: مقایسهٔ خروجی دو روش PoE و D–H برای یک پیکربندی یکسان.

## ۱۱. تمرین اختیاری: محیط Pick & Place در Gazebo

برای تبدیل آزمایشگاه به محیط صنعتی، در مرحلهٔ تکمیلی یک **World با میز، محل Pick، محل Place و قطعه** طراحی می‌کنیم. فایل پیشنهادی در پروژهٔ توسعه‌یافته `src/scara_workcell/worlds/scara_workcell.sdf` است؛ این افزونه ممکن است **هنوز در نسخهٔ GitHub دوره موجود نباشد** و باید از مدرس دریافت شود.

در صورت وجود فایل:

```bash
ls ~/scara_course_ws/src/scara_workcell/worlds/scara_workcell.sdf
```

در این مرحله تفاوت «حرکت به محل قطعه» با «برداشتن واقعی قطعه» را توضیح دهید. اتصال/جداسازی گریپر، برنامه‌ریزی مسیر و بررسی برخورد نیازمند توسعهٔ جداگانه‌اند.

## ۱۲. استفاده از Git و GitHub

در یک Workspace آموزشی، پوشه‌های `build/`، `install/`، `log/` و `.venv/` را Commit نکنید. اگر پروژه را از GitHub Clone کرده‌اید، Remote از قبل تنظیم شده است:

```bash
cd ~/scara_course_ws
git status
git remote -v
git diff
```

نمونهٔ ثبت **فقط یک پکیج** بعد از ویرایش آن:

```bash
git add src/scara_dh/
git diff --cached --name-only
git commit -m "Improve SCARA DH exercises"
```

ارسال تغییرات به مخزن اصلی فقط در صورتی ممکن است که دسترسی نوشتن داشته باشید. برای تمرین شخصی بهتر است Fork خودتان را بسازید.

## ۱۳. رفع خطاهای رایج

| مشکل | بررسی اولیه |
|---|---|
| `ros2: command not found` | `source /opt/ros/jazzy/setup.bash` |
| `Package not found` | از ریشهٔ Workspace، `colcon build --symlink-install` و سپس `source install/setup.bash` |
| خطای URDF | `check_urdf` و بسته بودن تگ‌ها، نام یکتای لینک‌ها |
| RViz خالی است | `Fixed Frame = world` و `/robot_description` را بررسی کنید |
| Gazebo سفید یا خالی است | اول `shapes.sdf`، سپس Server/GUI جدا و مقادیر یکسان `GZ_PARTITION/GZ_IP`؛ فقط یک Server |
| `Waiting for robot_description` | Launch انتشار مدل را روشن و `ros2 topic info /robot_description` را بررسی کنید |
| کنترلرها `inactive` هستند | Spawner را اجرا و `list_controllers` را بررسی کنید |
| RQT خطای XML می‌دهد | نبودن متن/خط خالی قبل از اعلان XML، و اجرای تنها یک Publisher معتبرِ مدل را بررسی کنید |
| IK جواب ندارد | حدود مفصل‌ها، فاصلهٔ افقی و بازهٔ ارتفاع تقریباً `0.06 ≤ z ≤ 0.14 m` |
| افزونهٔ Gazebo، YAML را پیدا نمی‌کند | مسیر فایل YAML در انتهای URDF را با `echo "$HOME"` و پوشهٔ Workspace تطبیق دهید |

برای بررسی سریع وضعیت سیستم:

```bash
pgrep -af '^gz sim'
ros2 topic info /robot_description
ros2 control list_controllers --controller-manager /controller_manager
ros2 topic echo /joint_states --once
```

## ۱۴. تکالیف پیشنهادی دانشجویان

1. تصویر ربات را در RViz2 و Gazebo ثبت و مفصل‌های R1، R2، P3 و R4 را مشخص کنید.
2. یک بردار مفصلی دلخواه وارد کنید و موقعیت ابزار را با FK به دست آورید.
3. همان موقعیت را به IK بدهید؛ تعداد جواب‌ها و محدودیت هر جواب را توضیح دهید.
4. خروجی FK روش D–H را با مدل `scara_kinematics` مقایسه کنید.
5. با RQT همان بردار مفصلی را به ربات در Gazebo فرمان دهید و `/joint_states` را ثبت کنید.
6. **تکلیف پیشرفته:** یک گره `rclpy` بسازید که نتیجهٔ IK را با `FollowJointTrajectory` به کنترلر ارسال کند.

**اقلام تحویل:** سورس یا لینک مخزن، تصویر RViz، تصویر Gazebo، خروجی دو کنترلر فعال، ماتریس تبدیل همگن، دو جواب IK و توضیح کوتاه تفاوت FK و IK.

---

## منابع

- [سورس کامل پروژهٔ SCARA در GitHub](https://github.com/amirarsalan7/Scara-Arm-in-ROS2)
- [نصب ROS 2 Jazzy روی Ubuntu](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
- [آموزش ساخت Package در ROS 2](https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Creating-Your-First-ROS2-Package.html)
- [سازگاری Gazebo Harmonic و ROS 2](https://gazebosim.org/docs/harmonic/ros_installation/)
- [مستندات `gz_ros2_control`](https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html)
- [کتاب Modern Robotics و منابع آموزشی](https://modernrobotics.org/)

> **راهنمای مدرس:** فایل جداگانهٔ `SCARA_Instructor_Runbook_ROS2_Jazzy.md` برای اجرای زندهٔ فرمان‌ها در کلاس تهیه شده است. این فایل حاضر برای مطالعه و تکرار تمرین‌ها توسط دانشجویان است.
