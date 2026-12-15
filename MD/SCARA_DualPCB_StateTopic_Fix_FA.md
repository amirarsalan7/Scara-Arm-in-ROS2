# راهنمای رفع خطای State در مأموریت SCARA Dual PCB Pick & Place

## 1. وضعیت لاگ و تشخیص خطا

در اجرای قبلی، برنامه تا این مرحله پیش رفته است:

```text
Initial measured joints: (0.0, 0.0, 0.0, 0.0)
Preflight: detach both boards from the automatic Gazebo startup joints...
ERROR: Timed out waiting for Gazebo state 'attached/detached'. Output:
```

معنی این خروجی:

- برنامه توانسته Joint Stateهای بازو را دریافت کند؛ بنابراین ارتباط ROS 2 با `/joint_states` برقرار بوده است.
- برنامه به مرحله Preflight مربوط به DetachableJoint رسیده است.
- خطا در انتظار پیام وضعیت `attached` یا `detached` رخ داده است.
- در این نسخه از برنامه، قبل از ارسال فرمان Detach، ابتدا منتظر پیام وضعیت فعلی می‌ماند. این منطق برای Gazebo Sim 8 اشتباه است.

## 2. علت فنی

در Gazebo Sim 8، سیستم `DetachableJoint` وضعیت را به‌صورت پیام دائمی یا Retained برای Subscriberهای بعدی بازپخش نمی‌کند.

کد منبع Gazebo Sim 8 نشان می‌دهد:

1. هنگام بارگذاری Plugin، `attachRequested` به‌صورت پیش‌فرض `true` است.
2. در اولین چرخه `PreUpdate`، Plugin اتصال را ایجاد می‌کند.
3. بعد از تغییر وضعیت، `PublishJointState()` پیام `attached` یا `detached` را روی `output_topic` منتشر می‌کند.
4. اگر Subscriber بعد از رخداد اولیه ساخته شود، پیام قبلی را دریافت نمی‌کند.

در نتیجه، کد قبلی که ابتدا منتظر وضعیت فعلی می‌ماند و بعد فرمان Detach می‌فرستد، ممکن است تا پایان Timeout منتظر بماند؛ چون هنوز هیچ فرمان جدیدی ارسال نکرده تا تغییر وضعیت تازه‌ای ایجاد شود.

## 3. اصلاح انجام‌شده در اسکریپت

در نسخه اصلاح‌شده `SCARA_DualPCB_PickPlace.py` ترتیب عملیات به این شکل است:

1. بررسی می‌کند Topicهای لازم وجود داشته باشند.
2. Subscriber وضعیت را اجرا می‌کند.
3. کمی فرصت می‌دهد Subscriber به Gazebo Transport متصل شود.
4. فرمان Attach یا Detach را منتشر می‌کند.
5. منتظر پیام جدید و مورد انتظار می‌ماند.
6. پس از دریافت پیام، مرحله بعدی مأموریت را اجرا می‌کند.

نکته: برنامه دیگر قبل از ارسال فرمان، منتظر خواندن وضعیت اولیه نمی‌ماند.

این روش بر این فرض استوار است که هر مأموریت از یک Gazebo World تازه و Robot Spawn تازه شروع می‌شود؛ در شروع تازه، Plugin طبق رفتار پیش‌فرض Gazebo Sim 8 ابتدا اتصال را برقرار می‌کند و Preflight آن را Detach می‌کند.

## 4. فایل اصلاح‌شده را جایگزین کن

فایل دانلودشده را در پوشه Downloads ذخیره کن و در ترمینال اجرا کن:

```bash
cd ~/scara_ws

cp ~/Downloads/SCARA_DualPCB_PickPlace.py \
   tools/SCARA_DualPCB_PickPlace.py

chmod +x tools/SCARA_DualPCB_PickPlace.py

python3 -m py_compile tools/SCARA_DualPCB_PickPlace.py
```

اگر دستور `py_compile` خروجی نداشت، Syntax پایتون معتبر است.

**برای این اصلاح Python نیازی به `colcon build` نیست.** فایل Python مستقیماً توسط `python3` اجرا می‌شود. Build قبلی چهار پکیج برای تغییرات URDF و Workspace کافی بوده است؛ اگر بعداً فایل URDF یا YAML تغییر کرد، باید طبق روال پروژه Build و سپس مدل در Gazebo مجدداً Spawn شود.

## 5. قبل از اجرای مأموریت

### 5.1 محیط ROS را با ترتیب صحیح آماده کن

در ترمینال اجرای مأموریت:

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

اگر از Virtual Environment استفاده می‌کنی، فعال‌سازی آن را پیش از Source کردن ROS انجام بده و مطمئن شو Python آن به پکیج‌های ROS 2 دسترسی دارد.

### 5.2 مطمئن شو Gazebo در حالت Play است

Plugin برای اعمال درخواست‌ها به چرخه شبیه‌سازی نیاز دارد. اگر World روی Pause باشد، پیام ممکن است منتشر شود ولی تغییر وضعیت در `PreUpdate` پردازش نشود.

در GUI، دکمه Play باید فعال باشد.

### 5.3 شش Topic باید وجود داشته باشند

```bash
gz topic -l | grep -E \
'^/scara/board_[12]/(attach|detach|state)$' | sort
```

خروجی مورد انتظار:

```text
/scara/board_1/attach
/scara/board_1/detach
/scara/board_1/state
/scara/board_2/attach
/scara/board_2/detach
/scara/board_2/state
```

اگر هر شش مورد را نمی‌بینی، مأموریت را اجرا نکن. ابتدا مطمئن شو مدل جدید `scara_rrpr` از URDF به‌روز شده Spawn شده است.

### 5.4 کنترلرها باید Active باشند

```bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

وضعیت مورد انتظار:

```text
joint_state_broadcaster  active
scara_controller         active
gripper_controller       active
```

## 6. اجرای آزمایشی

ابتدا Dry-run:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py --dry-run
```

Dry-run فقط IK، مختصات و تنظیمات فایل‌ها را بررسی می‌کند؛ برخورد فیزیکی را آزمایش نمی‌کند.

سپس برای تست واقعی، از یک World تازه استفاده کن و فقط برد اول را اجرا کن:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board1 --duration 6
```

ترتیب مورد انتظار:

1. بررسی شش Topic.
2. Detach اولیه `board_1`.
3. Detach اولیه `board_2`.
4. باز کردن گریپر.
5. حرکت به بالای `board_1`.
6. پایین‌آمدن عمودی.
7. Attach برد اول.
8. بستن گریپر.
9. Lift و انتقال در ارتفاع Travel.
10. پایین‌آمدن روی سینی PASS.
11. باز کردن گریپر و Detach.
12. Retreat و پایان مأموریت.

پس از موفقیت برد اول، برای آزمایش برد دوم و همچنین مأموریت کامل، World را از نو راه‌اندازی کن تا بردها به مختصات اولیه خود برگردند. اسکریپت را پس از یک مأموریت موفق روی همان World دوباره اجرا نکن؛ چون وضعیت بردها در همان World تغییر کرده است و State topic وضعیت قبلی را به Subscriber جدید بازپخش نمی‌کند.

برای برد دوم در World تازه:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py \
  --only board2 --duration 6
```

برای مأموریت کامل در World تازه:

```bash
python3 tools/SCARA_DualPCB_PickPlace.py --duration 6
```

## 7. اگر Timeout دوباره رخ داد

### حالت A: Topicهای State وجود ندارند

```bash
gz topic -l | grep '/scara/board_'
```

در این حالت مشکل احتمالاً Spawn یا بارگذاری Plugin است. لاگ سرور را بررسی کن:

```bash
grep -iE \
'DetachableJoint|Output topic|Attach topic|Detach topic|error|failed' \
~/scara-workcell-server.log | tail -n 100
```

### حالت B: Topic وجود دارد ولی پیام State دریافت نمی‌شود

1. مطمئن شو Gazebo روی Play است.
2. مطمئن شو `GZ_PARTITION=scara_test` در ترمینال Gazebo و ترمینال مأموریت یکسان است.
3. اگر World قبلاً مأموریتی را اجرا کرده یا Preflight بخشی از آن موفق شده، World را Restart و Robot را دوباره Spawn کن.
4. سپس اسکریپت اصلاح‌شده را اجرا کن.

### مشاهده دستی State

در یک ترمینال:

```bash
gz topic -e -t /scara/board_1/state
```

در ترمینال دیگر، فقط برای تست دستی و زمانی که ربات در حال حرکت نیست:

```bash
gz topic -t /scara/board_1/detach \
  -m gz.msgs.Empty -p " "
```

در صورت تغییر واقعی وضعیت باید پیام `data: "detached"` مشاهده شود.

## 8. نکته ایمنی

- اگر مأموریت در میانه حرکت متوقف شد، فرمان‌های Attach/Detach را کورکورانه تکرار نکن.
- اگر وضعیت قطعه نامشخص است، Robot را حرکت نده.
- برای شروع آزمایش جدید، World را Restart کن تا بردها و Pluginها به وضعیت اولیه برگردند.
- Attach در این پروژه با `DetachableJoint` یک اتصال ثابت شبیه‌سازی‌شده است؛ گریپر هنوز یک Grasp فیزیکی مبتنی بر نیروی اصطکاک و Force/Torque نیست.

## 9. چک‌لیست

- [ ] فایل اصلاح‌شده در `tools/SCARA_DualPCB_PickPlace.py` جایگزین شد.
- [ ] `py_compile` بدون خطا اجرا شد.
- [ ] Gazebo روی Play است.
- [ ] شش Topic مربوط به دو برد موجود است.
- [ ] سه کنترلر Active هستند.
- [ ] Dry-run موفق است.
- [ ] Preflight هر دو برد را Detach می‌کند.
- [ ] Board 1 در سینی PASS قرار می‌گیرد.
- [ ] Board 2 در سینی REJECT قرار می‌گیرد.
- [ ] مأموریت کامل دو برد بدون برخورد اجرا می‌شود.

---

**مستند فنی:** Gazebo Sim 8 DetachableJoint API و سورس `src/systems/detachable_joint/DetachableJoint.cc` در شاخه `gz-sim8`.
