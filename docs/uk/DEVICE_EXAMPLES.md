# Приклади конфігурації пристроїв HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | 🇺🇦 Українська

---

У цьому посібнику наведено приклади налаштування через UI та YAML для кожного
типу пристроїв інтеграції HDL Buspro.

**Зміст:**
- [Формати конфігурації](#configuration-formats)
- [Підтвердження команд](#command-confirmation)
- [Пристрої реле](#relay-devices)
- [Пристрої димерів](#dimmer-devices)
- [Пристрої жалюзі](#cover-devices)
- [Вентилятори](#fan-devices)
- [Кліматичні пристрої](#climate-devices)
- [Сенсори](#sensor-devices)
- [Бінарні сенсори](#binary-sensor-devices)
- [Складний приклад із кількома пристроями](#complex-multi-device-example)
- [Поради та рекомендації](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Формати конфігурації

Спочатку додайте шлюз через UI (**Налаштування > Пристрої та служби > Додати
інтеграцію > HDL Buspro**). Після цього пристрої можна додати трьома способами:

- **UI** — **Налаштувати > Додати пристрій**. Рекомендовано для нових пристроїв.
- **YAML, орієнтований на пристрої** — запис `buspro: devices:` з `device_type` і
  `channels`. Він налаштовується так само, як пристрій, доданий через UI, з
  тими самими ID сутностей. Див. [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **Платформний YAML** (застарілий) — записи `light:`, `switch:`, `sensor:` … з
  `platform: buspro`, одна сутність на запис. Потрібен для параметрів
  [підтвердження команд](#command-confirmation).

Канал із порожньою назвою (UI), а також канал, якого немає в списку або який має
`enabled: false` (YAML, орієнтований на пристрої), створюється як вимкнена сутність.

ID сутностей пристроїв з UI та з YAML, орієнтованого на пристрої, мають вигляд
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, наприклад
`switch.hdl_buspro_relay_1_10_1`. Їх можна перейменувати в Home Assistant або
задати `object_id` для кожного каналу в YAML.

---

<a id="command-confirmation"></a>

## Підтвердження команд

Коли підтвердження увімкнено, дія чекає, доки пристрій не відповість на
команду. Якщо відповіді немає протягом `confirmation_timeout`, команда
надсилається знову, до `confirmation_retries` додаткових разів. Після цього дія
завершується помилкою, а сутність повертається до останнього стану, про який
повідомив пристрій. Без підтвердження (за замовчуванням) команда надсилається
один раз, і Home Assistant одразу показує новий стан. Що саме вважається
відповіддю, див. у [README](../../README.md#command-confirmation).

Параметри доступні для пристроїв платформного YAML `light`, `switch`, `cover`,
`fan` і `climate`.

### Для критичного реле

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Emergency Stop Relay"
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Для кількох критичних пристроїв

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Критичний - чекати підтвердження від димера
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Некритичний - за замовчуванням, без підтвердження
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Довше для механічних пристроїв
        confirmation_retries: 2

climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Параметри конфігурації

| Параметр | Тип | За замовчуванням | Діапазон | Призначення |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Увімкнути/вимкнути підтвердження |
| `confirmation_timeout` | float | `5.0` | 0.1-60 секунд | Очікування кожної відповіді |
| `confirmation_retries` | integer | `3` | 0-10 | Додаткові спроби після першої |

### Рекомендації за типом пристрою

| Тип пристрою | Тайм-аут | Повтори | Примітки |
|------------|---------|---------|-------|
| Реле/Перемикач | 5.0s | 3 | Швидкий електронний пристрій |
| Світильник/Димер | 5.0s | 3 | Швидкий електронний пристрій |
| Вентилятор | 5.0s | 3 | Швидкий електронний пристрій |
| Жалюзі/Штора | 10.0s | 2 | Механічний пристрій, повільніший |
| Кондиціонер | 5.0s | 3 | Електронний пристрій |
| Тепла підлога | 5.0s | 3 | Зчитує стан перед кожною зміною |

---

<a id="relay-devices"></a>

## Пристрої реле

Канали реле — це виходи увімк./вимк. для освітлення, вентиляторів та інших
навантажень. Кожен канал стає сутністю `switch`.

**Підтримувані моделі:**
- `HDL-MR0410.431` - 4 канали реле
- `HDL-MR0810.432` - 8 каналів реле
- `HDL-MR1210.433` - 12 каналів реле
- `HDL-MR1610.433` - 16 каналів реле
- Варіанти реле HDL високої потужності та великого струму (MR0416, MR0816, MR1216, MR1616, MR0420C тощо)

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Реле**
4. Назва пристрою: "Living Room Lights", Buspro-адреса: `1.10`,
   модель: **HDL-MR0410.431**
5. Назвіть канали:
   - Канал 1: "Ceiling Light"
   - Канал 2: "Table Lamp"
   - Канал 3: "Wall Sconce"
   - Канал 4: залиште порожнім (вимкнений)
6. Виберіть **Надіслати**

**Результат:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (вимкнена)

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"
          object_id: "wall_sconce"   # switch.wall_sconce
      # канал 4 не вказано, тому він вимкнений
```

**Платформний YAML:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
```

**Платформний YAML з підтвердженням:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Критичний пристрій - увімкнути підтвердження
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Некритичний - за замовчуванням, без підтвердження
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Довший тайм-аут для ненадійної шини
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Пристрої димерів

Канали димера задають яскравість 0-100 %. Кожен канал стає сутністю `light`.

**Підтримувані моделі:**
- `HDL-MD0206.432` - 2 канали димера
- `HDL-MD0403.432` - 4 канали димера
- `HDL-MD0602.432` - 6 каналів димера
- Димери HDL із відсіканням фази по задньому фронту (MDT0203, MDT04015, MDT06015 тощо)
- `HDL-MDLED0605.432` - 6 каналів димера з діагностикою та налаштуваннями каналів
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - змішані модулі: канали 1-2 — димери
  (`light`), канали 3-12 — реле (`switch`); тип пристрою
  **Змішаний модуль димер / реле**

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Димер**
4. Назва пристрою: "Bedroom Dimmers", Buspro-адреса: `1.5`,
   модель: **HDL-MD0602.432**
5. Назвіть канали:
   - Канал 1: "Main Light"
   - Канал 2: "Bedside Left"
   - Канал 3: "Bedside Right"
   - Канали 4-6: залиште порожніми (вимкнені)
6. Виберіть **Надіслати**

**Результат:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` до `_6` (вимкнені)

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_dimmer_main"
        - number: 2
          name: "Bedside Left"
          object_id: "hdl_dimmer_left"
        - number: 3
          name: "Bedside Right"
          object_id: "hdl_dimmer_right"
        - number: 4
          name: "Spare"
          enabled: false        # вимкнений, хоча має назву
```

**Платформний YAML:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # перехід за замовчуванням, секунди
    devices:
      "1.5.1":
        name: "Bedroom Main Light"
      "1.5.2":
        name: "Bedroom Bedside Left"
      "1.5.3":
        name: "Bedroom Bedside Right"
        running_time: 0
```

<a id="colour-lights"></a>

### Кольорові світильники (RGB / RGBW)

Об'єднайте три (RGB) або чотири (RGBW) канали димера, що керують однією
кольоровою світлодіодною стрічкою. Група стає одним `light` з вибором кольору;
її канали більше не мають власного світильника.

**Інтерфейс:** на кроці каналів димера заповніть **Колірні групи (RGB / RGBW)**
каналами в порядку червоний, зелений, синій (і білий). Для `HDL-MDLED0605.432` з
адресою `1.40` і стрічкою RGBW на каналах 1-4:

- Колірні групи: `1, 2, 3, 4`

**Результат:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", колір RGBW)
- `light.hdl_buspro_dimmer_1_40_5` і `_6` (звичайні канали димера)

Кілька груп розділяються символом `;`, наприклад `1, 2, 3; 4, 5, 6` для двох
RGB-стрічок.

**Орієнтований на пристрої:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # червоний, зелений, синій, білий
          name: "Under cabinet"
```

Неприпустима група (неправильний розмір, невідомий або повторно використаний
канал) пропускається з попередженням у журналі.

---

<a id="cover-devices"></a>

## Пристрої жалюзі

Канали жалюзі керують моторизованими шторами, жалюзі та ролетами (відкрити,
закрити, зупинити; без положення).

**Підтримувані моделі:**
- `HDL-MW02.431` - 2 канали штор/жалюзі
- `HDL-MWM45.431` - виходи штор/жалюзі (введіть кількість каналів)

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Контролер жалюзі / рольставнів**
4. Назва пристрою: "Living Room Blinds", Buspro-адреса: `2.10`,
   модель: **HDL-MW02.431**
5. Назвіть канали:
   - Канал 1: "Windows"
   - Канал 2: "Patio Door"
6. Виберіть **Надіслати**

**Результат:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.10"
      name: "Living Room Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Windows"
          object_id: "hdl_cover_windows"
        - number: 2
          name: "Patio Door"
          object_id: "hdl_cover_patio"
```

**Платформний YAML:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # поміняти місцями відкриття і закриття
```

---

<a id="fan-devices"></a>

## Вентилятори

Виходи вентиляторів — це канали димера або реле, які керують вентилятором.
Вихід зі змінною швидкістю задає швидкість у відсотках; вихід увімк./вимк. лише
вмикає та вимикає.

**Підтримувані моделі:**
- `HDL Buspro Variable-speed Fan Output` - загальний вихід зі змінною швидкістю
- `HDL Buspro On/Off Fan Output` - загальний вихід увімк./вимк.

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Вентиляторний вихід**
4. Назва пристрою: "Bathroom Exhaust Fan", Buspro-адреса: `3.5`,
   модель: **HDL Buspro Variable-speed Fan Output**, кількість каналів: `1`
5. Назвіть канал 1: "Main Fan"
6. Виберіть **Надіслати**

**Результат:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", швидкість у відсотках)

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.5"
      name: "Bathroom Exhaust Fan"
      model: "HDL Buspro Variable-speed Fan Output"
      device_type: "fan"
      channels:
        - number: 1
          name: "Main Fan"
          object_id: "hdl_fan_exhaust"
```

**Платформний YAML:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # лише увімк./вимк.
```

---

<a id="climate-devices"></a>

## Кліматичні пристрої

Кліматичні пристрої керують панелями кондиціонерів і теплою підлогою.

**Підтримувані моделі:**
- `HDL-MFH04.432` - 4 канали теплої підлоги
- `HDL-MFH06.432` - 6 каналів теплої підлоги
- `HDL-M/HVAC8.1` - керування кондиціонером
- `HDL-MPED4.431` - керування кондиціонером
- `HDL Buspro AC Controller` - загальний профіль кондиціонера

### Приклад налаштування через UI - кондиціонер

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Контролер кондиціонера**
4. Назва пристрою: "Living Room AC", Buspro-адреса: `3.1`,
   модель: **HDL-M/HVAC8.1**
5. Залиште запропоновану назву можливості **Клімат**
6. Виберіть **Надіслати**

**Результат:**
- `climate.hdl_buspro_ac_3_1_climate` (цільова температура, охолодження, увімк./вимк.)

### Приклад налаштування через UI - тепла підлога

**Кроки:**
1. Тип пристрою: **Модуль теплої підлоги**
2. Назва пристрою: "Master Bedroom Floor Heating", Buspro-адреса: `4.2`,
   модель: **HDL-MFH06.432**
3. Назвіть канал 1 "Zone 1", а канал 2 "Zone 2"; канали 3-6 залиште порожніми
4. Виберіть **Надіслати**

**Результат:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` до `_6` (вимкнені)

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # без channels: можливість climate створюється з назвою за замовчуванням

    - address: "4.2"
      name: "Master Bedroom Floor Heating"
      model: "HDL-MFH06.432"
      device_type: "floor_heating"
      channels:
        - number: 1
          name: "Zone 1"
        - number: 2
          name: "Zone 2"
```

**Платформний YAML:**

```yaml
# configuration.yaml
climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
      - address: "4.3"
        name: "Bathroom Floor"
        type: floor_heating
        preset_modes: [home, away, sleep]
        relay_address: "1.6.4"    # реле опалення, показує нагрів / очікування
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Сенсори

Мультисенсори передають температуру, освітленість, вологість і рух; деякі також
мають два сухі контакти.

**Підтримувані моделі:**
- `HDL-MSP02.4C` - температура, освітленість, рух
- `HDL-MSP07M.4C` - температура, освітленість, вологість, рух, 2 контакти
- `HDL-MS08M.4C` - температура, освітленість, рух
- `HDL-MS12M.4C` - температура, освітленість, вологість, рух, 2 контакти
- `HDL-MCLog.431` - логічний контролер (діагностика лише для читання)
- Панельні датчики температури (MPTL, MP2B, MP4B, MPL8 тощо)

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Мультисенсор / панельний сенсор**
4. Назва пристрою: "Living Room Sensor", Buspro-адреса: `2.5`,
   модель: **HDL-MSP07M.4C**
5. Залиште або змініть запропоновані назви можливостей; очистіть назву, щоб вимкнути можливість
6. Виберіть **Надіслати**

**Результат:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` і `_2`

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"
        - number: dry_contact_1
          name: "Door Contact"
      # dry_contact_2 не вказано, тому він вимкнений
```

**Орієнтований на сутності:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      entities:
        - type: temperature
          name: "Temperature"
          object_id: "hdl_temp_living_room"
        - type: illuminance
          name: "Illuminance"
          object_id: "hdl_lux_living_room"
        - type: humidity
          name: "Humidity"
          object_id: "hdl_humidity_living_room"
        - type: motion
          name: "Motion"
          object_id: "hdl_motion_living_room"
        - type: dry_contact_1
          name: "Door Contact"
          object_id: "hdl_door_contact"
        - type: dry_contact_2
          name: "Window Contact"
          object_id: "hdl_window_contact"
```

**Платформний YAML:**

```yaml
# configuration.yaml
sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Temperature"
        type: temperature
        device: sensors_in_one
        object_id: "hdl_temp_living_room"
      - address: "2.5"
        name: "Living Room Light Level"
        type: illuminance
        device: sensors_in_one
      - address: "2.5"
        name: "Living Room Humidity"
        type: humidity
        device: sensors_in_one

binary_sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Motion"
        type: motion
        device: sensors_in_one
      - address: "2.5"
        name: "Door Contact"
        type: dry_contact_1
        device: sensors_in_one
      - address: "2.5"
        name: "Window Contact"
        type: dry_contact_2
        device: sensors_in_one
```

---

<a id="binary-sensor-devices"></a>

## Бінарні сенсори

Модулі сухих контактів передають стани входів увімк./вимк., наприклад контактів
дверей і вікон.

**Підтримувані моделі:**
- `HDL-MS04.432` - 4 канали сухих контактів
- `HDL-MS24.232` - 24 канали сухих контактів
- Мультисенсори з вбудованими контактами (MSP07M, MS12M, див.
  [Сенсори](#sensor-devices))
- `HDL Buspro Universal Switch` - входи універсального перемикача (тип пристрою
  **Входи універсального перемикача**)

### Приклад налаштування через UI

**Кроки:**
1. Перейдіть до **Налаштування > Пристрої та служби > HDL Buspro > Налаштувати**
2. Виберіть **Додати пристрій**
3. Тип пристрою: **Модуль сухих контактів**
4. Назва пристрою: "Door & Window Sensors", Buspro-адреса: `1.20`,
   модель: **HDL-MS04.432**
5. Назвіть канали:
   - Канал 1: "Front Door"
   - Канал 2: "Garage Door"
   - Канал 3: "Living Room Window"
   - Канал 4: залиште порожнім (вимкнений)
6. Виберіть **Надіслати**

**Результат:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (вимкнена)

### Приклад конфігурації YAML

**Орієнтований на пристрої:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.20"
      name: "Door & Window Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
          object_id: "hdl_door_front"
        - number: 2
          name: "Garage Door"
          object_id: "hdl_door_garage"
        - number: 3
          name: "Living Room Window"
          object_id: "hdl_window_living_room"

    - address: "1.21"
      name: "Scene Switches"
      model: "HDL Buspro Universal Switch"
      device_type: "universal_switch"
      channels:
        - number: 5            # номер універсального перемикача (1-64)
          name: "Night Mode"
```

**Платформний YAML:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contact
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.номер перемикача
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Складний приклад із кількома пристроями

Повна конфігурація, орієнтована на пристрої, з кількома типами пристроїв. Шлюз
додано через UI.

```yaml
# configuration.yaml
buspro:
  devices:
    # Модуль реле
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"

    # Модуль димера
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
        - number: 2
          name: "Bedside Left"
        - number: 3
          name: "Bedside Right"

    # Штори
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Панель кондиціонера
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Мультисенсор
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"

    # Сухі контакти
    - address: "1.20"
      name: "Door Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
        - number: 2
          name: "Garage Door"
```

---

<a id="tips--best-practices"></a>

## Поради та рекомендації

### Загальна конфігурація

1. **Використовуйте UI для нових пристроїв** - Це не потребує YAML і дає змогу
   пізніше перейменовувати, вмикати або вимикати канали та змінювати модель.

2. **Використовуйте YAML, орієнтований на пристрої, для конфігурації в системі
   контролю версій** - Він створює ті самі сутності, що й UI. Після зміни YAML
   перезапустіть Home Assistant. Якщо адресу також додано через UI,
   використовується визначення з UI.

3. **Формат адреси** - Адреси пристроїв мають формат `subnet.device` (наприклад,
   `1.5`, `2.10`); платформний YAML для окремих каналів використовує
   `subnet.device.channel`.

4. **Нумерація каналів** - Канали нумеруються з 1. Порожня назва (UI), а також
   відсутній канал або `enabled: false` (YAML, орієнтований на пристрої),
   створюють вимкнену сутність.

5. **Назви пристроїв** - Використовуйте описові назви за розташуванням
   (наприклад, "Living Room Lights" замість "Relays"). Так автоматизації та
   сцени легше зрозуміти.

6. **Object ID** - У YAML `object_id` необов'язковий. Він задає частину ID
   сутності; без нього інтеграція створює її сама
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Унікальні ID** - Задавайте `unique_id` лише тоді, коли потрібно зберегти
   ідентичність наявної сутності в реєстрі, наприклад під час перенесення її з
   іншої конфігурації.

### Рекомендації щодо підтвердження команд

8. **Починайте обережно** - Залиште підтвердження вимкненим (за замовчуванням) і
   вмикайте його лише там, де потрібно:
   - Критичні пристрої автоматизації (аварійні зупинки, головне живлення)
   - Пристрої на ненадійній шині
   - Пристрої опалення та клімату, де стан має значення

9. **Стежте за шиною** - Часті збої підтвердження вказують на проблеми з шиною
   або шлюзом. Варто:
   - Збільшити `confirmation_timeout` (за замовчуванням 5.0 с)
   - Збільшити `confirmation_retries` (за замовчуванням 3)
   - Дослідити перешкоди на шині
   - Перевірити живлення та підключення пристроїв

10. **Затримка** - З підтвердженням дія завершується лише тоді, коли пристрій
    відповідає, зазвичай за частку секунди. Автоматизації, які чекають на дію,
    теж чекають стільки ж.

11. **Особливості типів пристроїв**:
    - **Механічні пристрої** (жалюзі, штори): використовуйте довший тайм-аут
      (10 с) і менше повторів (2)
    - **Електронні пристрої** (реле, світильники): значення за замовчуванням
      добре підходять (5 с, 3 повтори)
    - **Тепла підлога**: кожна зміна спочатку зчитує поточний стан, тому
      залиште стандартні 5 с або більше

12. **Перевірка підтвердження**:
    - Спочатку увімкніть його на одному некритичному пристрої
    - Перевірте, що дії виконуються успішно
    - Перевірте журнал Home Assistant на помилки "did not confirm"
    - Потім увімкніть його на інших пристроях

13. **Усунення несправностей**:
    - **Помилки "did not confirm"**: перевірте живлення пристрою та шину;
      збільште тайм-аут або кількість повторів
    - **Дії надто повільні**: вимкніть підтвердження на некритичних пристроях
    - **Втрачені команди без помилок**: увімкніть підтвердження, щоб отримувати
      помилку, коли пристрій не відповідає

Докладніше про формати YAML див. у [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
