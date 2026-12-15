# راهنمای نمایش فایل نمونه SCARA در RViz2 و کنترل مفصل‌ها با اسلایدر

این راهنما برای نمایش فایل `scara_.urdf` به‌عنوان **مدل آموزشی و نمونه** نوشته شده است. هدف این است که ساختار URDF را توضیح بدهیم، درستی XML/ساختار ربات را بررسی کنیم، مدل را در RViz2 ببینیم و مفصل‌ها را با اسلایدرهای Qt حرکت بدهیم.

> **مهم:** این تمرین فقط نمایش سینماتیکی در RViz2 است؛ Gazebo، فیزیک، `ros2_control` و موتور واقعی در آن دخالت ندارند.

---

## ۱. تفاوت فایل نمونه با ربات اصلی پروژه

در Workspace دو فایل URDF با هدف متفاوت داریم:

| فایل | هدف | مشخصات |
|---|---|---|
| `src/scara_description/urdf/scara_.urdf` | نمونه آموزشی | بازوهای تصویری حدود 300 و 250 میلی‌متر، چهار مفصل RRPR، بدون Collision و Inertial و بدون گریپر |
| `src/scara_description/urdf/scara.urdf` | مدل اصلی پروژه | مدل به‌روز پروژه با هندسه 400/350 میلی‌متر، گریپر و تنظیمات Gazebo/کنترلر |

**در این تمرین `scara.urdf` را تغییر نمی‌دهیم.** فایل نمونه جداگانه بارگذاری می‌شود تا به شبیه‌سازی اصلی Pick & Place آسیبی نرسد.

فایل فعلی `scara_state.launch.py` مسیر `scara.urdf` را به‌صورت مستقیم می‌خواند؛ بنابراین برای نمایش `scara_.urdf` از Launch اختصاصی همین راهنما استفاده می‌کنیم.

### محدودیت‌های فایل نمونه

- هر چهار مفصل حرکتی تعریف شده‌اند: `joint1`، `joint2`، `joint3` و `joint4`.
- `joint1`، `joint2` و `joint4` از نوع `revolute` هستند.
- `joint3` از نوع `prismatic` است.
- لینک‌ها فقط `visual` دارند؛ `collision` و `inertial` تعریف نشده‌اند.
- لینک `world` و مفصل ثابت اتصال به جهان تعریف نشده است؛ پس در RViz فریم ثابت را `base_link` می‌گذاریم.
- گریپر و مفصل‌های انگشتان در این فایل وجود ندارند.

این موارد مانع نمایش در RViz2 نیستند؛ اما برای شبیه‌سازی فیزیکی در Gazebo یا کنترل دینامیکی کافی نیستند.

---

## ۲. آماده‌سازی ترمینال و بررسی فایل

تمام پنجره‌های Gazebo و اجرای قبلی `robot_state_publisher` را با `Ctrl+C` ببند. این نمایش از Topicهای عمومی `/joint_states` و `/robot_description` استفاده می‌کند؛ بهتر است هم‌زمان مدل اصلی پروژه در همان ROS graph فعال نباشد.

### ترمینال ۱ — آماده‌سازی ROS 2

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash

source ~/scara_ws/install/setup.bash

echo $ROS_DISTRO
```

خروجی مورد انتظار:

```text
jazzy
```

اگر محیط مجازی Python فعال است و با اجرای ابزارهای ROS مشکل ایجاد می‌کند، از آن خارج شو:

```bash
deactivate
```

سپس دو دستور `source` بالا را دوباره اجرا کن.

### بررسی وجود فایل و اصلاح یک نکته XML

در فایل آپلودشده، یک خط خالی قبل از `<?xml version="1.0"?>` وجود داشت. طبق XML، اعلان نسخه باید در ابتدای سند باشد؛ پس ابتدا از فایل نسخه پشتیبان بگیر و خط خالی اول را حذف کن:

```bash
cd ~/scara_ws

ls -lh src/scara_description/urdf/scara_.urdf

check_urdf src/scara_description/urdf/scara_.urdf
```

فایل اصلاح‌شده فقط همان خط خالی ابتدای فایل را ندارد؛ هندسه و مفصل‌ها دست‌نخورده باقی مانده‌اند. نسخه اصلاح‌شده نیز جداگانه همراه این راهنما ارائه شده است.

`check_urdf` فایل XML را می‌خواند و ارتباط والد/فرزند لینک‌ها و مفصل‌ها را بررسی می‌کند. این دستور شبیه‌سازی یا کنترل مفصل انجام نمی‌دهد.

درخت مورد انتظار تقریباً چنین است:

```text
base_link
└── link1
    └── link2
        └── slider_link
            └── tool_link
```

برای مرور قسمت‌های مهم فایل:

```bash
grep -nE '<robot|<link|<joint|<origin|<axis|<limit|<visual|<geometry|<collision|<inertial>' \
  src/scara_description/urdf/scara_.urdf
```

---

## ۳. نصب ابزارهای نمایش و اسلایدر Qt

ابتدا بررسی کن پکیج‌ها نصب هستند یا نه:

```bash
ros2 pkg list | grep -E \
'robot_state_publisher|joint_state_publisher_gui|rviz2'
```

اگر هرکدام وجود نداشت، نصب کن:

```bash
sudo apt update
sudo apt install \
  ros-jazzy-robot-state-publisher \
  ros-jazzy-joint-state-publisher-gui \
  ros-jazzy-rviz2
```

پکیج موردنظر برای اسلایدرها `joint_state_publisher_gui` است. این ابزار یک رابط گرافیکی مبتنی بر Qt باز می‌کند و مقدار مفصل‌ها را روی Topic به نام `/joint_states` منتشر می‌کند.

---

## ۴. ساخت Launch مخصوص فایل نمونه

Launch فعلی پروژه برای `scara.urdf` اصلی نوشته شده است. برای جلوگیری از اشتباه، یک Launch جداگانه می‌سازیم.

```bash
cd ~/scara_ws
nano src/scara_description/launch/scara_sample_view.launch.py
```

کد زیر را کامل داخل فایل قرار بده:

```python
from pathlib import Path

from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    urdf_file = (
        Path.home()
        / "scara_ws/src/scara_description/urdf/scara_.urdf"
    )

    if not urdf_file.is_file():
        raise FileNotFoundError(
            f"Sample URDF was not found: {urdf_file}"
        )

    robot_description = urdf_file.read_text(encoding="utf-8").lstrip()
    description_parameter = ParameterValue(
        robot_description,
        value_type=str,
    )

    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            name="scara_sample_robot_state_publisher",
            output="screen",
            parameters=[{
                "robot_description": description_parameter,
            }],
        ),
        Node(
            package="joint_state_publisher_gui",
            executable="joint_state_publisher_gui",
            name="scara_sample_joint_state_publisher_gui",
            output="screen",
            parameters=[{
                "robot_description": description_parameter,
            }],
        ),
    ])
```

ذخیره در nano: `Ctrl+O`، سپس Enter و خروج با `Ctrl+X`.

این Launch دو Node اجرا می‌کند:

1. `robot_state_publisher`: از URDF، تبدیل مختصات بین لینک‌ها را می‌سازد و روی `/tf` و `/tf_static` منتشر می‌کند.
2. `joint_state_publisher_gui`: پنجره اسلایدرها را باز می‌کند و مقادیر مفصل‌ها را روی `/joint_states` منتشر می‌کند.

چون Launch را مستقیماً از مسیر فایل اجرا می‌کنیم، برای این فایل جدید نیازی به `colcon build` نیست.

---

## ۵. اجرای مدل — ترمینال ۱

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_sample_view.launch.py
```

باید پنجره `Joint State Publisher GUI` باز شود و چهار اسلایدر ببینی.

### معنی اسلایدرها

| مفصل | نوع | محدوده در URDF | واحد |
|---|---|---:|---|
| `joint1` | Revolute | -3.14 تا +3.14 | رادیان |
| `joint2` | Revolute | -2.4 تا +2.4 | رادیان |
| `joint3` | Prismatic | 0 تا 0.08 | متر |
| `joint4` | Revolute | -3.14 تا +3.14 | رادیان |

- با حرکت اسلایدر `joint1` بازوی اول حول محور Z می‌چرخد.
- با حرکت اسلایدر `joint2` بازوی دوم حول محور Z می‌چرخد.
- با حرکت اسلایدر `joint3` مجموعه اسلایدر در راستای منفی Z جابه‌جا می‌شود.
- با حرکت اسلایدر `joint4` ابزار حول محور Z می‌چرخد.

**توجه:** اسلایدرها فقط مقدار Joint State را برای نمایش منتشر می‌کنند. آن‌ها فرمان موتور یا کنترلر Gazebo نیستند.

---

## ۶. اجرای RViz2 — ترمینال ۲

ترمینال جدید باز کن:

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

rviz2
```

در پنجره RViz2:

1. در پنل `Global Options` مقدار `Fixed Frame` را روی `base_link` قرار بده.
2. دکمه `Add` را بزن.
3. از تب `By display type`، گزینه `RobotModel` را انتخاب کن.
4. در تنظیمات RobotModel، منبع توضیحات ربات را روی Topic قرار بده و Topic را `/robot_description` انتخاب کن.
5. اگر گزینه QoS وجود داشت، Durability را روی `Transient Local` بگذار.
6. دوباره `Add` را بزن و `Grid` را اضافه کن.
7. با ابزارهای Orbit/Zoom زاویه دوربین را تنظیم کن.

حالا با حرکت اسلایدرها در پنجره Qt باید ربات در RViz حرکت کند.

---

## ۷. بررسی Topicها — ترمینال ۳

برای مشاهده Topicهای اصلی:

```bash
source /opt/ros/jazzy/setup.bash

ros2 topic list | grep -E \
'joint_states|robot_description|tf'
```

برای دیدن مقادیر مفصل‌ها:

```bash
ros2 topic echo /joint_states --once
```

اسلایدر یکی از مفصل‌ها را حرکت بده و دوباره دستور بالا را اجرا کن. مقدار `position` باید تغییر کند.

برای دیدن Nodeهای فعال:

```bash
ros2 node list
```

باید Nodeهای مربوط به `scara_sample_robot_state_publisher` و `scara_sample_joint_state_publisher_gui` را ببینی.

---

## ۸. استفاده از ابزارهای محاسباتی پروژه

در Workspace ابزار `check_reach.py` برای بررسی Reachability نقاط نمونه پروژه وجود دارد. اجرا:

```bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

PYTHONPATH="$PWD/src/scara_dh" \
  /usr/bin/python3 tools/check_reach.py
```

این برنامه نقاط XY تعریف‌شده برای Workcell اصلی را به مدل D-H می‌دهد و بررسی می‌کند آیا برای آن‌ها جواب IK معتبر وجود دارد یا خیر.

**نکته بسیار مهم:** پکیج `scara_dh` پروژه با طول بازوهای 400 و 350 میلی‌متر تنظیم شده است؛ اما فایل نمونه `scara_.urdf` طول‌های تصویری 300 و 250 میلی‌متر دارد. بنابراین خروجی `check_reach.py`، صحت Workspace فایل نمونه را ثابت نمی‌کند؛ این دستور را به‌عنوان نمایش ابزار محاسباتی مدل اصلی پروژه اجرا کن، نه تست هندسی فایل نمونه.

برای نمایش محاسبات FK و IK مدل اصلی نیز می‌توانی از منوی پروژه استفاده کنی:

```bash
ros2 run scara_dh menu_dh
```

در منو:
- گزینه 1: ورود مقادیر مفصل و محاسبه Forward Kinematics.
- گزینه 2: ورود Pose هدف و محاسبه Inverse Kinematics.
- گزینه 0: خروج.

این منو هم از پارامترهای D-H مدل 400/350 اصلی استفاده می‌کند، نه ابعاد فایل آموزشی 300/250.

همچنین `tools/validate_geometry.py` برای مقایسه هندسه URDF اصلی `scara.urdf` با زنجیره D-H اصلی طراحی شده است؛ آن را به‌عنوان تست اعتبار هندسی `scara_.urdf` اجرا نکن. برای فایل نمونه فعلاً `check_urdf`، بررسی بصری در RViz و کنترل دستی طول لینک‌ها مناسب‌اند.

---

## ۹. توضیح ساختار فایل URDF برای ارائه

### عنصر Robot

```xml
<robot name="scara_rrpr">
```

ریشه فایل است و نام مدل را مشخص می‌کند.

### Link

هر `link` یک عضو صلب ربات است. در این فایل لینک‌های زیر وجود دارند:

- `base_link`: پایه ربات.
- `link1`: بازوی اول.
- `link2`: بازوی دوم.
- `slider_link`: بخش کشویی عمودی.
- `tool_link`: فلنج و نشانگر ابزار.

### Visual و Geometry

`visual` شکل ظاهری لینک را تعریف می‌کند. برای مثال:

```xml
<geometry>
  <box size="0.30 0.06 0.04"/>
</geometry>
```

ابعاد جعبه به‌ترتیب X، Y و Z و بر حسب متر هستند؛ یعنی 300، 60 و 40 میلی‌متر. `origin` محل و جهت هندسه را نسبت به فریم همان لینک مشخص می‌کند.

### Joint

مفصل ارتباط حرکتی بین دو لینک را تعریف می‌کند:

- `parent`: لینک والد.
- `child`: لینک فرزند.
- `origin`: محل فریم مفصل نسبت به لینک والد؛ `xyz` بر حسب متر و `rpy` بر حسب رادیان است.
- `axis`: محور حرکت مفصل در فریم مفصل.
- `limit`: محدوده حرکت، نیرو/گشتاور و سرعت مجاز.

### انواع مفصل

- `revolute`: حرکت دورانی با محدوده زاویه‌ای.
- `prismatic`: حرکت خطی با محدوده جابه‌جایی.

نام `RRPR` نیز از همین ترتیب می‌آید: دو مفصل دورانی، یک مفصل کشویی و یک مفصل دورانی ابزار.

### بخش‌هایی که در این نمونه وجود ندارند

- `collision`: برای برخورد و محاسبات تماس.
- `inertial`: جرم و ممان اینرسی برای محاسبات دینامیکی.
- `ros2_control`: رابط فرمان و بازخورد سخت‌افزار/کنترلر.
- پلاگین Gazebo: اتصال مدل به شبیه‌ساز فیزیکی.

نبودن این موارد برای نمایش ظاهری در RViz اشکال ایجاد نمی‌کند، ولی این فایل را برای شبیه‌سازی فیزیکی کامل آماده نمی‌سازد.

---

## ۱۰. یک اصلاح هندسی اختیاری

در `link2` مرکز جعبه روی `x=0.12` قرار گرفته، درحالی‌که طول جعبه `0.25` متر و محل مفصل بعدی `x=0.25` است. اگر قصد این بوده که هندسه دقیقاً از محل مفصل دوم تا محل مفصل کشویی امتداد داشته باشد، مرکز مناسب جعبه `x=0.125` متر است.

این تغییر صرفاً برای هم‌راستایی Visual است و برای اجرای RViz ضروری نیست. قبل از تغییر، از فایل پشتیبان بگیر:

```bash
cd ~/scara_ws
cp src/scara_description/urdf/scara_.urdf \
   src/scara_description/urdf/scara_.urdf.bak
```

سپس فقط در صورت تأیید طراحی، مقدار `0.12` را در Origin مربوط به Visual لینک دوم به `0.125` تغییر بده. به بقیه Originها دست نزن.

---

## ۱۱. خطاهای رایج

### ربات در RViz دیده نمی‌شود

- `Fixed Frame` باید `base_link` باشد.
- RobotModel باید از Topic `/robot_description` استفاده کند.
- پنجره Launch باید باز بماند.
- مطمئن شو فایل `scara_.urdf` در مسیر مورد انتظار وجود دارد.

### اسلایدرها باز می‌شوند ولی ربات حرکت نمی‌کند

```bash
ros2 topic echo /joint_states --once
```

اگر داده‌ای وجود ندارد، خروجی ترمینال Launch را بررسی کن و مطمئن شو پکیج `joint_state_publisher_gui` نصب است.

### اسلایدرها یا مدل ربات با اجرای قبلی تداخل دارند

برنامه‌های این نمایش را با `Ctrl+C` متوقف کن. اگر Gazebo یا `robot_state_publisher` مدل اصلی هنوز فعال باشد، ممکن است Topicهای عمومی یکسان باعث تداخل شوند. این تمرین را جدا از اجرای Gazebo انجام بده.

### بررسی Nodeها و Topicها

```bash
ros2 node list
ros2 topic list
ros2 topic info /joint_states -v
ros2 topic info /robot_description -v
```

---

## ۱۲. ترتیب پیشنهادی برای نمایش آموزشی

- [ ] معرفی تفاوت `scara_.urdf` نمونه با `scara.urdf` اصلی.
- [ ] اجرای `check_urdf` و توضیح درخت Link/Joint.
- [ ] توضیح `visual`، `geometry`، `origin`، `axis` و `limit`.
- [ ] اجرای `check_reach.py` و توضیح اینکه این تست برای مدل D-H اصلی 400/350 است.
- [ ] اجرای Launch نمونه و باز کردن پنجره اسلایدر Qt.
- [ ] باز کردن RViz2 و تنظیم Fixed Frame روی `base_link`.
- [ ] حرکت جداگانه چهار اسلایدر و مشاهده تغییر شکل ربات.
- [ ] مشاهده `/joint_states` و توضیح ارتباط GUI، Robot State Publisher و RViz.
- [ ] توضیح محدودیت نبودن Collision، Inertial، Gripper و Gazebo plugin.

## ۱۳. جمع‌بندی ارتباط Nodeها

```text
scara_.urdf
    │
    ├── robot_state_publisher
    │       ▲
    │       │ /joint_states
    │       │
    │   joint_state_publisher_gui  (Qt sliders)
    │
    └── /robot_description
             │
             ▼
           RViz2  ◄──── /tf , /tf_static
```

در این نمایش، اسلایدرها مقدار مفصل را منتشر می‌کنند؛ `robot_state_publisher` با استفاده از URDF و Joint Stateها فریم لینک‌ها را محاسبه می‌کند؛ و RViz2 مدل و تبدیل فریم‌ها را نمایش می‌دهد.

**هیچ فرمانی به موتور یا Gazebo ارسال نمی‌شود.**
