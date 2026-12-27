# Двохрежимна конфігурація YAML

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | 🇺🇦 Українська

---

Розділ `buspro:` у `configuration.yaml` містить фізичні пристрої в списку
`devices:` у двох форматах:

1. **Орієнтований на сутності** - пристрій зі списком `entities` (значення
   сенсорів, рух, сухі контакти мультисенсора або панелі)
2. **Орієнтований на пристрої** - пристрій з `device_type` і його `channels`,
   налаштований так само, як пристрій, доданий через UI

Можна використовувати **будь-який формат або обидва** в одному списку. Спочатку
додайте шлюз через UI (**Налаштування > Пристрої та служби > Додати інтеграцію >
HDL Buspro**); пристрої налаштовуються через нього. Після зміни YAML
перезапустіть Home Assistant.

Платформні записи, такі як `light:` з `platform: buspro`, — це третій, старіший
формат; див. [README](../../README.md#platform-configuration).

## Формат, орієнтований на сутності

Описуйте сутності сенсорного пристрою по одній. Підтримуються лише значення
сенсорів і бінарних сенсорів.

### Характеристики

- Один запис на пристрій зі списком його сутностей
- Кожній сутності потрібні `type`, `name` і `object_id` (частина ID сутності)
- Типи сутностей: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- Якщо `profile` не вказано, він береться з моделі
- Сутності групуються під пристроєм у реєстрі пристроїв

### Приклад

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

Необов'язкові ключі сутності: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (секунди, `0` = без опитування) і `offset` (додається до
температури).

## Формат, орієнтований на пристрої

Опишіть повний пристрій з його каналами. Він створює ті самі сутності, з тими
самими ID сутностей та унікальними ID, що й додавання пристрою через
**Налаштувати > Додати пристрій**.

### Характеристики

- Один запис на фізичний модуль, усі канали разом
- Працює для кожного типу пристрою та кожної моделі з каталогу
- Канали, яких немає в списку або які мають `enabled: false`, створюються як
  вимкнені сутності
- Якщо ту саму адресу також додано через UI, використовується визначення з UI, а
  в журнал записується попередження

### Приклад

```yaml
buspro:
  devices:
    # Модуль реле з 8 каналами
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

    # Модуль димера з 6 каналами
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

Це створює `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
і `light.hdl_light_guestroom_bra_door`. Інші канали — це вимкнені сутності з
ID `switch.hdl_buspro_relay_2_4_3` … і `light.hdl_buspro_dimmer_2_5_3` ….

## Подробиці формату каналів, орієнтованого на пристрої

### Обов'язкові поля

```yaml
address: "2.5"                    # Адреса пристрою (subnet.device)
name: "Device Name"               # Зрозуміла назва пристрою
model: "HDL-MD0602.432"           # Модель з каталогу (див. README)
device_type: "dimmer"             # Має відповідати типу пристрою моделі
```

### Необов'язкові поля

```yaml
channels:                         # Без channels: усі канали, з назвами
                                  # "<назва пристрою> <канал>"
  - number: 1                     # Номер каналу (1-N) або назва можливості
    name: "Channel Name"          # Назва сутності; обов'язкова для вказаного каналу
    enabled: true                 # false створює вимкнену сутність
    object_id: "hdl_light_guestroom_bra_window"   # Частина ID сутності
    unique_id: "buspro-2.5-dimmer-1"              # Ідентичність у реєстрі
```

Без `object_id` ID сутності має вигляд
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; без
`unique_id` унікальний ID — `buspro-<address>-<device_type>-<channel>`, так само
як для пристрою, доданого через UI.

Номери каналів:
- Модулі з фіксованою кількістю каналів (реле, димери, сухі контакти, тепла
  підлога, `HDL-MW02.431`): від `1` до кількості каналів моделі.
- Моделі з налаштовуваною кількістю виходів (`HDL-MWM45.431`, загальні виходи
  вентиляторів, `HDL Buspro Universal Switch`): створюються лише вказані номери
  (1-64).
- Мультисенсори та контролери кондиціонерів використовують назви можливостей:
  `temperature`, `illuminance`, `humidity`, `motion`, `dry_contact_1`,
  `dry_contact_2`, а також `climate` для контролерів кондиціонерів.

## Підтримувані типи пристроїв

**Освітлення:**
- `relay` - виходи увімк./вимк. (сутності `switch`)
- `dimmer` - світильники з регулюванням яскравості, 0-100 % (сутності `light`)
- `mixed_output` - модулі з каналами димера та реле, наприклад
  `HDL-MHIOU.432`; кожен канал отримує платформу свого типу

**Сенсори та входи:**
- `dry_contact` - бінарні сенсори (контакти дверей/вікон)
- `multisensor` - температура, освітленість, вологість, рух і сухі контакти
- `universal_switch` - стани універсальних перемикачів як бінарні сенсори

**Клімат і HVAC:**
- `floor_heating` - канали теплої підлоги
- `ac` - контролери кондиціонерів

**Моторизовані:**
- `cover` - штори, жалюзі та ролети (відкрити, закрити, зупинити)
- `fan` - виходи вентиляторів (швидкість у відсотках або увімк./вимк.)

Модель має належати до типу пристрою; моделі перелічено в
[таблиці моделей у README](../../README.md#supported-models).

## Поєднання обох підходів

Обидва формати можна використовувати в одному списку, якщо кожну адресу
визначено один раз:

```yaml
buspro:
  devices:
    # Орієнтований на сутності: мультисенсор
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Орієнтований на пристрої: реле з каналами
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Важливо:** визначайте кожну адресу один раз. Якщо вона трапляється кілька
разів, у журнал записується попередження: записи, орієнтовані на сутності,
налаштовуються всі, а із записів, орієнтованих на пристрої, — лише останній. Не
визначайте той самий фізичний пристрій в обох форматах, у YAML і через UI або в
YAML, орієнтованому на пристрої, і в платформних записах, бо це створює
дублікати сутностей (у YAML пропускається лише адреса, яку також додано через
UI).

## Групування в реєстрі пристроїв

Обидва формати групують сутності під їхнім фізичним пристроєм у реєстрі
пристроїв Home Assistant:

- Пристрої ідентифікуються за адресою (наприклад, `2.5`), яка показується як
  серійний номер
- Усі канали та сутності адреси належать до цього пристрою
- Назва та модель пристрою беруться із запису YAML

### Приклад ієрархії реєстру пристроїв

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Розділення конфігурації на файли

Home Assistant може об'єднувати списки YAML з папки. Кожен файл у
`buspro_devices/` містить список пристроїв у будь-якому з форматів:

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

## Рекомендації

### Для формату, орієнтованого на сутності:
- Використовуйте його для значень сенсорів, коли потрібно вибрати окремі
  сутності та задати їхні `device_class`, одиницю виміру або зміщення
- Обирайте значення `object_id`, які хочете зберегти; вони стають ID сутностей

### Для формату, орієнтованого на пристрої:
- Використовуйте його для модулів виходів (реле, димери, жалюзі, вентилятори,
  клімат) і для конфігурації в системі контролю версій
- Вказуйте лише канали, які використовуєте; інші створюються вимкненими
- Тримайте один файл на кімнату або групу пристроїв

### Для обох:
- Не визначайте адресу в обох форматах або в YAML і через UI
- Нові пристрої найпростіше додавати через UI; використовуйте YAML, коли
  хочете зберігати конфігурацію у файлах
