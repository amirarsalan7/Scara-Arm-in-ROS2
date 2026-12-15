# راهنمای مدرس — ارائهٔ عملی پروژهٔ SCARA در درس اصول رباتیک

**محیط مرجع:** Ubuntu Desktop 24.04 LTS · ROS 2 Jazzy · Gazebo Harmonic · VS Code · Python 3.12  
**فایل همراه دانشجو:** `SCARA_Student_Lab_ROS2_Jazzy.ipynb`  
**اصل مهم:** دوره را داخل `~/scara_course_ws` اجرا کنید؛ پروژهٔ اصلی مدرس `~/scara_ws` جدا بماند. **دستورهای این فایل برای کپی مستقیم در Terminal هستند، نه اجرای یک‌بارهٔ کل فایل.**

---

## پیش از شروع کلاس — چک‌لیست یک‌دقیقه‌ای

```bash
lsb_release -ds
source /opt/ros/jazzy/setup.bash
ros2 --help | head -n 8
gz sim --version
command -v rviz2 xacro check_urdf colcon
```

اگر ابزارها نصب نیستند، **فصل ۱ Notebook دانشجو** را اجرا کنید. برای نصب سریع روی دستگاهی که ROS repo از قبل اضافه شده:

```bash
sudo apt update
sudo apt install -y ros-jazzy-desktop ros-dev-tools \
  ros-jazzy-ros-gz ros-jazzy-gz-ros2-control \
  ros-jazzy-xacro ros-jazzy-joint-state-publisher-gui \
  ros-jazzy-controller-manager ros-jazzy-joint-state-broadcaster \
  ros-jazzy-joint-trajectory-controller ros-jazzy-rqt-joint-trajectory-controller \
  liburdfdom-tools python3-colcon-common-extensions
```

**توجه:** به درایور NVIDIA دست نزنید مگر مشکلی واقعاً وجود داشته باشد. روی لپ‌تاپ هیبریدی می‌توان GUI را با Offload اجرا کرد. هنگام تدریس از `sudo apt autoremove` به‌صورت خودکار استفاده نکنید.

---

## سناریوی پیشنهادی کلاس

| بخش | زمان پیشنهادی | آنچه روی پرده باید دیده شود |
|---|---:|---|
| ROS 2: Node و Topic | ۱۵ دقیقه | Talker / Listener و `ros2 topic list` |
| Workspace / Package | ۱۵ دقیقه | `colcon build` و ساختار `src/install` |
| URDF و RobotModel | ۳۰ دقیقه | SCARA در RViz2 و ۴ اسلایدر |
| Gazebo + Controller | ۳۵ دقیقه | چهار مفصل متحرک و ۲ Controller فعال |
| D–H / FK / IK | ۳۰ دقیقه | ماتریس ۴×۴، ۲ جواب IK و نمودار |
| World / Pick & Place (نمایشی) | ۱۵ دقیقه | دو ایستگاه و یک مکعب |

**مرز آموزش:** در مرحلهٔ Workcell، **انتقال واقعی قطعه با گریپر پیاده‌سازی نشده است**؛ فقط محیط و حرکت بازو نشان داده می‌شوند. اجرای سینماتیک داخل Notebook، به‌تنهایی Gazebo را حرکت نمی‌دهد؛ اتصال با ROS2 Controller لازم است.

---

## مرحله ۱ — ROS 2 را به دانشجویان نشان دهید

**Terminal A:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_cpp talker
```

**Terminal B:**

```bash
source /opt/ros/jazzy/setup.bash
ros2 run demo_nodes_py listener
```

**Terminal C:**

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

**توضیح شفاهی:** Node واحد اجراست؛ Topic انتشار/اشتراک؛ Service درخواست/پاسخ؛ Action فرمان زمان‌بر و قابل پیگیری. **نقطهٔ کنترل:** `I heard` باید ظاهر شود. برنامه‌های نمونه را با `Ctrl+C` متوقف کنید.

---

## مرحله ۲ — ساخت Workspace و Package

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/scara_course_ws/src
cd ~/scara_course_ws/src
ros2 pkg create scara_description --build-type ament_cmake --license Apache-2.0
cd ~/scara_course_ws
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix scara_description
code ~/scara_course_ws
```

**توضیح شفاهی:** Package واحد سازماندهی کد است؛ `src` منبع، `install` خروجی قابل استفاده، `build` موقت، `log` گزارش. برای دانشجویان، **Notebook بخش ۴** را باز و بلوک کامل تولید `scara.urdf.xacro` را اجرا کنید.

---

## مرحله ۳ — آماده‌سازی URDF و کنترلر

**منبع کپی کد کامل:** بخش ۴ Notebook. حتماً فایل‌های زیر ساخته شده باشند:

```text
~/scara_course_ws/src/scara_description/urdf/scara.urdf.xacro
~/scara_course_ws/src/scara_description/config/scara_controllers.yaml
~/scara_course_ws/src/scara_description/launch/view.launch.py
~/scara_course_ws/src/scara_description/launch/state.launch.py
```

**فقط یک بار به CMakeLists.txt اضافه شود:**

```bash
mkdir -p ~/scara_course_ws/src/scara_description/{urdf,config,launch,rviz}
sed -i '/^ament_package()/i install(DIRECTORY urdf launch config rviz DESTINATION share/${PROJECT_NAME})' \
  ~/scara_course_ws/src/scara_description/CMakeLists.txt
```

**Build و اعتبارسنجی:**

```bash
cd ~/scara_course_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select scara_description
source install/setup.bash
xacro src/scara_description/urdf/scara.urdf.xacro -o /tmp/scara_course.urdf
check_urdf /tmp/scara_course.urdf
```

**توضیح شفاهی:** `visual` شکل، `collision` برخورد، `inertial` جرم/اینرسی؛ R1 و R2 دورانی، P3 کشویی، R4 دورانی. World-to-base ثابت است و **درجهٔ آزادی پنجم نیست**. **نقطهٔ کنترل:** `check_urdf` درخت صحیح ربات را چاپ کند.

---

## مرحله ۴ — RViz2 و اسلایدرهای نمایش

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
ros2 launch scara_description view.launch.py
```

**در GUI:** `Global Options → Fixed Frame = world`؛ `Add → RobotModel`؛ `Description Source = Topic` و `Description Topic = /robot_description`. اسلایدرهای ۴ محور را حرکت دهید.

**توضیح شفاهی:** RViz دینامیک فیزیکی ندارد؛ `joint_state_publisher_gui` فقط JointState نمایشی منتشر می‌کند. **قبل از راه‌اندازی Gazebo** این Launch را با `Ctrl+C` ببندید تا با `joint_state_broadcaster` تداخل نکند.

---

## مرحله ۵ — Gazebo Harmonic (روش پایدار دو ترمینالی)

**Terminal G1 — Server (باز بماند):**

```bash
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
gz sim -s -r -v 4 shapes.sdf
```

**Terminal G2 — GUI:**

```bash
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
QT_QPA_PLATFORM=xcb gz sim -g -v 4
```

اگر سیستم هیبریدی Intel/NVIDIA و Offload از قبل **فعال و سالم** است، می‌توان به جای خط آخر GUI از این خط استفاده کرد:

```bash
QT_QPA_PLATFORM=xcb __NV_PRIME_RENDER_OFFLOAD=1 \
__GLX_VENDOR_LIBRARY_NAME=nvidia gz sim -g -v 4
```

**نقطهٔ کنترل:** شکل‌های `shapes.sdf` داخل Gazebo دیده شوند. صفحه سفید = پیش از بارگذاری ربات، بررسی ارتباط Server/GUI.

**Terminal G3 — سرویس‌ها:**

```bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
gz service -l | grep -E '^/gazebo/worlds$|^/world/'
pgrep -af '^gz sim'
```

**نکته:** تنها یک Server مربوط به سناریوی در حال اجرا لازم است.

---

## مرحله ۶ — Robot State Publisher و Spawn

**Terminal R1 — توضیحات ربات (باز بماند):**

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
ros2 launch scara_description state.launch.py
```

**Terminal R2 — Spawn در `shapes`:**

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
export GZ_PARTITION=scara_course
export GZ_IP=127.0.0.1
xacro ~/scara_course_ws/src/scara_description/urdf/scara.urdf.xacro \
  -o /tmp/scara_course.urdf
ros2 run ros_gz_sim create --world shapes \
  --file /tmp/scara_course.urdf --name scara_rrpr \
  -x 0 -y -2 -z 0
```

**توضیح شفاهی:** Xacro متغیرها و مسیر پکیج را به URDF معمولی تبدیل می‌کند؛ `robot_state_publisher` آن را روی `/robot_description` منتشر می‌کند. `gz_ros2_control` هنگام Spawn به این Topic نیاز دارد.

---

## مرحله ۷ — فعال‌سازی Controllerها

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic info /robot_description
ros2 control list_controllers --controller-manager /controller_manager
ros2 run controller_manager spawner joint_state_broadcaster \
  --controller-manager /controller_manager
ros2 run controller_manager spawner scara_controller \
  --controller-manager /controller_manager
ros2 control list_controllers --controller-manager /controller_manager
ros2 control list_hardware_interfaces --controller-manager /controller_manager
```

**نقطهٔ کنترل:** `joint_state_broadcaster active` و `scara_controller active`. اگر از قبل active هستند، Spawner را دوباره اجرا نکنید.

---

## مرحله ۸ — نمایش حرکت با Topic و GUI

```bash
ros2 topic pub --once /scara_controller/joint_trajectory \
  trajectory_msgs/msg/JointTrajectory \
  "{joint_names: ['joint1', 'joint2', 'joint3', 'joint4'], points: [{positions: [0.4, -0.6, 0.04, 0.8], time_from_start: {sec: 4}}]}"

ros2 topic echo /joint_states --once
ros2 action list | grep follow_joint_trajectory
```

GUI اختیاری (پس از توقف سایر ارسال‌کننده‌های فرمان):

```bash
ros2 run rqt_joint_trajectory_controller rqt_joint_trajectory_controller
```

**توضیح شفاهی:** RQT به `scara_controller` فرمان مفصلی می‌دهد؛ در مقابل، FK مختصات ابزار را از مفصل‌ها حساب می‌کند و IK مسئله را برعکس حل می‌کند.

---

## مرحله ۹ — نمایش FK و IK با D–H روی پرده

Notebook دانشجو را باز کنید و **سه سلول Python در بخش‌های ۹، ۱۰ و ۱۱** را به‌ترتیب Run کنید.

**مثال اول:**

```text
q = [0.4, -0.6, 0.04, 0.8]
x = 0.521335 m
y = 0.067158 m
z = 0.100000 m
yaw = 0.600000 rad
```

**نمونه‌های دوم و سوم:**

```text
B: q = [0.2, 0.8, 0.02, -0.4] -> (x,y,z,yaw) ≈ (0.429096, 0.269969, 0.12, 0.6)
C: q = [-0.7,-0.9,0.06,0.5] -> (x,y,z,yaw) ≈ (0.222153,-0.443159,0.08,-1.1)
```

**روی تخته:**

```text
T = T_z(0.20) A1 A2 A3 A4
Ai = Rx(alpha) Tx(a) Tz(d) Rz(phi)    # Modified D-H, Appendix C
x = 0.30 cos(q1) + 0.25 cos(q1+q2)
y = 0.30 sin(q1) + 0.25 sin(q1+q2)
z = 0.14 - q3
yaw = q1 + q2 + q4
```

**سؤال به دانشجو:** چرا دو IK جواب داریم؟ چرا در هر دو جواب، ماتریس ابزار یکسان می‌شود؟ FK/IK از برخورد ربات با میز یا مانع خبر دارند؟ (خیر؛ این کار به برنامه‌ریزی حرکت و مدل برخورد نیاز دارد.)

---

## مرحله ۱۰ — ساخت و اجرای پکیج مستقل scara_dh

**کد کامل در Notebook بخش ۱۲** (فایل‌های `dh_core.py` و `cli.py` و `setup.py`). پس از اجرای بلوک‌های ساخت:

```bash
cd ~/scara_course_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select scara_dh
source install/setup.bash
ros2 run scara_dh fk_dh 0.4 -0.6 0.04 0.8
ros2 run scara_dh ik_dh 0.521335 0.067158 0.10 0.6
```

**نقطهٔ کنترل:** محاسبات مستقل از Gazebo و بدون NumPy/ModernRobotics اجرا شوند. تأکید کنید که «اجرای سینماتیک» به‌تنهایی **فرمان حرکت** نیست؛ یک Node/Action Client برای اتصال به Gazebo باید ساخته شود.

---

## مرحله ۱۱ — نمایش Workcell (اختیاری)

از Notebook بخش ۱۳ فایل `~/scara_course_ws/worlds/scara_lab.sdf` را بسازید. **سرور قبلی `shapes` را بسته و سرور جدید را اجرا کنید**:

```bash
# New SERVER terminal
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course GZ_IP=127.0.0.1
gz sim -s -r -v 4 ~/scara_course_ws/worlds/scara_lab.sdf
```

```bash
# New GUI terminal
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=scara_course GZ_IP=127.0.0.1
QT_QPA_PLATFORM=xcb gz sim -g -v 4
```

```bash
# Spawn terminal (state.launch.py must be running)
source /opt/ros/jazzy/setup.bash
source ~/scara_course_ws/install/setup.bash
export GZ_PARTITION=scara_course GZ_IP=127.0.0.1
ros2 run ros_gz_sim create --world scara_lab \
  --file /tmp/scara_course.urdf --name scara_rrpr -x 0 -y 0 -z 0
```

**نمایش:** محل Pick آبی، Place سبز، مکعب نارنجی. «برداشتن واقعی» در این نسخه انجام نشده است؛ بعداً نیازمند TCP، گریپر و منطق grasp است.

---

## خطایابی سریع جلوی کلاس

```bash
# Is ROS robot description published?
ros2 topic info /robot_description

# Are controllers active?
ros2 control list_controllers --controller-manager /controller_manager

# Does the Gazebo world expose services?
export GZ_PARTITION=scara_course GZ_IP=127.0.0.1
gz service -l | grep /world/

# Any duplicate simulator processes?
pgrep -af '^gz sim'

# Verify generated URDF
check_urdf /tmp/scara_course.urdf

# Verify action exists
ros2 action list | grep follow_joint_trajectory
```

| علامت | اقدام |
|---|---|
| Gazebo سفید | اول `shapes.sdf`؛ سپس متغیرهای Transport و تک‌سرور بودن |
| RQT خطای `XML declaration` | `robot_description` نباید BOM/خط خالی قبل از اعلان XML داشته باشد؛ RSP را Restart کنید |
| `Waiting for robot_description` | Launch `state.launch.py` و Topic `/robot_description` |
| `No executable found` | `setup.py` و `colcon build` و `source install/setup.bash` |
| `package not found` | بررسی نام Package و `ros2 pkg prefix` |
| کنترلر خطای YAML | `config/scara_controllers.yaml` و مسیر تبدیل‌شده در URDF را بررسی کنید |

---

## کامیت کردن تغییرات پروژهٔ اصلی مدرس در دو Commit مستقل

**این بخش مخصوص `~/scara_ws` است؛ نه Workspace تمرین دانشجو.** برای دو Package مشخص‌شده:

```bash
cd ~/scara_ws
git status --short

git add src/scara_dh/
git diff --cached --name-only
git commit -m "Add SCARA D-H kinematics package"

git add src/scara_kinematics/
git diff --cached --name-only
git commit -m "Add SCARA kinematics package"

git push origin main
```

اگر فایل دیگری از قبل Staged باشد، قبل از Commit با `git diff --cached --name-only` آن را شناسایی کنید. برای `CAD` یا `scara_description` به همین روش از مسیرهای خودشان استفاده کنید. فایل موقت `.gitignore.swp` را Commit نکنید؛ در `.gitignore` الگوی `*.swp` و `.venv/` را ثبت کنید.

---

## پایان ارائه — سؤال‌هایی برای بحث و ارزیابی

- تفاوت RViz2 و Gazebo در چیست؟
- نقش `robot_state_publisher` و `joint_state_broadcaster` چیست؟
- چرا دو جواب IK به یک End-Effector Pose می‌رسند؟
- چرا حرکت در فضای Joint لزوماً خط مستقیم در فضای Cartesian نمی‌دهد؟
- چرا برای Pick & Place واقعی فقط FK/IK کافی نیست؟

**گام بعدی پروژه:** تعریف TCP واقعی، انتخاب شاخهٔ IK نزدیک به حالت فعلی، Action Client در `rclpy`، مسیرهای Cartesian، مانع‌یابی، و در نهایت گرفتن فیزیکی قطعه.

**منابع رسمی:**
- https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html
- https://gazebosim.org/docs/harmonic/ros_installation/
- https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html
- https://modernrobotics.org/
