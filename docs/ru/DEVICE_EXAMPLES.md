# Примеры конфигурации устройств HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | 🇷🇺 Русский | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

В этом руководстве приведены примеры настройки через интерфейс и YAML для всех
типов устройств интеграции HDL Buspro.

**Содержание:**
- [Форматы конфигурации](#configuration-formats)
- [Подтверждение команд](#command-confirmation)
- [Релейные устройства](#relay-devices)
- [Диммеры](#dimmer-devices)
- [Жалюзи и шторы](#cover-devices)
- [Вентиляторы](#fan-devices)
- [Климатические устройства](#climate-devices)
- [Датчики](#sensor-devices)
- [Бинарные датчики](#binary-sensor-devices)
- [Комплексный пример с несколькими устройствами](#complex-multi-device-example)
- [Советы и рекомендации](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Форматы конфигурации

Сначала добавьте шлюз через интерфейс (**Настройки > Устройства и службы > Добавить
интеграцию > HDL Buspro**). Затем устройства можно добавить тремя способами:

- **Интерфейс** — **Настроить > Добавить устройство**. Рекомендуется для новых устройств.
- **YAML на основе устройств** — запись `buspro: devices:` с `device_type` и
  `channels`. Она настраивается точно так же, как устройство, добавленное через
  интерфейс, с теми же ID сущностей. См. [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **YAML платформ** (устаревший) — записи `light:`, `switch:`, `sensor:` … с
  `platform: buspro`, по одной сущности на запись. Нужен для параметров
  [подтверждения команд](#command-confirmation).

Канал с пустым именем (интерфейс), а также канал, который не указан или имеет
`enabled: false` (YAML на основе устройств), создаётся как отключённая сущность.

ID сущностей устройств из интерфейса и YAML на основе устройств имеют вид
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, например
`switch.hdl_buspro_relay_1_10_1`. Их можно переименовать в Home Assistant или
задать `object_id` для каждого канала в YAML.

---

<a id="command-confirmation"></a>

## Подтверждение команд

Если подтверждение включено, действие ждёт, пока устройство ответит на
команду. Если ответа нет в течение `confirmation_timeout`, команда отправляется
снова, ещё до `confirmation_retries` раз. После этого действие завершается
ошибкой, а сущность возвращается к последнему состоянию, которое сообщило
устройство. Без подтверждения (по умолчанию) команда отправляется один раз, и
Home Assistant сразу показывает новое состояние. Что считается ответом, см. в
[README](../../README.md#command-confirmation).

Параметры доступны для устройств YAML платформ `light`, `switch`, `cover`, `fan`
и `climate`.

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

### Для нескольких критичных устройств

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Критичное — ждать подтверждения от диммера
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Некритичное — по умолчанию, без подтверждения
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Дольше для механических устройств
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

### Параметры конфигурации

| Параметр | Тип | По умолчанию | Диапазон | Назначение |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Включить или отключить подтверждение |
| `confirmation_timeout` | float | `5.0` | 0.1-60 секунд | Ожидание каждого ответа |
| `confirmation_retries` | integer | `3` | 0-10 | Дополнительные попытки после первой |

### Рекомендации по типам устройств

| Тип устройства | Тайм-аут | Повторы | Примечания |
|------------|---------|---------|-------|
| Реле/Выключатель | 5.0s | 3 | Быстрое электронное устройство |
| Свет/Диммер | 5.0s | 3 | Быстрое электронное устройство |
| Вентилятор | 5.0s | 3 | Быстрое электронное устройство |
| Жалюзи/Шторы | 10.0s | 2 | Механическое устройство, работает медленнее |
| Климат (кондиционер) | 5.0s | 3 | Электронное устройство |
| Тёплый пол | 5.0s | 3 | Перед каждым изменением считывает состояние |

---

<a id="relay-devices"></a>

## Релейные устройства

Релейные каналы — это выходы вкл./выкл. для освещения, вентиляторов и других
нагрузок. Каждый канал становится сущностью `switch`.

**Поддерживаемые модели:**
- `HDL-MR0410.431` - 4 релейных канала
- `HDL-MR0810.432` - 8 релейных каналов
- `HDL-MR1210.433` - 12 релейных каналов
- `HDL-MR1610.433` - 16 релейных каналов
- Варианты реле HDL повышенной мощности и для больших токов (MR0416, MR0816, MR1216, MR1616, MR0420C и т. д.)

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Реле**
4. Имя устройства: "Living Room Lights", адрес Buspro: `1.10`,
   модель: **HDL-MR0410.431**
5. Задайте имена каналов:
   - Канал 1: "Ceiling Light"
   - Канал 2: "Table Lamp"
   - Канал 3: "Wall Sconce"
   - Канал 4: оставьте пустым (отключён)
6. Выберите **Подтвердить**

**Результат:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (отключён)

### Пример конфигурации YAML

**На основе устройств:**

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
      # канал 4 не указан, поэтому он отключён
```

**YAML платформ:**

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

**YAML платформ с подтверждением:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Критичное устройство — включить подтверждение
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Некритичное — по умолчанию, без подтверждения
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Более долгий тайм-аут для ненадёжной шины
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Диммеры

Каналы диммера задают яркость от 0 до 100 %. Каждый канал становится сущностью
`light`.

**Поддерживаемые модели:**
- `HDL-MD0206.432` - 2 диммерных канала
- `HDL-MD0403.432` - 4 диммерных канала
- `HDL-MD0602.432` - 6 диммерных каналов
- Диммеры HDL с регулированием по заднему фронту (MDT0203, MDT04015, MDT06015 и т. д.)
- `HDL-MDLED0605.432` - 6 диммерных каналов с диагностикой и настройками каналов
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - смешанные модули: каналы 1-2 — диммеры
  (`light`), каналы 3-12 — реле (`switch`); тип устройства
  **Смешанный модуль диммер / реле**

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Диммер**
4. Имя устройства: "Bedroom Dimmers", адрес Buspro: `1.5`,
   модель: **HDL-MD0602.432**
5. Задайте имена каналов:
   - Канал 1: "Main Light"
   - Канал 2: "Bedside Left"
   - Канал 3: "Bedside Right"
   - Каналы 4-6: оставьте пустыми (отключены)
6. Выберите **Подтвердить**

**Результат:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- с `light.hdl_buspro_dimmer_1_5_4` по `_6` (отключены)

### Пример конфигурации YAML

**На основе устройств:**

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
          enabled: false        # отключён, хотя у него есть имя
```

**YAML платформ:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # переход по умолчанию, секунды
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

### Цветные светильники (RGB / RGBW)

Объедините три (RGB) или четыре (RGBW) канала диммера, управляющие одной цветной
светодиодной лентой. Группа становится одним `light` с выбором цвета; у её
каналов больше нет собственного светильника.

**Интерфейс:** на шаге каналов диммера заполните **Цветовые группы (RGB / RGBW)**
каналами в порядке красный, зелёный, синий (и белый). Для `HDL-MDLED0605.432` с
адресом `1.40` и лентой RGBW на каналах 1-4:

- Цветовые группы: `1, 2, 3, 4`

**Результат:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", цвет RGBW)
- `light.hdl_buspro_dimmer_1_40_5` и `_6` (обычные каналы диммера)

Несколько групп разделяются символом `;`, например `1, 2, 3; 4, 5, 6` для двух
RGB-лент.

**На основе устройств:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # красный, зелёный, синий, белый
          name: "Under cabinet"
```

Недопустимая группа (неверный размер, неизвестный или повторно использованный
канал) пропускается с предупреждением в журнале.

---

<a id="cover-devices"></a>

## Жалюзи и шторы

Каналы жалюзи управляют моторизованными шторами, жалюзи и рольставнями (открыть,
закрыть, остановить; без положения).

**Поддерживаемые модели:**
- `HDL-MW02.431` - 2 канала штор/жалюзи
- `HDL-MWM45.431` - выходы штор/жалюзи (введите количество каналов)

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Контроллер жалюзи / рольставней**
4. Имя устройства: "Living Room Blinds", адрес Buspro: `2.10`,
   модель: **HDL-MW02.431**
5. Задайте имена каналов:
   - Канал 1: "Windows"
   - Канал 2: "Patio Door"
6. Выберите **Подтвердить**

**Результат:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Пример конфигурации YAML

**На основе устройств:**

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

**YAML платформ:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # поменять местами открытие и закрытие
```

---

<a id="fan-devices"></a>

## Вентиляторы

Вентиляторные выходы — это диммерные или релейные каналы, которые управляют
вентилятором. Выход с регулируемой скоростью задаёт скорость в процентах; выход
вкл./выкл. только включает и выключает.

**Поддерживаемые модели:**
- `HDL Buspro Variable-speed Fan Output` - универсальный выход с регулируемой скоростью
- `HDL Buspro On/Off Fan Output` - универсальный выход вкл./выкл.

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Вентиляторный выход**
4. Имя устройства: "Bathroom Exhaust Fan", адрес Buspro: `3.5`,
   модель: **HDL Buspro Variable-speed Fan Output**, количество каналов: `1`
5. Задайте имя канала 1: "Main Fan"
6. Выберите **Подтвердить**

**Результат:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", скорость в процентах)

### Пример конфигурации YAML

**На основе устройств:**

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

**YAML платформ:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # только вкл./выкл.
```

---

<a id="climate-devices"></a>

## Климатические устройства

Климатические устройства управляют панелями кондиционеров и тёплым полом.

**Поддерживаемые модели:**
- `HDL-MFH04.432` - 4 канала тёплого пола
- `HDL-MFH06.432` - 6 каналов тёплого пола
- `HDL-M/HVAC8.1` - управление климатом кондиционера
- `HDL-MPED4.431` - управление климатом кондиционера
- `HDL Buspro AC Controller` - универсальный профиль кондиционера

### Пример настройки через интерфейс — кондиционер

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Контроллер кондиционера**
4. Имя устройства: "Living Room AC", адрес Buspro: `3.1`,
   модель: **HDL-M/HVAC8.1**
5. Оставьте предложенное имя для возможности **Климат**
6. Выберите **Подтвердить**

**Результат:**
- `climate.hdl_buspro_ac_3_1_climate` (целевая температура, охлаждение, вкл./выкл.)

### Пример настройки через интерфейс — тёплый пол

**Шаги:**
1. Тип устройства: **Модуль тёплого пола**
2. Имя устройства: "Master Bedroom Floor Heating", адрес Buspro: `4.2`,
   модель: **HDL-MFH06.432**
3. Назовите канал 1 "Zone 1", а канал 2 — "Zone 2"; каналы 3-6 оставьте пустыми
4. Выберите **Подтвердить**

**Результат:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- с `climate.hdl_buspro_floor_heating_4_2_3` по `_6` (отключены)

### Пример конфигурации YAML

**На основе устройств:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # без channels: возможность climate создаётся с именем по умолчанию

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

**YAML платформ:**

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
        relay_address: "1.6.4"    # реле отопления, показывает нагрев / простой
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Датчики

Мультисенсоры сообщают температуру, освещённость, влажность и движение; у
некоторых также есть два сухих контакта.

**Поддерживаемые модели:**
- `HDL-MSP02.4C` - температура, освещённость, движение
- `HDL-MSP07M.4C` - температура, освещённость, влажность, движение, 2 контакта
- `HDL-MS08M.4C` - температура, освещённость, движение
- `HDL-MS12M.4C` - температура, освещённость, влажность, движение, 2 контакта
- `HDL-MCLog.431` - логический контроллер (диагностика только для чтения)
- Панельные датчики температуры (MPTL, MP2B, MP4B, MPL8 и т. д.)

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Мультисенсор / панельный сенсор**
4. Имя устройства: "Living Room Sensor", адрес Buspro: `2.5`,
   модель: **HDL-MSP07M.4C**
5. Оставьте или измените предложенные имена возможностей; очистите имя, чтобы отключить возможность
6. Выберите **Подтвердить**

**Результат:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` и `_2`

### Пример конфигурации YAML

**На основе устройств:**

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
      # dry_contact_2 не указан, поэтому он отключён
```

**На основе сущностей:**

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

**YAML платформ:**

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

## Бинарные датчики

Модули сухих контактов сообщают состояние входов вкл./выкл., например контактов
дверей и окон.

**Поддерживаемые модели:**
- `HDL-MS04.432` - 4 канала сухих контактов
- `HDL-MS24.232` - 24 канала сухих контактов
- Мультисенсоры со встроенными контактами (MSP07M, MS12M, см.
  [Датчики](#sensor-devices))
- `HDL Buspro Universal Switch` - входы универсального переключателя (тип устройства
  **Входы универсального переключателя**)

### Пример настройки через интерфейс

**Шаги:**
1. Откройте **Настройки > Устройства и службы > HDL Buspro > Настроить**
2. Выберите **Добавить устройство**
3. Тип устройства: **Модуль сухих контактов**
4. Имя устройства: "Door & Window Sensors", адрес Buspro: `1.20`,
   модель: **HDL-MS04.432**
5. Задайте имена каналов:
   - Канал 1: "Front Door"
   - Канал 2: "Garage Door"
   - Канал 3: "Living Room Window"
   - Канал 4: оставьте пустым (отключён)
6. Выберите **Подтвердить**

**Результат:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (отключён)

### Пример конфигурации YAML

**На основе устройств:**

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
        - number: 5            # номер универсального переключателя (1-64)
          name: "Night Mode"
```

**YAML платформ:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contact
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.номер переключателя
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Комплексный пример с несколькими устройствами

Полная конфигурация на основе устройств с несколькими типами устройств. Шлюз
добавлен через интерфейс.

```yaml
# configuration.yaml
buspro:
  devices:
    # Релейный модуль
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

    # Диммерный модуль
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

    # Шторы
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Панель кондиционера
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

    # Сухие контакты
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

## Советы и рекомендации

### Общая конфигурация

1. **Используйте интерфейс для новых устройств** - Он не требует YAML и позволяет
   позже переименовывать, включать или отключать каналы и менять модель.

2. **Используйте YAML на основе устройств для конфигурации в системе контроля версий** -
   Он создаёт те же сущности, что и интерфейс. После изменения YAML перезапустите
   Home Assistant. Если адрес также добавлен через интерфейс, используется
   описание из интерфейса.

3. **Формат адреса** - Адреса устройств имеют вид `subnet.device` (например,
   `1.5`, `2.10`); в YAML платформ для отдельных каналов используется
   `subnet.device.channel`.

4. **Нумерация каналов** - Каналы нумеруются с 1. Пустое имя (интерфейс), а также
   отсутствующий канал или `enabled: false` (YAML на основе устройств) создают
   отключённую сущность.

5. **Имена устройств** - Используйте понятные имена по расположению (например,
   "Свет в гостиной" вместо "Реле"). Так автоматизации и сцены будет проще
   понимать.

6. **ID объектов** - В YAML параметр `object_id` необязателен. Он задаёт часть ID
   сущности; без него интеграция генерирует её сама
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Уникальные ID** - Задавайте `unique_id`, только если нужно сохранить
   идентичность существующей сущности в реестре, например при переносе её из
   другой конфигурации.

### Рекомендации по подтверждению команд

8. **Начинайте осторожно** - Оставьте подтверждение отключённым (по умолчанию) и
   включайте его только там, где оно нужно:
   - Критичные для автоматизации устройства (аварийные остановы, главное питание)
   - Устройства на ненадёжной шине
   - Отопительные и климатические устройства, где важно состояние

9. **Следите за шиной** - Частые сбои подтверждения указывают на проблемы с шиной
   или шлюзом. Можно:
   - Увеличить `confirmation_timeout` (по умолчанию 5.0 с)
   - Увеличить `confirmation_retries` (по умолчанию 3)
   - Поискать источник помех на шине
   - Проверить питание и проводку устройств

10. **Задержка** - С подтверждением действие завершается только после ответа
    устройства, обычно за доли секунды. Автоматизации, которые ждут завершения
    действия, ждут столько же.

11. **Особенности типов устройств**:
    - **Механические устройства** (жалюзи, шторы): используйте более долгий
      тайм-аут (10 с) и меньше повторов (2)
    - **Электронные устройства** (реле, свет): хорошо подходят значения по
      умолчанию (5 с, 3 повтора)
    - **Тёплый пол**: каждое изменение сначала считывает текущее состояние,
      поэтому оставьте 5 с по умолчанию или больше

12. **Проверка подтверждения**:
    - Сначала включите его на одном некритичном устройстве
    - Убедитесь, что действия выполняются успешно
    - Проверьте журнал Home Assistant на ошибки "did not confirm"
    - Затем включите его на других устройствах

13. **Устранение неполадок**:
    - **Ошибки "did not confirm"**: проверьте питание устройства и шину;
      увеличьте тайм-аут или число повторов
    - **Действия выполняются слишком медленно**: отключите подтверждение на
      некритичных устройствах
    - **Команды теряются без ошибок**: включите подтверждение, чтобы получать
      ошибку, когда устройство не отвечает

Подробнее о форматах YAML см. [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
