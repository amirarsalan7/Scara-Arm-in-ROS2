# پروژه SCARA — فاز ۴: اتصال و جداسازی قطعه در Gazebo

**ROS 2:** Jazzy  
**Gazebo Sim:** Harmonic 8.15.0  
**Workspace:** `~/scara_ws`  
**قطعه هدف:** `board_2` (PCB نارنجی)

---

## ۱. نتیجه بررسی نسخه فعلی پروژه

در SDF فعلی، قطعه نارنجی این مشخصات را دارد:

| ویژگی | مقدار |
|---|---:|
| Model | `board_2` |
| Link | `pcb` |
| مرکز X | `-0.470 m` |
| مرکز Y | `0.000 m` |
| مرکز Z | `0.024 m` |
| اندازه X/Y/Z | `0.100 / 0.160 / 0.020 m` |
| جرم | `0.180 kg` |

این همان مختصات Pick موجود در برنامه قبلی است. بنابراین در این فاز `waypoints.py` را تغییر نمی‌دهیم.

گریپر نیز دو مفصل خطی `left_finger_joint` و `right_finger_joint` دارد. هر فک 15 میلی‌متر به سمت مرکز حرکت می‌کند و فاصله داخلی دو فک از 130 میلی‌متر به 100 میلی‌متر می‌رسد.

## ۲. معماری فاز ۴

در این فاز از سیستم رسمی Gazebo Sim با نام `DetachableJoint` استفاده می‌کنیم.

```text
scara_rrpr
  └── tool_link                 Parent Link
        |
        |  DetachableJoint
        |
        └── board_2::pcb        Child Model / Link
```

تنظیمات Plugin:

```xml
<plugin
  filename="gz-sim-detachable-joint-system"
  name="gz::sim::systems::DetachableJoint">
  <parent_link>tool_link</parent_link>
  <child_model>board_2</child_model>
  <child_link>pcb</child_link>
  <detach_topic>/scara/board_2/detach</detach_topic>
  <attach_topic>/scara/board_2/attach</attach_topic>
  <output_topic>/scara/board_2/state</output_topic>
</plugin>
```

اتصال یک Fixed Joint بین دو مدل ایجاد می‌کند. در نتیجه پس از Attach، قطعه با حرکت `tool_link` جابه‌جا می‌شود. این روش یک مدل ساده‌شده برای نگه داشتن قطعه است؛ در این فاز اصطکاک، نیروی گرفتن و تشخیص واقعی تماس را شبیه‌سازی نمی‌کنیم.

## ۳. نصب Plugin سازگار با Gazebo 8

دستور `find -iname '*detachable*'` برای پیدا کردن این Plugin مناسب نیست؛ نام کتابخانه حاوی نام همه سیستم‌های داخلی نیست. افزونه در بسته `libgz-sim8-plugins` قرار دارد.

ابتدا مخزن رسمی OSRF را اضافه کن:

```bash
sudo apt update
sudo apt install curl lsb-release gnupg

sudo curl https://packages.osrfoundation.org/gazebo.gpg \
  --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) \
signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] \
https://packages.osrfoundation.org/gazebo/ubuntu-stable \
$(lsb_release -cs) main" \
| sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null

sudo apt update
```

نسخه نصب‌شده و نسخه‌های قابل نصب را بررسی کن:

```bash
dpkg-query -W -f='${Package} ${Version}\n' libgz-sim8 2>/dev/null

apt-cache madison libgz-sim8-plugins
```

**مهم:** نسخه `libgz-sim8-plugins` باید با نسخه نصب‌شده `libgz-sim8` هماهنگ باشد. اگر نسخه دقیق یکسان در خروجی `apt-cache madison` وجود دارد، همان را نصب کن:

```bash
SIM_VERSION="$(dpkg-query -W -f='${Version}' libgz-sim8)"

echo "Gazebo Sim package version: ${SIM_VERSION}"

apt-cache madison libgz-sim8-plugins
```

اگر همان نسخه در فهرست موجود بود:

```bash
sudo apt install "libgz-sim8-plugins=${SIM_VERSION}"
```

اگر نسخه یکسان موجود نبود، نسخه دیگری را به‌صورت تصادفی نصب نکن؛ خروجی دو دستور بالا را بررسی کن.

تأیید نصب:

```bash
dpkg-query -W \
  -f='${Package} ${Version}\n' \
  libgz-sim8 libgz-sim8-plugins

ldconfig -p | grep libgz-sim8-plugins
```

## ۴. اعمال تغییرات URDF

دو فایل زیر را در پوشه `tools` قرار بده:

```text
tools/
├── SCARA_Phase4_Apply.py
└── SCARA_Phase4_Control.py
```

سپس:

```bash
cd ~/scara_ws

chmod +x tools/SCARA_Phase4_Apply.py
chmod +x tools/SCARA_Phase4_Control.py

python3 tools/SCARA_Phase4_Apply.py
```

اسکریپت Apply این موارد را بررسی می‌کند:

- وجود `tool_link`
- وجود هر دو Finger Link و Joint
- وجود تنظیمات Phase 3 در YAML
- وجود مدل `board_2` و Link به نام `pcb`
- موقعیت و ابعاد PCB نارنجی
- صحت XML فایل URDF

سپس Plugin را به URDF اضافه می‌کند.

**فقط فایل `scara.urdf` تغییر می‌کند.**

قبل از تغییر، نسخه پشتیبان ساخته می‌شود:

```text
scara.urdf.phase4.bak
```

فایل SDF و YAML و کدهای D-H تغییر نمی‌کنند.

## ۵. Build

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash

colcon build --symlink-install \
  --packages-select scara_description

source ~/scara_ws/install/setup.bash
```

بررسی Plugin:

```bash
grep -nE \
'DetachableJoint|board_2|attach_topic|detach_topic|output_topic' \
src/scara_description/urdf/scara.urdf
```

## ۶. اجرای Gazebo

ابتدا Robot State Publisher و سرور Workcell را مطابق روال Phase 3 اجرا کن. پیش از Spawn ربات، یک ترمینال Status هم باز می‌کنیم تا اولین پیام اتصال Plugin را از دست ندهیم.

### ترمینال ۱ — Robot State Publisher

```bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

### ترمینال ۲ — Gazebo Workcell

```bash
source /opt/ros/jazzy/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

bash ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

### ترمینال ۳ — مانیتور وضعیت (قبل از Spawn)

این ترمینال را پیش از Spawn ربات اجرا کن تا اولین پیام `attached` را دریافت کند:

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

python3 tools/SCARA_Phase4_Control.py status
```

### ترمینال ۴ — Spawn ربات

حالا ربات را Spawn کن:

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

ros2 run ros_gz_sim create -world scara_workcell -file ~/scara_ws/src/scara_description/urdf/scara.urdf -name scara_rrpr -x 0 -y 0 -z 0
```

کنترلرهای Phase 3 را طبق راهنمای قبلی فعال کن. هر سه کنترلر باید Active باشند:

```bash
ros2 control list_controllers \\
  --controller-manager /controller_manager
```

انتظار داریم:

```text
joint_state_broadcaster  active
scara_controller         active
gripper_controller       active
```

## ۷. نکته بسیار مهم: اتصال اولیه Plugin

در Gazebo Sim 8، `DetachableJoint` در زمان شروع به‌صورت پیش‌فرض درخواست اتصال می‌دهد. بنابراین پس از Spawn، قطعه ابتدا به `tool_link` متصل می‌شود.

این اتصال اولیه را باید قبل از حرکت بازو آزاد کنیم.

**نکته:** پیام وضعیت اولیه Retained نیست. بنابراین Status را قبل از Spawn ربات اجرا کن تا پیام اولیه `attached` را از دست ندهی.

در ترمینال ۳ که پیش از Spawn باز کرده‌ای، باید ابتدا این وضعیت ظاهر شود:

```text
data: "attached"
```

### ترمینال ۵ — آزاد کردن اتصال اولیه

پس از مشاهده `attached`، در ترمینال جدید اجرا کن:

```bash
cd ~/scara_ws

source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

python3 tools/SCARA_Phase4_Control.py startup-detach
```

اسکریپت برای جلوگیری از Race Condition از تو تأیید می‌گیرد. فقط وقتی ترمینال Status پیام `attached` را نشان داده، Enter بزن.

باید سپس این وضعیت را ببینی:

```text
data: "detached"
```

این فرمان را فقط یک بار پس از Spawn و قبل از حرکت بازو اجرا کن.

## ۸. تست Attach و Detach

اسکریپت کنترل، حرکت و اتصال را به مراحل مستقل تقسیم کرده است تا بتوانیم نتیجه هر مرحله را بررسی کنیم.

### مرحله A — رفتن به Pre-grasp

```bash
python3 tools/SCARA_Phase4_Control.py pregrasp
```

این فرمان:
1. گریپر را باز می‌کند.
2. موقعیت فعلی مفصل‌ها را می‌خواند.
3. IK هدف را محاسبه می‌کند.
4. بازو را به مرکز `board_2` می‌برد.

هدف D-H:

```text
x   = -0.470 m
y   =  0.000 m
z   = -0.116 m   (relative to base_link)
yaw =  0.000 rad
q3  =  0.056 m
```

در این وضعیت، ارتفاع جهانی `tool_link` برابر 0.084 متر است. با توجه به هندسه فک‌ها، ارتفاع فک‌ها با ضخامت PCB هم‌پوشانی دارد و در حالت باز، فاصله افقی کافی برای قرار گرفتن قطعه بین فک‌ها وجود دارد.

### مرحله B — Attach

```bash
python3 tools/SCARA_Phase4_Control.py attach
```

این فرمان پیش از ارسال Attach بررسی می‌کند:

- بازو واقعاً در محدوده Pre-grasp قرار داشته باشد.
- گریپر باز باشد.

سپس یک پیام `gz.msgs.Empty` به Topic اتصال ارسال می‌کند.

خروجی مورد انتظار در ترمینال Status:

```text
attached
```

### مرحله C — بستن گریپر

```bash
python3 tools/SCARA_Phase4_Control.py close
```

مقادیر هدف:

```text
left_finger_joint  = 0.015 m
right_finger_joint = 0.015 m
```

### مرحله D — بلند کردن قطعه

```bash
python3 tools/SCARA_Phase4_Control.py lift
```

این فرمان ارتفاع ابزار را 40 میلی‌متر افزایش می‌دهد.

در Gazebo باید `board_2` همراه ابزار حرکت کند.

### مرحله E — آزاد کردن قطعه

```bash
python3 tools/SCARA_Phase4_Control.py release
```

این فرمان:
1. ابتدا گریپر را کاملاً باز می‌کند.
2. منتظر رسیدن فک‌ها به وضعیت باز می‌ماند.
3. سپس فرمان Detach را ارسال می‌کند.

وضعیت مورد انتظار:

```text
detached
```

قطعه باید از ابزار جدا شود و تحت اثر گرانش سقوط کند.

## ۹. چرا قبل از Attach و Detach باید تماس را حذف کنیم؟

محدودیت مهم Plugin رسمی این است که Reattach در زمان تماس بین مدل والد و فرزند پشتیبانی نمی‌شود.

به همین دلیل:

- هنگام Attach فک‌ها باید باز باشند.
- ابزار نباید با PCB تماس داشته باشد.
- هنگام Release ابتدا فک‌ها را باز می‌کنیم.
- پس از قطع تماس، Detach را ارسال می‌کنیم.

در این فاز Fixed Joint وظیفه نگهداری قطعه را دارد؛ قرار نیست اصطکاک فک‌ها وزن قطعه را تحمل کند.

## ۱۰. فرمان‌های مستقیم Gazebo

اگر بخواهی بدون Python فرمان بدهی:

### Attach

```bash
gz topic \
  -t /scara/board_2/attach \
  -m gz.msgs.Empty \
  -p " "
```

### Detach

```bash
gz topic \
  -t /scara/board_2/detach \
  -m gz.msgs.Empty \
  -p " "
```

### مشاهده وضعیت

```bash
gz topic -e -t /scara/board_2/state
```

پیام وضعیت از نوع `gz.msgs.StringMsg` است و مقدار آن یکی از این دو حالت خواهد بود:

```text
attached
detached
```

## ۱۱. رفع خطاهای رایج

### خطا: Failed to load system plugin

ابتدا:

```bash
dpkg-query -W libgz-sim8-plugins
ldconfig -p | grep libgz-sim8-plugins
```

سپس لاگ Gazebo را بررسی کن:

```bash
tail -n 100 ~/scara-workcell-server.log
```

### خطا: Child Model board_2 could not be found

بررسی کن:

```bash
gz model --list
```

باید مدل `board_2` و `scara_rrpr` وجود داشته باشند.

### خطا: Topic پیدا نمی‌شود

```bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

gz topic -l | grep board_2
```

مطمئن شو هر دو ترمینال Gazebo و کنترل، از یک `GZ_PARTITION` استفاده می‌کنند.

### قطعه Attach می‌شود ولی حرکت نمی‌کند

- ابتدا تأیید کن وضعیت `attached` منتشر شده باشد.
- بررسی کن Action Server کنترلر بازو فعال باشد.
- مقدار واقعی Jointها را در `/joint_states` مشاهده کن.

### قطعه پس از Release نمی‌افتد

بررسی کن:
- وضعیت Plugin برابر `detached` شده باشد.
- مدل PCB دارای Collision و Inertial باشد.
- مدل در حالت Static نباشد.

## ۱۲. معیار تأیید فاز ۴

| آزمون | نتیجه مورد انتظار |
|---|---|
| Plugin در Gazebo بارگذاری شود | PASS |
| Startup Detach | detached |
| Pre-grasp | ابزار در مرکز PCB |
| Attach | attached |
| Close | هر دو فک 15 mm حرکت کنند |
| Lift | PCB همراه ابزار 40 mm بالا برود |
| Release | detached |
| سقوط PCB | PCB از ابزار جدا شود |

**محدوده فاز ۴:** اتصال و جداسازی یک PCB به‌صورت Fixed Joint. تشخیص قطعه، کنترل نیروی گرفتن و انتقال به سینی در فازهای بعدی انجام می‌شود.
