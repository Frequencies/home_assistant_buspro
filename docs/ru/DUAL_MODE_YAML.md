# Двухрежимная конфигурация YAML

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | 🇷🇺 Русский | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

Раздел `buspro:` в `configuration.yaml` перечисляет физические устройства в
`devices:` в двух форматах:

1. **На основе сущностей** - устройство со списком `entities` (значения датчиков,
   движение, сухие контакты мультисенсора или панели)
2. **На основе устройств** - устройство с `device_type` и его `channels`; оно
   настраивается точно так же, как устройство, добавленное через интерфейс

В одном списке можно использовать **любой из форматов или оба**. Сначала добавьте
шлюз через интерфейс (**Настройки > Устройства и службы > Добавить интеграцию > HDL Buspro**);
устройства настраиваются через него. После изменения YAML перезапустите
Home Assistant.

Записи платформ, например `light:` с `platform: buspro`, — это третий, более
старый формат; см. [README](../../README.md#platform-configuration).

## Формат на основе сущностей

Сущности датчика описываются по одной. Поддерживаются только значения датчиков
и бинарных датчиков.

### Характеристики

- Одна запись на устройство со списком его сущностей
- Каждой сущности нужны `type`, `name` и `object_id` (часть ID сущности)
- Типы сущностей: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- Если `profile` не указан, он берётся из модели
- Сущности группируются под устройством в реестре устройств

### Пример

```yaml
buspro:
  devices:
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"
        - type: illuminance
          name: "Kitchen Illuminance"
          object_id: "hdl_sensor_illuminance_kitchen_ceiling"
        - type: motion
          name: "Kitchen Motion"
          object_id: "hdl_sensor_motion_kitchen_ceiling"
```

Необязательные ключи сущности: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (секунды, `0` = без опроса) и `offset` (прибавляется к
температуре).

## Формат на основе устройств

Опишите устройство целиком вместе с каналами. Создаются те же сущности, с теми же
ID сущностей и уникальными ID, что и при добавлении устройства через **Настроить >
Добавить устройство**.

### Характеристики

- Одна запись на физический модуль, все каналы вместе
- Работает для всех типов устройств и моделей из каталога
- Каналы, которые не указаны или имеют `enabled: false`, создаются как
  отключённые сущности
- Если тот же адрес также добавлен через интерфейс, используется описание из
  интерфейса, а в журнал записывается предупреждение

### Пример

```yaml
buspro:
  devices:
    # Релейный модуль на 8 каналов
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
        - number: 2
          name: "Exhaust Fan"
          object_id: "hdl_switch_fan_bathroom_exhaust"
        - number: 3
          name: "Spare"
          enabled: false

    # Диммерный модуль на 6 каналов
    - address: "2.5"
      name: "Guestroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Bra Okno"
          object_id: "hdl_light_guestroom_bra_window"
        - number: 2
          name: "Bra Dver"
          object_id: "hdl_light_guestroom_bra_door"
```

Так создаются `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
и `light.hdl_light_guestroom_bra_door`. Остальные каналы — отключённые
сущности с именами `switch.hdl_buspro_relay_2_4_3` … и
`light.hdl_buspro_dimmer_2_5_3` ….

## Подробности формата каналов на основе устройств

### Обязательные поля

```yaml
address: "2.5"                    # Адрес устройства (subnet.device)
name: "Device Name"               # Понятное имя устройства
model: "HDL-MD0602.432"           # Модель из каталога (см. README)
device_type: "dimmer"             # Должен соответствовать типу устройства модели
```

### Необязательные поля

```yaml
channels:                         # Без channels: все каналы с именами
                                  # "<имя устройства> <канал>"
  - number: 1                     # Номер канала (1-N) или имя возможности
    name: "Channel Name"          # Имя сущности; обязательно для указанного канала
    enabled: true                 # false создаёт отключённую сущность
    object_id: "hdl_light_guestroom_bra_window"   # Часть ID сущности
    unique_id: "buspro-2.5-dimmer-1"              # Идентичность в реестре
```

Без `object_id` ID сущности имеет вид
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; без
`unique_id` уникальный ID имеет вид `buspro-<address>-<device_type>-<channel>`,
как у устройства, добавленного через интерфейс.

Номера каналов:
- Модули с фиксированным числом каналов (реле, диммеры, сухие контакты, тёплый
  пол, `HDL-MW02.431`): от `1` до числа каналов модели.
- Модели с настраиваемым числом выходов (`HDL-MWM45.431`, универсальные
  вентиляторные выходы, `HDL Buspro Universal Switch`): создаются только
  указанные номера (1-64).
- Мультисенсоры и контроллеры кондиционеров используют имена возможностей:
  `temperature`, `illuminance`, `humidity`, `motion`, `dry_contact_1`,
  `dry_contact_2`, а для контроллеров кондиционеров — `climate`.

## Поддерживаемые типы устройств

**Освещение:**
- `relay` - выходы вкл./выкл. (сущности `switch`)
- `dimmer` - диммируемый свет, 0-100 % (сущности `light`)
- `mixed_output` - модули с диммерными и релейными каналами, например
  `HDL-MHIOU.432`; каждый канал получает платформу своего вида

**Датчики и входы:**
- `dry_contact` - бинарные датчики (контакты дверей/окон)
- `multisensor` - температура, освещённость, влажность, движение и сухие контакты
- `universal_switch` - состояния универсальных переключателей как бинарные датчики

**Климат и HVAC:**
- `floor_heating` - каналы тёплого пола
- `ac` - контроллеры кондиционеров

**Моторизованные устройства:**
- `cover` - шторы, жалюзи и рольставни (открыть, закрыть, остановить)
- `fan` - вентиляторные выходы (скорость в процентах или вкл./выкл.)

Модель должна относиться к типу устройства; модели перечислены в
[таблице моделей в README](../../README.md#supported-models).

## Совместное использование обоих подходов

В одном списке можно использовать оба формата, если каждый адрес описан
один раз:

```yaml
buspro:
  devices:
    # На основе сущностей: мультисенсор
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # На основе устройств: реле с каналами
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Важно:** описывайте каждый адрес один раз. Если адрес встречается несколько
раз, в журнал записывается предупреждение: все записи на основе сущностей
настраиваются, а из записей на основе устройств — только последняя. Не описывайте
одно и то же физическое устройство в обоих форматах, в YAML и через интерфейс или
в YAML на основе устройств и в записях платформ: это создаёт дублирующиеся
сущности (в YAML пропускается только адрес, который также добавлен через
интерфейс).

## Группировка в реестре устройств

Оба формата группируют сущности под их физическим устройством в реестре
устройств Home Assistant:

- Устройства определяются по адресу (например, `2.5`), который показывается как
  серийный номер
- Все каналы и сущности адреса относятся к этому устройству
- Имя и модель устройства берутся из записи YAML

### Пример иерархии в реестре устройств

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Разделение конфигурации на файлы

Home Assistant умеет объединять списки YAML из папки. Каждый файл в
`buspro_devices/` содержит список устройств в любом из форматов:

```yaml
# configuration.yaml
buspro:
  devices: !include_dir_merge_list buspro_devices/
```

```
buspro_devices/
├── bathroom.yaml      # - address: "2.4" ... device_type: "relay"
├── guestroom.yaml     # - address: "2.5" ... device_type: "dimmer"
└── kitchen.yaml       # - address: "2.10" ... entities: ...
```

## Рекомендации

### Для формата на основе сущностей:
- Используйте его для значений датчиков, когда нужно выбрать отдельные сущности
  и задать их `device_class`, единицу измерения или смещение
- Выбирайте значения `object_id`, которые хотите сохранить: они становятся ID
  сущностей

### Для формата на основе устройств:
- Используйте его для выходных модулей (реле, диммеры, жалюзи, вентиляторы,
  климат) и для конфигурации в системе контроля версий
- Указывайте только используемые каналы; остальные создаются отключёнными
- Держите по одному файлу на комнату или группу устройств

### Для обоих:
- Не описывайте адрес в обоих форматах или одновременно в YAML и через интерфейс
- Новые устройства проще всего добавлять через интерфейс; используйте YAML, когда
  хотите хранить конфигурацию в файлах
