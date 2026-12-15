# راهنمای عیب‌یابی ROS 2 و Gazebo --- پروژه SCARA

**محیط:** ROS 2 Jazzy، Gazebo Sim 8، Workspace: `~/scara_ws`\
**World:** `scara_workcell`

هدف این راهنما این است که قبل از Restart کردن کل سیستم، تشخیص بدهیم کدام
بخش فعال است و خطا دقیقاً کجاست.

------------------------------------------------------------------------

## ۱. روش استاندارد عیب‌یابی

هر وقت Gazebo باز نشد، ربات Spawn نشد یا کنترلر فعال نشد، این ترتیب را
دنبال کن:

1.  پردازش‌ها را بررسی کن.
2.  ارتباط ترمینال‌ها را بررسی کن.
3.  Nodeها، Topicها و Serviceها را بررسی کن.
4.  Log خطا را بخوان.
5.  فقط بخش خراب را اصلاح یا Restart کن.
6.  با یک دستور مشخص، رفع خطا را تأیید کن.

**باز بودن پنجره Gazebo به معنی فعال بودن Server یا World موردنظر
نیست.**

## ۲. تفاوت Gazebo Server و GUI

-   **Server:** World، فیزیک، زمان شبیه‌سازی، مدل‌ها، مفصل‌ها و Collisionها
    را مدیریت می‌کند.
-   **GUI:** پنجره گرافیکی برای مشاهده و تعامل با شبیه‌سازی است.
-   **ROS 2 و ros_gz:** ارتباط ROS و Gazebo را برقرار می‌کنند.
-   **ros2_control:** کنترلرهای مفصل‌های ربات را مدیریت می‌کند.

در بعضی روش‌ها Server و GUI دو پردازش جدا هستند. بنابراین ممکن است GUI
باز باشد ولی Server یا World درست در دسترس نباشد.

اگر Gazebo از قبل باز است، پیش از اجرای دوباره `start_workcell.sh` بررسی
کن که Server و World فعال‌اند یا خیر. اجرای دوباره اسکریپت ممکن است
Server یا GUI دیگری اجرا کند یا با پردازش قبلی تداخل داشته باشد.

## ۳. مشاهده پردازش‌های فعال

### ۳.۱. پردازش‌های Gazebo

``` bash
pgrep -af 'gz sim'
```

این دستور پردازش‌هایی را نشان می‌دهد که فرمان اجرای آن‌ها شامل `gz sim`
است.

خروجی فرضی:

``` text
12540 gz sim -s -v 4 scara_workcell.sdf
12575 gz sim -g
```

در این مثال ممکن است پردازش اول Server و دومی GUI باشد. برای تشخیص،
فرمان کامل و آرگومان‌ها را بررسی کن؛ PIDها در سیستم تو متفاوت‌اند.

### ۳.۲. پردازش‌های ROS و Gazebo

``` bash
ps -eo pid,ppid,stat,etime,cmd | \
grep -E '[g]z sim|[r]obot_state_publisher|[c]ontroller_manager|[r]os2_control'
```

ستون‌ها: - `PID`: شناسه پردازش - `PPID`: پردازش والد - `STAT`: وضعیت
پردازش - `ETIME`: مدت اجرا - `CMD`: فرمان اجرا

نکته: `controller_manager` ممکن است داخل پردازش Gazebo و از طریق Plugin
اجرا شود؛ پس لزوماً پردازش مستقلی با این نام نمی‌بینی. برای آن از ROS Node
و Service استفاده کن.

### ۳.۳. نسخه Gazebo

``` bash
gz sim --version
```

این فقط نسخه نصب‌شده را نشان می‌دهد و فعال بودن Server را ثابت نمی‌کند.

## ۴. مشاهده Node، Topic، Service و Action در ROS 2

در ترمینال ROS:

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash
```

### Nodeها

``` bash
ros2 node list
```

ممکن است Nodeهایی مانند این‌ها دیده شوند:

``` text
/robot_state_publisher
/controller_manager
```

### Topicها

``` bash
ros2 topic list
ros2 topic info /joint_states
ros2 topic echo /joint_states --once
```

اگر `/joint_states` وجود ندارد یا Publisher ندارد، وضعیت
`joint_state_broadcaster`، Controller Manager و Hardware را بررسی کن.

### Serviceها

``` bash
ros2 service list
ros2 service list | grep controller_manager
```

### Actionها

``` bash
ros2 action list
ros2 action list | grep follow_joint_trajectory
```

## ۵. بررسی Server و World در Gazebo

### سرویس‌های World

``` bash
gz service -l | grep /world/scara_workcell
```

اگر سرویس‌هایی با پیشوند `/world/scara_workcell/` دیده شوند، World با این
نام در Gazebo Transport قابل مشاهده است.

اگر خروجی خالی بود، فوراً نتیجه نگیر Gazebo خاموش است؛ ابتدا Partition و
محیط ترمینال را بررسی کن.

### Topicهای World

``` bash
gz topic -l | grep /world/scara_workcell
```

### Log سرور

در اجرای قبلی پروژه از این مسیر استفاده شده است:

``` bash
ls -lh ~/scara-workcell-server.log
tail -n 80 ~/scara-workcell-server.log
```

برای مشاهده زنده:

``` bash
tail -f ~/scara-workcell-server.log
```

برای خروج `Ctrl+C` بزن. اگر فایل وجود نداشت، مسیر Log را از اسکریپت اجرا
بررسی کن.

## ۶. مهم‌ترین نکته ارتباطی: GZ_PARTITION

Gazebo Transport برای ارتباط Server، GUI و ابزارهای Gazebo از Partition
استفاده می‌کند.

در فرمان Spawn قبلی این متغیرها تنظیم شده بودند:

``` bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

اما اگر Server در ترمینال دیگری با Partition متفاوت اجرا شده باشد، ابزار
Spawn ممکن است Server را پیدا نکند.

### مشاهده مقدار متغیرها

در هر ترمینال اجرا کن:

``` bash
echo "GZ_PARTITION=${GZ_PARTITION:-default}"
echo "GZ_IP=${GZ_IP:-not-set}"
```

مقادیر را در ترمینال Server، GUI و Spawn مقایسه کن.

### تنظیم یکسان

برای اجرای بعدی، در ترمینال‌هایی که Server، GUI یا ابزارهای Gazebo را
اجرا می‌کنند، پیش از اجرا تنظیم کن:

``` bash
export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1
```

در ترمینال Spawn نیز دقیقاً همین تنظیمات را اعمال کن.

**مهم:** `export` در یک ترمینال، محیط ترمینال‌های دیگر را تغییر نمی‌دهد.
باید در هر ترمینال جداگانه تنظیم شود یا اسکریپت آن را برای پردازش‌های
فرزند تنظیم کند.

### بررسی اسکریپت Workcell

``` bash
sed -n '1,240p' \
  ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh
```

دنبال `GZ_PARTITION`، `GZ_IP` و `gz sim` بگرد. اگر اسکریپت خودش
Partition را تنظیم می‌کند، مقدار آن باید با ترمینال Spawn یکسان باشد.

## ۷. بررسی ROS_DOMAIN_ID

ROS 2 برای کشف Nodeها از Domain استفاده می‌کند. اگر ترمینال‌ها Domain
متفاوت داشته باشند، ممکن است Nodeهای یکدیگر را نبینند.

در همه ترمینال‌های ROS:

``` bash
echo "ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}"
```

اگر پروژه تنظیم خاصی ندارد، مقدار پیش‌فرض ۰ را در همه ترمینال‌ها یکسان نگه
دار:

``` bash
export ROS_DOMAIN_ID=0
```

این متغیر را پیش از اجرای Nodeهای ROS تنظیم کن.

## ۸. اگر Gazebo از قبل باز است، چه کار کنیم؟

ابتدا اجرا کن:

``` bash
pgrep -af 'gz sim'
gz service -l | grep /world/scara_workcell
gz topic -l | grep /world/scara_workcell
```

### حالت A: Server و World فعال‌اند

-   دوباره `start_workcell.sh` را اجرا نکن.
-   پنجره Gazebo موجود را نگه دار.
-   در Entity Tree بررسی کن ربات قبلاً Spawn شده است یا نه.
-   اگر ربات وجود ندارد، فقط مرحله Spawn را انجام بده.

### حالت B: GUI باز است ولی World دیده نمی‌شود

-   Partition ترمینال GUI را بررسی کن.
-   بررسی کن Server فعال است یا نه.
-   Log سرور را بخوان.
-   اگر Server خاموش است، آن را با اسکریپت Workcell اجرا کن.

### حالت C: Server فعال است ولی Spawn انجام نمی‌شود

این موارد را بررسی کن: 1. Partition ترمینال Server و Spawn یکسان باشد.
2. نام World دقیقاً `scara_workcell` باشد. 3. سرویس‌های World در دسترس
باشند. 4. مسیر URDF درست باشد. 5. مدل هم‌نام از قبل در World وجود نداشته
باشد.

بررسی مسیر URDF:

``` bash
test -f ~/scara_ws/src/scara_description/urdf/scara.urdf \
  && echo "URDF exists" \
  || echo "URDF NOT FOUND"
```

### حالت D: چند Server یا GUI اجرا شده‌اند

ابتدا PIDها را فهرست کن و فقط پردازش اضافی را به‌صورت کنترل‌شده متوقف کن.

## ۹. توقف صحیح Server و GUI

روش ترجیحی: 1. به ترمینالی برو که Server را اجرا کرده است. 2. `Ctrl+C`
بزن. 3. اگر GUI جداگانه اجرا شده، آن را هم ببند. 4. پردازش‌ها را بررسی
کن:

``` bash
pgrep -af 'gz sim'
```

اگر پردازشی از ترمینال جدا شده و باقی مانده بود، PID واقعی آن را از
خروجی بگیر:

``` bash
kill -INT <PID>
```

سپس:

``` bash
ps -p <PID> -o pid,stat,cmd
```

اگر هنوز باقی مانده بود:

``` bash
kill -TERM <PID>
```

از `kill -9` یا `pkill -f gz` به‌عنوان اولین راه‌حل استفاده نکن؛ ممکن است
پردازش‌های دیگری را هم ناخواسته متوقف کند.

## ۱۰. اجرای مجدد Workcell همراه گزارش خطا

این مرحله را فقط پس از متوقف کردن Server قبلی یا اطمینان از نبود Server
تکراری انجام بده.

``` bash
source /opt/ros/jazzy/setup.bash

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

bash -x ~/scara_ws/src/scara_workcell/scripts/start_workcell.sh \
  2>&1 | tee ~/start_workcell_debug.log
```

معنی اجزای دستور: - `bash -x`: فرمان‌های داخل اسکریپت را هنگام اجرا نمایش
می‌دهد. - `2>&1`: خروجی خطا را به خروجی معمولی هدایت می‌کند. - `tee`:
خروجی را روی صفحه نشان می‌دهد و در فایل ذخیره می‌کند.

برای خواندن آخرین خطوط:

``` bash
tail -n 100 ~/start_workcell_debug.log
```

این کار نشان می‌دهد اسکریپت در کدام فرمان متوقف شده است.

## ۱۱. اجرای Robot State Publisher بدون اجرای تکراری

ابتدا بررسی کن:

``` bash
ros2 node list | grep robot_state_publisher
```

اگر وجود دارد، Launch جدید را دوباره اجرا نکن.

اگر وجود ندارد:

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 launch \
  ~/scara_ws/src/scara_description/launch/scara_state.launch.py
```

## ۱۲. Spawn کردن ربات

ابتدا وجود URDF را بررسی کن:

``` bash
test -f ~/scara_ws/src/scara_description/urdf/scara.urdf \
  && echo "URDF exists"
```

سپس در ترمینال Spawn:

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

اگر مدل از قبل در World وجود دارد، پیش از Spawn دوباره Entity Tree را
بررسی کن. اجرای مکرر ممکن است مدل تکراری بسازد یا با نام موجود تداخل
پیدا کند.

## ۱۳. بررسی Controller Manager

### وجود Node

``` bash
ros2 node list | grep controller_manager
```

### وجود Service

``` bash
ros2 service list | grep controller_manager
```

### وضعیت کنترلرها

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

در وضعیت نهایی فاز ۳ انتظار داریم:

``` text
joint_state_broadcaster  active
scara_controller         active
gripper_controller       active
```

اگر Controller Manager وجود ندارد، Spawner را چند بار اجرا نکن. ابتدا
علت اجرا نشدن Plugin یا اتصال `gz_ros2_control` را در Log بررسی کن.

## ۱۴. بررسی Topicهای گریپر

``` bash
ros2 topic list | grep gripper
ros2 topic info /gripper_controller/commands
ros2 topic echo /joint_states --once
```

اگر فرمان ارسال می‌شود ولی فک‌ها حرکت نمی‌کنند، بررسی کن: -
`gripper_controller` در وضعیت `active` باشد. - نام هر دو Joint در YAML
دقیق باشد. - رابط Position در URDF و Hardware موجود باشد. - کنترلر دیگری
همان Command Interface را تصاحب نکرده باشد. - Topic فرمان Subscriber
داشته باشد.

## ۱۵. خطاهای رایج و اولین بررسی

  مشکل                                      اولین بررسی
  ----------------------------------------- -------------------------------------
  پنجره Gazebo باز نمی‌شود                   `pgrep -af 'gz sim'` و Log اسکریپت
  GUI باز است ولی World نیست                `gz service -l` و Partition
  Spawn تایم‌اوت می‌شود                       Partition، سرویس World و Log Server
  مدل نمایش داده نمی‌شود                     مسیر URDF و خروجی Spawn
  ربات تکراری ایجاد می‌شود                   Entity Tree و مدل‌های موجود
  Robot State Publisher دیده نمی‌شود         `ros2 node list`
  Controller Manager وجود ندارد             Nodeها، سرویس‌ها و Log Gazebo
  کنترلر Active نمی‌شود                      `ros2 control list_controllers`
  Topic گریپر وجود ندارد                    وضعیت `gripper_controller`
  `/joint_states` داده ندارد                `joint_state_broadcaster`
  Nodeها همدیگر را نمی‌بینند                 `ROS_DOMAIN_ID`
  Server و ابزار Spawn همدیگر را نمی‌بینند   `GZ_PARTITION` و `GZ_IP`

## ۱۶. تازه‌سازی ROS CLI

گاهی فهرست Nodeها در CLI با وضعیت واقعی هماهنگ نیست. در این حالت Daemon
مربوط به ROS CLI را تازه‌سازی کن:

``` bash
ros2 daemon stop
ros2 daemon start
ros2 node list
```

این کار پردازش Gazebo یا Nodeهای ربات را Restart نمی‌کند؛ فقط Daemon کشف
گراف ROS را تازه‌سازی می‌کند.

## ۱۷. بررسی سلامت کلی ROS 2

``` bash
ros2 doctor --report
```

این دستور اطلاعاتی درباره محیط ROS، شبکه و ارتباطات ارائه می‌دهد. خروجی
آن جایگزین Log اختصاصی Gazebo و Controller Manager نیست.

## ۱۸. ترتیب اجرای تمیز کل سیستم

برای اجرای کامل از ابتدا، ابتدا مطمئن شو Server و GUI قبلی را متوقف
کرده‌ای.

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

export GZ_PARTITION=scara_test
export GZ_IP=127.0.0.1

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

### ترمینال ۴ --- بررسی کنترلرها

``` bash
source /opt/ros/jazzy/setup.bash
source ~/scara_ws/install/setup.bash

ros2 control list_controllers \
  --controller-manager /controller_manager
```

اگر کنترلری از قبل Active است، دوباره Spawner آن را اجرا نکن.

## ۱۹. اطلاعات لازم برای گزارش خطا

وقتی مشکلی پیش آمد، این خروجی‌ها را جمع‌آوری کن:

### الف) پردازش‌ها

``` bash
pgrep -af 'gz sim'
```

### ب) Nodeهای ROS

``` bash
ros2 node list
```

### ج) سرویس‌های World

``` bash
gz service -l | grep /world/scara_workcell
```

### د) متغیرهای محیطی

``` bash
echo "GZ_PARTITION=${GZ_PARTITION:-default}"
echo "GZ_IP=${GZ_IP:-not-set}"
echo "ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}"
```

### هـ) وضعیت کنترلرها

``` bash
ros2 control list_controllers \
  --controller-manager /controller_manager
```

### و) Log سرور

``` bash
tail -n 80 ~/scara-workcell-server.log
```

اگر Log وجود ندارد، خروجی خطای ترمینالی را بفرست که اسکریپت را اجرا کرده
است.

همراه این اطلاعات توضیح بده: - انتظار داشتی چه اتفاقی بیفتد؟ - دقیقاً چه
اتفاقی افتاد؟ - کدام دستور را اجرا کردی؟ - آخرین خطای ترمینال چه بود؟

## ۲۰. چک‌لیست مهارت عیب‌یابی

-   [ ] تفاوت Gazebo Server و GUI را تشخیص می‌دهم.
-   [ ] پردازش‌های Gazebo را با `pgrep` می‌بینم.
-   [ ] Nodeهای فعال ROS را با `ros2 node list` می‌بینم.
-   [ ] Topicها و Serviceهای ROS را بررسی می‌کنم.
-   [ ] سرویس‌های World را در Gazebo پیدا می‌کنم.
-   [ ] تفاوت `GZ_PARTITION` و `ROS_DOMAIN_ID` را می‌دانم.
-   [ ] Log سرور را می‌خوانم.
-   [ ] پردازش را به شکل کنترل‌شده متوقف می‌کنم.
-   [ ] Controller Manager و کنترلرها را بررسی می‌کنم.
-   [ ] خطا را با اطلاعات کافی گزارش می‌کنم.

**اصل نهایی:** قبل از Restart کردن کل سیستم، پردازش‌ها، ارتباطات، Nodeها،
سرویس‌ها و Logها را بررسی کن. این روش از ایجاد چند Server یا چند مدل
تکراری جلوگیری می‌کند و زمان عیب‌یابی را کاهش می‌دهد.
