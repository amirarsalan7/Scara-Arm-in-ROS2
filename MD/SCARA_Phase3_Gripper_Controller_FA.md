# پروژه SCARA --- فاز ۳: کنترل گریپر دو فک موازی

**ROS 2:** Jazzy\
**Gazebo:** Gazebo Sim / Harmonic\
**Workspace:** `~/scara_ws`

> این راهنما فقط مربوط به کنترل گریپر است. برنامه‌ریزی دو Commit فازهای
> قبلی عمداً در این فایل قرار نگرفته است.

## ۱. هدف فاز ۳

در فاز ۲، دو فک متحرک و دو مفصل خطی در URDF ساخته شدند. در فاز ۳
می‌خواهیم از ROS 2 به این مفصل‌ها فرمان بدهیم.

در پایان این فاز باید بتوانیم: 1. کنترلر اختصاصی گریپر را در
`ros2_control` تعریف کنیم. 2. آن را در کنار کنترلر اصلی SCARA فعال کنیم.
3. هر دو فک را هم‌زمان باز کنیم. 4. هر دو فک را هم‌زمان ببندیم. 5. مقدار
واقعی مفصل‌ها را از `/joint_states` بررسی کنیم. 6. حرکت گریپر را مستقل از
حرکت چهار مفصل اصلی بازو آزمایش کنیم.

**خروجی این فاز:** یک کنترلر مستقل به نام `gripper_controller` که دو
مفصل `left_finger_joint` و `right_finger_joint` را کنترل می‌کند.

در این فاز هنوز Attach/Detach قطعه، تشخیص تماس، کنترل نیروی گرفتن یا
Pick & Place را پیاده‌سازی نمی‌کنیم.

## ۲. ساختار فعلی و معماری کنترل

چهار مفصل اصلی بازو همچنان زیر کنترلر `scara_controller` باقی می‌مانند:

``` text
scara_controller
 ├── joint1
 ├── joint2
 ├── joint3
 └── joint4
```

کنترلر جدید فقط دو مفصل گریپر را کنترل می‌کند:

``` text
gripper_controller
 ├── left_finger_joint
 └── right_finger_joint
```

نمای کلی:

``` text
                 controller_manager
                  /              \\
       scara_controller      gripper_controller
           |   |   |   |          |          |
        joint1 ... joint4   left_finger  right_finger
```

این جداسازی مهم است: فرمان باز و بسته شدن گریپر نباید مفصل‌های اصلی ربات
را تغییر دهد.

### چرا JointGroupPositionController؟

برای این پروژه از کنترلر زیر استفاده می‌کنیم:

``` text
position_controllers/JointGroupPositionController
```

این کنترلر برای گروهی از مفصل‌هایی که رابط فرمان `position` دارند طراحی
شده است. ورودی آن یک پیام `std_msgs/msg/Float64MultiArray` روی Topic به
نام `~/commands` است. در نتیجه می‌توانیم موقعیت هر دو فک را با یک پیام
ارسال کنیم.

مستند رسمی Jazzy:
https://control.ros.org/jazzy/doc/ros2_controllers/position_controllers/doc/userdoc.html

## ۳. معنی مقادیر باز و بسته

در URDF فاز ۲ برای هر دو مفصل این محدوده تعریف شده است:

``` xml
<limit lower="0.0" upper="0.015" effort="10" velocity="0.05"/>
```

محور مفصل چپ مثبت X و محور مفصل راست منفی X است. بنابراین مقدار مثبت
برای هر دو مفصل، فک‌ها را به سمت مرکز می‌برد.

  وضعیت       مقدار مفصل چپ   مقدار مفصل راست
  --------- --------------- -----------------
  باز               0.000 m           0.000 m
  نیمه‌باز          0.0075 m          0.0075 m
  بسته              0.015 m           0.015 m

-   `0.0` یعنی هر دو فک در بیرونی‌ترین موقعیت و گریپر باز است.
-   `0.015` یعنی هر فک ۱۵ میلی‌متر به سمت مرکز حرکت کرده است.
-   هرگز فرمانی خارج از بازه ۰ تا ۰٫۰۱۵ متر نفرست.

**نکته هندسی:** مقدار `0.015` انتهای کورس طراحی‌شده است. این مقدار
به‌تنهایی تضمین نمی‌کند که برد واقعی گرفته می‌شود. برای گرفتن قطعه، فاصله
نهایی دو فک باید با عرض واقعی قطعه در راستای حرکت فک‌ها هماهنگ باشد. در
این فاز ابتدا حرکت بدون قطعه را آزمایش می‌کنیم.

## ۴. بررسی پیش‌نیازها

``` bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
```

بررسی وجود کنترلر Position:

``` bash
ros2 pkg prefix position_controllers
```

اگر بسته پیدا نشد:

``` bash
sudo apt update
sudo apt install ros-jazzy-ros2-controllers
```

سپس:

``` bash
source /opt/ros/jazzy/setup.bash
ros2 pkg prefix position_controllers
```

بسته `gz_ros2_control` ارتباط بین Gazebo و `controller_manager` را
برقرار می‌کند. مستند رسمی:
https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html

## ۵. ویرایش فایل scara_controllers.yaml

فایل را باز کن:

``` bash
nano ~/scara_ws/src/scara_description/config/scara_controllers.yaml
```

در قسمت `controller_manager.ros__parameters` این قسمت را اضافه کن.
کنترلرهای موجود را حذف نکن:

``` yaml
    gripper_controller:
      type: position_controllers/JointGroupPositionController
```

در انتهای فایل، بعد از بخش `scara_controller` اضافه کن:

``` yaml
gripper_controller:
  ros__parameters:
    joints:
      - left_finger_joint
      - right_finger_joint
```

### ساختار نهایی فایل

فایل باید در مجموع این ساختار را داشته باشد:

``` yaml
controller_manager:
  ros__parameters:
    update_rate: 100
    use_sim_time: true

    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster

    scara_controller:
      type: joint_trajectory_controller/JointTrajectoryController

    gripper_controller:
      type: position_controllers/JointGroupPositionController


scara_controller:
  ros__parameters:
    joints:
      - joint1
      - joint2
      - joint3
      - joint4

    command_interfaces:
      - position

    state_interfaces:
      - position
      - velocity


gripper_controller:
  ros__parameters:
    joints:
      - left_finger_joint
      - right_finger_joint
```

ترتیب مفصل‌ها مهم است، چون ترتیب اعداد ارسالی در پیام فرمان نیز باید
مطابق همین فهرست باشد. برای کنترلر جدید نیازی نیست `command_interfaces`
را دستی اضافه کنی؛ این کنترلر از رابط Position استفاده می‌کند.

در Nano: - `Ctrl+O` برای ذخیره - `Enter` برای تأیید - `Ctrl+X` برای خروج

## ۶. چرا URDF را دوباره تغییر نمی‌دهیم؟

در فاز ۲ این دو مفصل قبلاً به بخش `ros2_control` اضافه شده‌اند:

``` xml
<joint name="left_finger_joint">
  <command_interface name="position"/>
  <state_interface name="position"/>
  <state_interface name="velocity"/>
</joint>

<joint name="right_finger_joint">
  <command_interface name="position"/>
  <state_interface name="position"/>
  <state_interface name="velocity"/>
</joint>
```

پس در فاز ۳ فقط YAML را به‌روزرسانی می‌کنیم. نام‌ها باید دقیقاً با URDF
مطابقت داشته باشند.

## ۷. بررسی فایل تنظیمات

بررسی نام مفصل‌ها در URDF:

``` bash
grep -nE 'left_finger_joint|right_finger_joint' \
  ~/scara_ws/src/scara_description/urdf/scara.urdf
```

بررسی تنظیمات کنترلر در YAML:

``` bash
grep -nE 'gripper_controller|left_finger_joint|right_finger_joint' \
  ~/scara_ws/src/scara_description/config/scara_controllers.yaml
```

اگر Python و PyYAML در محیط فعال هستند، Syntax YAML را بررسی کن:

``` bash
python3 -c "import yaml; yaml.safe_load(open('src/scara_description/config/scara_controllers.yaml')); print('YAML syntax: OK')"
```

## ۸. Build و آماده‌سازی اجرا

``` bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash

colcon build --symlink-install \
  --packages-select scara_description

source ~/scara_ws/install/setup.bash
```

در این پروژه مسیر YAML داخل Plugin به فایل داخل
`src/scara_description/config` اشاره می‌کند. بررسی کن همان فایل را ویرایش
کرده باشی:

``` bash
grep -n 'scara_controllers.yaml' \
  src/scara_description/urdf/scara.urdf
```

از آنجا که Gazebo تنظیمات کنترلر را هنگام ایجاد مدل می‌خواند، پس از تغییر
YAML باید Gazebo و مدل ربات قبلی را متوقف کنی و سیستم را از ابتدا اجرا
کنی.

## ۹. اجرای کل سیستم

برای اجرای کامل سه ترمینال لازم داریم.

### ترمینال ۱ --- Robot State Publisher

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

### ترمینال ۲ --- Gazebo Workcell

``` bash
source /opt/ros/jazzy/setup.bash

bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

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

اگر مدل ربات از قبل در World وجود داشته باشد، ابتدا باید مدل قبلی را حذف
یا World را از نو اجرا کنی تا دو مدل هم‌نام ایجاد نشوند.

## ۱۰. فعال‌سازی کنترلرها

ابتدا وضعیت کنترلرها را بررسی کن:

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

اگر `joint_state_broadcaster` هنوز فعال نشده است:

``` bash
ros2 run controller_manager spawner \
  joint_state_broadcaster \
  --controller-manager /controller_manager
```

اگر `scara_controller` هنوز فعال نشده است:

``` bash
ros2 run controller_manager spawner \
  scara_controller \
  --controller-manager /controller_manager
```

اکنون کنترلر گریپر را فعال کن:

``` bash
ros2 run controller_manager spawner \
  gripper_controller \
  --controller-manager /controller_manager
```

در نهایت:

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

خروجی مورد انتظار باید سه کنترلر فعال داشته باشد:

``` text
joint_state_broadcaster  active
scara_controller         active
gripper_controller       active
```

اگر کنترلری از قبل فعال است، دوباره Spawner آن را اجرا نکن.

## ۱۱. بررسی Hardware Interfaces

``` bash
ros2 control list_hardware_interfaces \
  --controller-manager /controller_manager
```

باید رابط‌های مربوط به دو فک دیده شوند:

``` text
command interfaces
  left_finger_joint/position
  right_finger_joint/position

state interfaces
  left_finger_joint/position
  left_finger_joint/velocity
  right_finger_joint/position
  right_finger_joint/velocity
```

بعد از فعال شدن کنترلر، رابط‌های Position مربوط به دو فک باید توسط
`gripper_controller` در اختیار گرفته شده باشند.

## ۱۲. فرمان باز شدن گریپر

در ترمینال جدید:

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
```

فرمان باز شدن:

``` bash
ros2 topic pub --once \
  /gripper_controller/commands \
  std_msgs/msg/Float64MultiArray \
  "{data: [0.0, 0.0]}"
```

مفهوم پیام:

``` text
data[0] = 0.0  → left_finger_joint
data[1] = 0.0  → right_finger_joint
```

هر دو فک به نقطه صفر خود بازمی‌گردند.

## ۱۳. فرمان بسته شدن گریپر

``` bash
ros2 topic pub --once \
  /gripper_controller/commands \
  std_msgs/msg/Float64MultiArray \
  "{data: [0.015, 0.015]}"
```

چون جهت محور مفصل‌ها مخالف یکدیگر تعریف شده، هر دو فک به سمت مرکز حرکت
می‌کنند.

### آزمایش حرکت نیمه‌باز

``` bash
ros2 topic pub --once \
  /gripper_controller/commands \
  std_msgs/msg/Float64MultiArray \
  "{data: [0.0075, 0.0075]}"
```

این فرمان هر فک را در نیمه کورس قرار می‌دهد.

## ۱۴. اسکریپت ساده Python برای فرمان دادن

برای اینکه مجبور نباشی هر بار پیام ROS را دستی بنویسی، از فایل همراه
`SCARA_Phase3_gripper_command.py` استفاده کن.

آن را در Workspace کپی کن:

``` bash
cd ~/scara_ws
mkdir -p tools

cp /path/to/SCARA_Phase3_gripper_command.py \
  tools/gripper_command.py

chmod +x tools/gripper_command.py
```

به‌جای `/path/to/` مسیر واقعی فایل دانلودشده را قرار بده.

Syntax را بررسی کن:

``` bash
python3 -m py_compile tools/gripper_command.py
```

فرمان‌ها:

``` bash
python3 tools/gripper_command.py open
python3 tools/gripper_command.py half
python3 tools/gripper_command.py close
```

فرمان با مقدار دلخواه:

``` bash
python3 tools/gripper_command.py half --position 0.005
```

این اسکریپت ابتدا منتظر اتصال Subscriber کنترلر می‌ماند و سپس یک پیام
برای هر دو مفصل ارسال می‌کند.

## ۱۵. مشاهده موقعیت واقعی فک‌ها

در یک ترمینال:

``` bash
ros2 topic echo /joint_states
```

در ترمینال دیگر فرمان باز یا بسته شدن را اجرا کن.

در پیام `JointState` باید نام این دو مفصل دیده شوند:

``` text
left_finger_joint
right_finger_joint
```

مقدار `position` آن‌ها را بررسی کن.

  فرمان     موقعیت هدف فک چپ   موقعیت هدف فک راست
  ------- ------------------ --------------------
  Open                 0.000                0.000
  Half                0.0075               0.0075
  Close                0.015                0.015

مقادیر بالا برحسب متر هستند. در شبیه‌سازی، به علت دینامیک و زمان رسیدن به
موقعیت هدف، ممکن است لازم باشد کمی صبر کنی تا مقدار واقعی به مقدار هدف
نزدیک شود.

## ۱۶. تست استقلال کنترلرها

### آزمایش اول: فقط گریپر

1.  بازو را ثابت نگه دار.
2.  فرمان `open` را ارسال کن.
3.  فرمان `close` را ارسال کن.
4.  حرکت دو فک را در Gazebo مشاهده کن.

### آزمایش دوم: فقط بازو

1.  گریپر را باز نگه دار.
2.  دمو قبلی بازو را اجرا کن:

``` bash
ros2 run scara_workcell task_demo --duration 5
```

3.  بررسی کن گریپر بدون فرمان جدید، وضعیت خودش را حفظ کند.

### آزمایش سوم: بازو و گریپر

1.  بازو را در وضعیت مناسب نگه دار.
2.  گریپر را باز کن.
3.  فرمان نیمه‌باز را اجرا کن.
4.  فرمان بسته را اجرا کن.
5.  بررسی کن که کنترلر اصلی بازو همچنان فعال باشد.

## ۱۷. رفع خطاهای رایج

### خطا: Controller type not found

اگر پیام مربوط به پیدا نشدن کنترلر
`position_controllers/JointGroupPositionController` را دیدی:

``` bash
sudo apt install ros-jazzy-ros2-controllers
source /opt/ros/jazzy/setup.bash
```

سپس Gazebo را از نو اجرا کن.

### خطا: Joint not found

``` bash
grep -nE 'left_finger_joint|right_finger_joint' \
  src/scara_description/urdf/scara.urdf
```

نام‌ها باید در بخش `<ros2_control>` و در بخش تعریف Jointهای URDF وجود
داشته باشند.

### خطا: Command interface already claimed

بررسی کن که مفصل‌های گریپر اشتباهاً به `scara_controller` اضافه نشده
باشند. `scara_controller` باید فقط چهار مفصل اصلی را داشته باشد.

### فرمان ارسال می‌شود ولی فک حرکت نمی‌کند

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager

ros2 topic info /gripper_controller/commands

ros2 control list_hardware_interfaces \
  --controller-manager /controller_manager
```

باید کنترلر Active باشد، Subscriber روی Topic وجود داشته باشد و رابط
Position دو فک در اختیار کنترلر باشد.

## ۱۸. چک‌لیست فاز ۳

### تنظیمات و کدنویسی

-   [x] انتخاب کنترلر مناسب برای دو مفصل خطی
-   [x] تعیین Topic فرمان
-   [x] تعیین مقادیر Open، Half و Close
-   [x] آماده‌سازی تنظیمات YAML
-   [x] آماده‌سازی اسکریپت فرمان Python

### اجرا و اعتبارسنجی

-   [ ] نصب یا تأیید وجود `position_controllers`
-   [ ] اضافه کردن `gripper_controller` به YAML
-   [ ] بررسی Syntax فایل YAML
-   [ ] اجرای مجدد Gazebo با تنظیمات جدید
-   [ ] فعال شدن `gripper_controller`
-   [ ] مشاهده رابط‌های Hardware دو فک
-   [ ] اجرای فرمان Open
-   [ ] اجرای فرمان Half
-   [ ] اجرای فرمان Close
-   [ ] بررسی `/joint_states`
-   [ ] تأیید کنترل مستقل گریپر و بازو

### فازهای بعدی

-   فاز ۴: Attach و Detach قطعه در Gazebo
-   فاز ۵: تنظیم TCP و ارتفاع تماس
-   فاز ۶: اجرای Pick & Place
-   فاز ۷: تست نهایی کل Workcell

## ۱۹. منابع فنی

1.  ROS 2 Jazzy --- Position Controllers\
    https://control.ros.org/jazzy/doc/ros2_controllers/position_controllers/doc/userdoc.html

2.  ROS 2 Jazzy --- Gazebo Sim Integration\
    https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html

3.  ROS 2 Jazzy --- Controller Manager\
    https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/userdoc.html

**معیار تأیید فاز ۳:** هر دو فک باید با فرمان‌های Open و Close در Gazebo
حرکت کنند، موقعیت آن‌ها در `/joint_states` قابل مشاهده باشد و کنترلر اصلی
SCARA بدون اختلال فعال بماند.
