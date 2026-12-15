# راهنمای اجرای کامل SCARA Dual PCB Pick & Place

این راهنما برای اجرای پروژه با ROS 2 Jazzy، Gazebo Sim 8، گریپر دو فک، دو Plugin از نوع `DetachableJoint` و کنترلرهای `ros2_control` نوشته شده است.


## 1. ترتیب اجرای کامل سیستم با ترمینال‌های جداگانه

تمام ترمینال‌ها باید از یک Gazebo Partition استفاده کنند:

```bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

اگر از Virtual Environment پروژه استفاده می‌کنی، در ترمینال‌هایی که Python پروژه را اجرا می‌کنند ابتدا آن را فعال کن:

```bash
source ~/scara_ws/.venv/bin/activate
```

سپس ROS را Source کن. ترتیب پیشنهادی:

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
```

### ترمینال ۱ — Robot State Publisher

این ترمینال مدل URDF را به ROS معرفی می‌کند و TFهای لینک‌های ربات را منتشر می‌کند.

```bash
source ~/scara_ws/.venv/bin/activate
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

این ترمینال را باز نگه دار.

### ترمینال ۲ — Gazebo Workcell

این اسکریپت ابتدا Gazebo Server را اجرا می‌کند، آماده‌شدن World را بررسی می‌کند و سپس GUI را باز می‌کند.

```bash
source /opt/ros/jazzy/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

صبر کن تا پیام زیر یا پیامی مشابه نمایش داده شود:

```text
Gazebo world ready. Opening GUI ...
```

در GUI مطمئن شو شبیه‌سازی روی **Play** است، نه Pause.

این ترمینال را باز نگه دار.

### ترمینال ۳ — Spawn ربات در World

این فرمان را فقط **یک بار** اجرا کن:

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

ros2 run ros_gz_sim create -world scara_workcell -file ~/scara_ws/src/scara_description/urdf/scara.urdf -name scara_rrpr -x 0 -y 0 -z 0
```

خروجی موفق:

```text
[INFO] [ros_gz_sim]: Entity creation successful.
```

اگر این فرمان را دوباره اجرا کنی، ممکن است مدل تکراری ایجاد شود یا چند Plugin/Controller با نام‌های مشابه وارد سیستم شوند. اگر Spawn نامشخص یا تکراری شد، به‌جای Spawn مجدد، World را کامل Restart کن.

### ترمینال ۴ — فعال‌کردن کنترلرها

این ترمینال را پس از Spawn موفق ربات باز کن.

```bash
source ~/scara_ws/.venv/bin/activate
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

ابتدا Joint State Broadcaster:

```bash
ros2 run controller_manager spawner \
  joint_state_broadcaster \
  --controller-manager /controller_manager
```

سپس کنترلر بازو:

```bash
ros2 run controller_manager spawner \
  scara_controller \
  --controller-manager /controller_manager
```

سپس کنترلر گریپر:

```bash
ros2 run controller_manager spawner \
  gripper_controller \
  --controller-manager /controller_manager
```

وضعیت نهایی را بررسی کن:

```bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

هر سه کنترلر باید `active` باشند:

```text
joint_state_broadcaster  ...  active
scara_controller         ...  active
gripper_controller       ...  active
```

### ترمینال ۵ — اجرای مأموریت Pick & Place

```bash
source ~/scara_ws/.venv/bin/activate
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

قبل از اجرای مأموریت، یک بار کنترل‌های بخش 4 را انجام بده. سپس یکی از روش‌های بخش 5 را اجرا کن.

### ترمینال ۶ — مانیتورینگ اختیاری

این ترمینال برای مشاهده وضعیت سیستم است و اجرای مأموریت را انجام نمی‌دهد.

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

مشاهده Joint Stateها:

```bash
ros2 topic echo /joint_states
```

مشاهده وضعیت Attach/Detach برد اول:

```bash
gz topic -e -t /scara/board_1/state
```

برای برد دوم، در یک ترمینال مانیتور دیگر:

```bash
gz topic -e -t /scara/board_2/state
```

این دو دستور را می‌توان قبل از اجرای مأموریت فعال کرد. چون State topic رویداد تغییر وضعیت را منتشر می‌کند، Subscriber جدید لزوماً وضعیت قبلی را دریافت نمی‌کند.

---

## 2. چک‌های قبل از حرکت

### 2.1 بررسی شش Topic مربوط به دو برد

```bash
gz topic -l | grep -E \
'^/scara/board_[12]/(attach|detach|state)$' | sort
```

باید هر شش مورد را ببینی:

```text
/scara/board_1/attach
/scara/board_1/detach
/scara/board_1/state
/scara/board_2/attach
/scara/board_2/detach
/scara/board_2/state
```

### 2.2 بررسی کنترلرها

```bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

### 2.3 بررسی Action بازو

```bash
ros2 action list | grep follow_joint_trajectory
```

باید Action مربوط به زیر دیده شود:

```text
/scara_controller/follow_joint_trajectory
```

### 2.4 بررسی Joint State

```bash
ros2 topic echo /joint_states --once
```

باید نام مفصل‌های زیر در خروجی وجود داشته باشد:

```text
joint1
joint2
joint3
joint4
left_finger_joint
right_finger_joint
```

### 2.5 بررسی Partition و World

در تمام ترمینال‌های مرتبط، مقدار Partition باید یکسان باشد:

```bash
echo "$GZ_PARTITION"
echo "$GZ_IP"
```

مقادیر مورد انتظار:

```text
scara_test
127.0.0.1
```

---

## 3. روش‌های اجرای مأموریت

### روش A — اجرای کامل و پشت‌سرهم هر دو برد (پیشنهادی)

برای این روش، World باید تازه راه‌اندازی شده باشد و ربات فقط یک بار Spawn شده باشد.

```bash
cd ~/scara_ws
python3 tools/SCARA_DualPCB_PickPlace.py --duration 6
```

ترتیب برنامه:

1. بررسی شش Topic مربوط به دو برد.
2. Detach اولیه `board_1`.
3. Detach اولیه `board_2`.
4. بازکردن گریپر و رفتن به ارتفاع امن.
5. گرفتن `board_1`.
6. انتقال `board_1` به سینی سالم `tray_healthy`.
7. بازکردن گریپر و Detach برد اول.
8. رفتن سراغ `board_2`.
9. گرفتن `board_2`.
10. انتقال `board_2` به سینی مردود `tray_reject`.
11. بازکردن گریپر و Detach برد دوم.
12. برگشت به HOME.

این روش Preflight را فقط یک بار در ابتدای مأموریت اجرا می‌کند.

### روش B — فقط برد اول

روی World تازه:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board1 --duration 6
```

برد اول باید در `tray_healthy` قرار بگیرد. Preflight هر دو برد را Detach می‌کند؛ بنابراین برد دوم نیز برای ادامه در همان World آزاد خواهد بود.

### روش C — فقط برد دوم در World تازه

روی World تازه:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board2 --duration 6
```

برد دوم باید در `tray_reject` قرار بگیرد.

### روش D — اجرای جداگانه، اما پشت‌سرهم در همان World

این دقیقاً برای حالتی است که می‌خواهی ابتدا برد اول و بعد برد دوم را با دو فرمان جدا اجرا کنی.

**مرحله اول: برد اول**

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board1 --duration 6
```

صبر کن تا برنامه پیام موفقیت قرارگیری برد اول را بدهد و به HOME برگردد.

**مرحله دوم: برد دوم، بدون Preflight تکراری**

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board2 --skip-preflight-detach --duration 6
```

در مرحله دوم، برنامه فرض می‌کند هر دو برد در همین World قبلاً Detach شده‌اند. این گزینه جلوی Timeout ناشی از درخواست Detach تکراری را می‌گیرد.

**محدودیت ایمنی:** اگر مأموریت اول وسط Attach/Detach متوقف شده یا نمی‌دانی برد به گریپر وصل است یا نه، این گزینه را استفاده نکن. ابتدا وضعیت را بررسی کن یا World را از نو راه‌اندازی کن.

### روش E — ادامه برد دوم پس از خطای قبلی Preflight

اگر اجرای قبلی Preflight هر دو برد را با موفقیت Detach کرده، اما قبل از Attach برد دوم در مرحله حرکت متوقف شده است، می‌توانی در همان World از این فرمان استفاده کنی:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board2 --skip-preflight-detach --duration 6
```

این فرمان را فقط وقتی اجرا کن که مطمئنی برد دوم Detached است و هیچ بردی به گریپر متصل نمانده است.

### نکته درباره اجرای مجدد

- اجرای کامل `--only all` را از World تازه شروع کن.
- اجرای جداگانه برد اول و سپس برد دوم را با روش D انجام بده.
- بعد از موفقیت یک مأموریت، اجرای دوباره همان فرمان با Preflight عادی ممکن است به دلیل Detached بودن بردها Timeout شود.
- پس از Reset یا Restart کامل World، از اجرای عادی بدون `--skip-preflight-detach` استفاده کن.

---

## 4. بررسی وضعیت Attach و Detach

### مانیتور وضعیت برد اول

```bash
gz topic -e -t /scara/board_1/state
```

### مانیتور وضعیت برد دوم

```bash
gz topic -e -t /scara/board_2/state
```

خروجی‌های مورد انتظار هنگام تغییر وضعیت:

```text
data: "attached"
```

یا:

```text
data: "detached"
```

### ارسال فرمان دستی فقط برای عیب‌یابی

هنگامی که ربات کاملاً متوقف است و مطمئنی قطعه‌ای در حال حمل نیست، می‌توانی فرمان دستی ارسال کنی.

Detach برد اول:

```bash
gz topic -t /scara/board_1/detach \
  -m gz.msgs.Empty -p " "
```

Attach برد اول:

```bash
gz topic -t /scara/board_1/attach \
  -m gz.msgs.Empty -p " "
```

Detach برد دوم:

```bash
gz topic -t /scara/board_2/detach \
  -m gz.msgs.Empty -p " "
```

Attach برد دوم:

```bash
gz topic -t /scara/board_2/attach \
  -m gz.msgs.Empty -p " "
```

فرمان Attach/Detach را صرفاً برای رفع Timeout پشت‌سرهم ارسال نکن؛ ابتدا باید معلوم باشد وضعیت فعلی قطعه چیست.

---

## 5. عیب‌یابی خطاهای رایج

### خطا: `No controllers are currently loaded!`

یعنی Controller Manager موجود است، اما کنترلرها هنوز Load نشده‌اند. دستورات بخش ترمینال ۴ را به‌ترتیب اجرا کن.

### خطا: `waiting for service /controller_manager/list_controllers`

احتمالاً ربات Spawn نشده، Plugin مربوط به `gz_ros2_control` بارگذاری نشده یا Partition/World درست نیست.

بررسی:

```bash
ros2 node list
ros2 service list | grep controller_manager
grep -iE 'gz_ros2_control|error|failed' \
  ~/scara-workcell-server.log | tail -n 80
```

### خطا: Topicهای Attach/Detach/State وجود ندارند

```bash
gz topic -l | grep '/scara/board_'
```

لاگ Plugin:

```bash
grep -iE \
'DetachableJoint|Attach topic|Detach topic|Output topic|error|failed' \
~/scara-workcell-server.log | tail -n 120
```

اگر Topicها وجود ندارند، مأموریت را اجرا نکن. ابتدا URDF به‌روز را بررسی و در صورت تغییر URDF، پکیج را Build کن و سپس ربات را در World تازه Spawn کن.

### خطا: `No 'detached' state transition was received`

این خطا می‌تواند به یکی از علت‌های زیر باشد:

- برد از قبل Detached است و پیام تغییر جدیدی منتشر نمی‌شود.
- World روی Pause است.
- Plugin فرمان را دریافت نمی‌کند.
- Partition ترمینال فرمان‌دهنده با Gazebo یکسان نیست.

اگر هر دو برد قبلاً در همین World Detach شده‌اند، برای ادامه یک‌بردی از `--skip-preflight-detach` استفاده کن. اگر وضعیت قطعه نامشخص است، World را Restart کن.

### خطا: `Measured FK missed ...`

در نسخه جدید، پیام خطا باید موارد زیر را نشان دهد:

- هدف کارتزین
- مفصل‌های اندازه‌گیری‌شده
- FK محاسبه‌شده
- خطای موقعیت و زاویه

اگر این خطا باقی ماند:

1. مقدار کامل خطا را ذخیره کن.
2. خروجی `ros2 topic echo /joint_states --once` را بگیر.
3. خروجی `ros2 control list_controllers` را بگیر.
4. بررسی کن Gazebo روی Play باشد.
5. تلورانس FK را افزایش نده و مرحله Attach را دستی رد نکن.

### خطا: `Trajectory action server unavailable`

```bash
ros2 action list | grep follow_joint_trajectory
ros2 control list_controllers --controller-manager /controller_manager
```

اگر Action موجود نیست، `scara_controller` باید Active شود.

### خطا: `--world: command not found` یا `--file: command not found`

این خطا معمولاً به‌خاطر شکستن اشتباه فرمان چندخطی و استفاده از `\` نادرست است. فرمان Spawn را همان‌طور که در ترمینال ۳ نوشته شده، به‌صورت یک خط اجرا کن.

---

## 6. بستن Gazebo و راه‌اندازی مجدد تمیز

### روش معمول و امن

1. اگر مأموریت در حال اجراست، در ترمینال ۵ `Ctrl+C` بزن.
2. در ترمینال ۲ که `start_workcell.sh` اجرا شده، `Ctrl+C` بزن. اسکریپت با Trap باید Server مربوط به خودش را ببندد.
3. در ترمینال ۱، `Ctrl+C` بزن تا Robot State Publisher بسته شود.
4. چند ثانیه صبر کن.

بررسی پردازش‌های باقی‌مانده:

```bash
pgrep -af 'gz sim'
pgrep -af 'robot_state_publisher'
```

اگر هنوز پردازش Gazebo باقی مانده، PID آن را از خروجی بالا بردار و به‌صورت مشخص ببند:

```bash
kill -INT <PID>
```

به‌جای `<PID>` شماره واقعی پردازش را قرار بده. اگر بعد از چند ثانیه بسته نشد، دوباره بررسی کن و فقط همان PID را با `kill -TERM` ببند.

از `kill -9` یا `pkill` عمومی برای همه پردازش‌ها استفاده نکن، مگر اینکه PID و دلیل توقف کاملاً مشخص باشد.

### راه‌اندازی مجدد

پس از بسته‌شدن World:

1. ترمینال ۱ را اجرا کن.
2. ترمینال ۲ را اجرا کن و منتظر آماده‌شدن World بمان.
3. ترمینال ۳ را فقط یک بار اجرا کن.
4. ترمینال ۴ را برای فعال‌کردن هر سه کنترلر اجرا کن.
5. ترمینال ۶ را در صورت نیاز برای مانیتورینگ باز کن.
6. مأموریت را از ترمینال ۵ اجرا کن.

Restart کامل World باعث می‌شود وضعیت اولیه بردها و Pluginها دوباره ساخته شود. صرفاً بستن GUI لزوماً به معنی Restart شدن Server نیست؛ مطمئن شو Server نیز متوقف شده است.

---

## 7. Build مجدد در صورت تغییر فایل‌های ربات یا محیط

اگر فقط فایل Python مأموریت را تغییر داده‌ای، Build لازم نیست.

اگر URDF، SDF یا YAML تغییر کرد:

```bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash

colcon build --symlink-install \
  --packages-select \
  scara_description \
  scara_dh \
  scara_kinematics \
  scara_workcell

source ~/scara_ws/install/setup.bash
```

بررسی URDF:

```bash
check_urdf src/scara_description/urdf/scara.urdf
```

بررسی Dry-run:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py --dry-run
```

پس از تغییر URDF یا SDF، World قبلی و Robot قبلی را ببند و مدل جدید را در World تازه Spawn کن.

---
