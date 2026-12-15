# SCARA — مأموریت دو بردی Pick & Place و Sorting

**ROS 2:** Jazzy  
**Gazebo:** Harmonic / Sim 8  
**Workspace:** `~/scara_ws`  
**هدف:** `board_1` به سینی PASS و سپس `board_2` به سینی REJECT

این بسته فازهای یکپارچه ۵ تا ۷ را برای سناریوی دو بردی آماده می‌کند:

- تثبیت موقعیت قطعات و کالیبراسیون ارتفاع TCP/ابزار؛
- تعریف مسیر Approach، Pre-grasp، Lift، Transfer، Place و Retreat؛
- افزودن دو نمونه مستقل `DetachableJoint` برای دو برد؛
- اجرای خودکار مأموریت دو مرحله‌ای با یک فرمان Python.

> **اصطلاح فنی:** نام کل مأموریت `Pick & Place` یا `PCB Sorting` است. مرحله گرفتن قطعه `Grasping` نام دارد. در پیاده‌سازی فعلی، نگهداری قطعه با Fixed Joint در Gazebo شبیه‌سازی می‌شود؛ بنابراین این روش هنوز Grasping مبتنی بر نیروی اصطکاکی یا Force Control واقعی نیست.

---

## 1. تشخیص و اصلاح برخورد

در چیدمان جدید، سه برد روی صفحه ورودی در مختصات زیر قرار می‌گیرند:

| مدل | X (m) | Y (m) | ابعاد (mm) |
|---|---:|---:|---:|
| `board_1` | -0.470 | -0.300 | 100 × 160 × 20 |
| `board_2` | -0.470 | 0.000 | 100 × 160 × 20 |
| `board_3` | -0.470 | +0.300 | 100 × 160 × 20 |

ضلع 160 میلی‌متری در راستای Y است. فاصله مراکز بردهای مجاور 300 میلی‌متر است؛ بنابراین فاصله آزاد بین لبه‌های دو برد برابر است با:

`300 - 160 = 140 mm`

در نتیجه بردها روی یکدیگر هم‌پوشانی ندارند. فک‌های گریپر نیز در راستای Y حدود 60 میلی‌متر عرض دارند؛ فاصله آن‌ها از برد مجاور در موقعیت Pick کافی است.

صفحه Pick به اندازه 300 × 1000 میلی‌متر تنظیم می‌شود تا هر سه موقعیت را پوشش دهد.

### چرا مسیر حرکت هم اصلاح می‌شود؟

صرف جابه‌جایی بردها کافی نیست. در مأموریت جدید، هر جابه‌جایی افقی فقط در ارتفاع امن انجام می‌شود:

1. بالای برد در ارتفاع Travel قرار می‌گیریم.
2. فقط در راستای Z پایین می‌آییم.
3. Attach و بستن گریپر انجام می‌شود.
4. فقط در راستای Z بلند می‌شویم.
5. انتقال افقی به سینی در ارتفاع Travel انجام می‌شود.
6. پایین‌آمدن و آزادسازی در مقصد انجام می‌شود.

ارتفاع Travel برابر بیشترین ارتفاع مجاز ابزار در مدل فعلی است (`z = -0.060 m` نسبت به `base_link`). این ارتفاع، همراه با هندسه فعلی فک‌ها، فاصله عمودی مناسبی از سطح بردها ایجاد می‌کند. تست برخورد واقعی همچنان باید در Gazebo انجام شود.

---

## 2. مختصات TCP و ارتفاع‌ها

در مدل فعلی:

- مبدأ `base_link` در مرکز مفصل اول قرار دارد.
- ارتفاع `base_link` نسبت به جهان: `+0.200 m`.
- مبدأ `tool_link` همان نقطه هدف فعلی FK/IK است.
- مرکز مؤثر گرفتن برد، هم‌راستا با مرکز `tool_link` فرض شده است.

| مرحله | Z نسبت به `base_link` | Z جهانی ابزار | مقدار q3 |
|---|---:|---:|---:|
| Travel / بیشترین ارتفاع | -0.060 m | 0.140 m | 0.000 m |
| Approach | -0.090 m | 0.110 m | 0.030 m |
| Pre-grasp | -0.116 m | 0.084 m | 0.056 m |
| Place | -0.114 m | 0.086 m | 0.054 m |

برد ورودی مرکز Z برابر `0.024 m` دارد و ضخامت آن 20 میلی‌متر است؛ پس کف برد در `0.014 m` و سطح بالایی آن در `0.034 m` قرار دارد.

کف سینی در `0.012 m` است. در ارتفاع Place، برد متصل‌شده حدود 4 میلی‌متر بالاتر از کف سینی قرار می‌گیرد؛ پس از Detach روی کف می‌نشیند. این Drop کوتاه برای جلوگیری از تماس فک‌ها با کف سینی در نظر گرفته شده است.

**محدودیت:** این TCP یک کالیبراسیون هندسی اولیه بر اساس URDF فعلی است. اگر نوک فک یا مرکز تماس واقعی با `tool_link` هم‌راستا نباشد، باید آفست TCP با اندازه‌گیری مدل اصلاح شود.

---

## 3. مقصدها

| برد | مقصد | مختصات مرکز برد در مقصد (X,Y) |
|---|---|---|
| `board_1` | PASS / `tray_healthy` | (0.300, 0.240) m |
| `board_2` | REJECT / `tray_reject` | (0.300, -0.240) m |

سینی‌ها در مرکزهای `(0.430, +0.340)` و `(0.430, -0.340)` قرار می‌گیرند و کف هر سینی 520 × 550 میلی‌متر است. نقاط مقصد داخل محدوده داخلی سینی و دور از ریل‌ها انتخاب شده‌اند.

---

## 4. فایل‌های بسته

این ZIP شامل دو فایل اجرایی و این راهنماست:

```text
SCARA_DualPCB_Apply.py
SCARA_DualPCB_PickPlace.py
SCARA_DualPCB_Guide_FA.md
```

فایل `SCARA_DualPCB_Apply.py` فقط این دو فایل پروژه را تغییر می‌دهد:

```text
src/scara_workcell/worlds/scara_workcell.sdf
src/scara_description/urdf/scara.urdf
```

قبل از جایگزینی، از هر دو فایل Backup زمان‌دار می‌سازد. اجرای مجدد اسکریپت ساختار Pluginها را تکراری نمی‌کند.

---

## 5. نصب بسته در Workspace

فایل ZIP را در پوشه Downloads ذخیره کن و سپس اجرا کن:

```bash
cd ~/scara_ws
mkdir -p tools
unzip ~/Downloads/SCARA_DualPCB_PickPlace_Bundle.zip -d /tmp/scara_dual_pick_place

cp /tmp/scara_dual_pick_place/SCARA_DualPCB_Apply.py tools/
cp /tmp/scara_dual_pick_place/SCARA_DualPCB_PickPlace.py tools/
chmod +x tools/SCARA_DualPCB_Apply.py tools/SCARA_DualPCB_PickPlace.py
```

اگر نام یا مسیر فایل ZIP متفاوت است، فقط مسیر `unzip` را مطابق محل واقعی فایل تغییر بده.

---

## 6. اعمال تغییرات و اعتبارسنجی

ابتدا محیط ROS را فعال کن:

```bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
```

اسکریپت اصلاح چیدمان و Pluginها را اجرا کن:

```bash
python3 tools/SCARA_DualPCB_Apply.py
```

خروجی موفق باید شامل این موارد باشد:

```text
PASS: board_1 at (-0.470, -0.300), board_2 at (-0.470, 0.000), board_3 at (-0.470, 0.300).
PASS: all three boards are 100 x 160 x 20 mm, 180 g.
PASS: board-to-board free gap = 140 mm (board1/2), 140 mm (board2/3).
PASS: board_1 and board_2 each have an independent DetachableJoint topic set.
PASS: IK valid for all 8 mission endpoints.
```

برای بررسی بدون تغییر فایل‌ها:

```bash
python3 tools/SCARA_DualPCB_Apply.py --check
```

سپس URDF را بررسی و پکیج‌ها را Build کن:

```bash
check_urdf src/scara_description/urdf/scara.urdf

colcon build --symlink-install \
  --packages-select \
  scara_description \
  scara_dh \
  scara_kinematics \
  scara_workcell

source ~/scara_ws/install/setup.bash
```

---

## 7. راه‌اندازی Gazebo

Gazebo و ربات باید پس از تغییر URDF/SDF از نو اجرا شوند. از اجرای هم‌زمان World یا مدل تکراری خودداری کن.

ترمینال‌های راه‌اندازی فعلی Phase 3/4 را نگه دار، اما World و مدل قبلی را متوقف و از نو اجرا کن تا تغییرات SDF و URDF بارگذاری شوند.

در تمام ترمینال‌های Gazebo از Partition یکسان استفاده کن:

```bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

مدل باید با نام `scara_rrpr` و World با نام `scara_workcell` Spawn شود. Controllerهای زیر باید Active باشند:

```bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

انتظار:

```text
joint_state_broadcaster  active
scara_controller         active
gripper_controller       active
```

---

## 8. Dry-run قبل از حرکت

در ترمینال پنجم، بعد از Source کردن ROS و Workspace:

```bash
cd ~/scara_ws
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

python3 tools/SCARA_DualPCB_PickPlace.py --dry-run
```

این تست:

- مختصات واقعی بردها را از SDF می‌خواند؛
- وجود دو Plugin مستقل را در URDF بررسی می‌کند؛
- برای نقاط Pick، Place، Travel و Home از `ik_dh` واقعی پروژه استفاده می‌کند.

Dry-run برخورد فیزیکی را اثبات نمی‌کند؛ فقط هندسه پیکربندی‌شده و دسترسی IK نقاط انتهایی را بررسی می‌کند.

---

## 9. اجرای مأموریت کامل با یک فرمان

```bash
python3 tools/SCARA_DualPCB_PickPlace.py --duration 6
```

ترتیب خودکار:

### Preflight

1. خواندن `/joint_states`.
2. بررسی وضعیت هر دو Plugin.
3. آزاد کردن اتصال اولیه Gazebo برای `board_1` و `board_2`، اگر هنوز Attached باشند.
4. باز کردن گریپر.
5. رفتن به ارتفاع امن.

### مرحله اول — PASS

1. حرکت بالای `board_1` در `(-0.470, -0.300)`.
2. پایین‌آمدن به Approach و Pre-grasp.
3. Attach به `tool_link`.
4. بستن گریپر.
5. بلند کردن عمودی.
6. انتقال افقی در ارتفاع Travel.
7. پایین‌آمدن به محل `(0.300, 0.240)`.
8. باز کردن گریپر و Detach.
9. عقب‌نشینی عمودی.

### مرحله دوم — REJECT

همین توالی برای `board_2` در `(-0.470, 0.000)` اجرا می‌شود و برد در `(0.300, -0.240)` داخل سینی Reject قرار می‌گیرد.

### پایان

گریپر باز می‌ماند و بازو به Home بازمی‌گردد.

---

## 10. اجرای جداگانه هر مرحله

برای آزمایش کنترل‌شده می‌توان فقط یک برد را اجرا کرد:

```bash
# فقط برد سالم
python3 tools/SCARA_DualPCB_PickPlace.py --only board1 --duration 6

# فقط برد مردود
python3 tools/SCARA_DualPCB_PickPlace.py --only board2 --duration 6
```

هر بار اسکریپت وضعیت Startup را بررسی می‌کند و اتصال اولیه را آزاد می‌کند.

---

## 11. معیارهای PASS/FAIL

| آزمون | معیار موفقیت |
|---|---|
| فاصله بردها | حداقل 100 mm فاصله آزاد؛ در چیدمان فعلی 140 mm |
| IK نقاط | همه نقاط Pick/Place/Travel جواب معتبر داشته باشند |
| Startup | هر دو برد در وضعیت `detached` قرار گیرند |
| Grasp board_1 | فقط `board_1` به ابزار متصل شود |
| Place board_1 | `board_1` داخل `tray_healthy` رها شود |
| Grasp board_2 | فقط `board_2` به ابزار متصل شود |
| Place board_2 | `board_2` داخل `tray_reject` رها شود |
| مسیر افقی | تمام انتقال‌های افقی در ارتفاع Travel انجام شوند |
| پایان | هر دو Plugin در وضعیت `detached` و گریپر باز باشد |

---

## 12. عیب‌یابی

### خطا: Topic مربوط به board_1 پیدا نمی‌شود

```bash
gz topic -l | grep '/scara/board_1'
```

اگر Topicها وجود ندارند، احتمالاً URDF جدید Spawn نشده یا Plugin بارگذاری نشده است. World و Robot را Restart کن و لاگ Gazebo را بررسی کن.

### خطا: `board_1` یا `board_2` به `tool_link` متصل نمی‌شود

```bash
gz topic -l | grep '/scara/board_'
```

همچنین مطمئن شو ابزار در Pre-grasp قرار دارد، گریپر باز است و ابزار با خود برد تماس ناخواسته ندارد.

### خطا: کنترلر گریپر Active نیست

```bash
ros2 control list_controllers --controller-manager /controller_manager
ros2 topic info /gripper_controller/commands
```

### خطا: IK failed

```bash
python3 tools/SCARA_DualPCB_PickPlace.py --dry-run
```

سپس مقدارهای `JOINT_LIMITS` و طول بازوها در `scara_dh.py` را با URDF تطبیق بده. حد q3 در نسخه فعلی مورد استفاده این مأموریت باید حداقل 0.056 متر باشد.

### برخورد در مسیر

- بررسی کن هر دو برد در مختصات جدید باشند.
- اطمینان پیدا کن که نسخه جدید SDF و URDF واقعاً پس از Restart بارگذاری شده‌اند.
- هر حرکت افقی باید در `TRAVEL_Z=-0.060` انجام شود.
- اگر برخورد ادامه داشت، لاگ و ویدئوی همان حرکت را نگه دار؛ مقدار ارتفاع یا مختصات را بدون اندازه‌گیری تصادفی تغییر نده.

### قطع اجرای مأموریت در حالی که برد متصل است

اسکریپت عمداً در خطا به‌صورت خودکار Detach نمی‌کند تا بردی که در دست گریپر است سقوط نکند. وضعیت را بررسی کن:

```bash
gz topic -e -t /scara/board_1/state
gz topic -e -t /scara/board_2/state
```

سپس بر اساس برد متصل، بازو را در ارتفاع امن نگه دار و عملیات Release را کنترل‌شده انجام بده.

---

## 13. محدودیت‌های نسخه فعلی

1. اتصال قطعه با Fixed Joint انجام می‌شود؛ Force/Torque sensing وجود ندارد.
2. تشخیص PASS/FAIL از دوربین یا سنسور هنوز پیاده‌سازی نشده؛ در این مأموریت نتیجه دو برد از قبل مشخص است.
3. برنامه‌ریزی مسیر فعلاً بر اساس Waypointهای ارتفاع‌امن است، نه MoveIt 2 یا یک Collision Planner کامل.
4. Dry-run دسترسی IK را بررسی می‌کند، نه برخورد همه لینک‌ها در تمام نمونه‌های مسیر.
5. خطای واقعی TCP باید با اندازه‌گیری در Gazebo و در نهایت روی سخت‌افزار کالیبره شود.

این نسخه برای تکمیل سناریوی شبیه‌سازی دو بردی است. پس از تأیید آن، مرحله بعدی می‌تواند اضافه‌کردن Collision Monitoring، دوربین/طبقه‌بندی PASS-FAIL، مدیریت Slotهای پر و خالی، و یک Bringup واحد برای راه‌اندازی کل سیستم باشد.
