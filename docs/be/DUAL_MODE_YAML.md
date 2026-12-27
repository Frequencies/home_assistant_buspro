# Двухрэжымная канфігурацыя YAML

🇧🇾 Беларуская | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

Раздзел `buspro:` у `configuration.yaml` змяшчае спіс фізічных прылад у
`devices:` у двух фарматах:

1. **Па сутнасцях** - прылада са спісам `entities` (значэнні датчыкаў, рух,
   сухія кантакты мультысэнсара або панэлі)
2. **Па прыладах** - прылада з `device_type` і яе `channels`, якая наладжваецца
   гэтак жа, як прылада, дададзеная праз UI

У адным спісе можна выкарыстоўваць **любы з фарматаў або абодва**. Спачатку
дадайце шлюз праз UI (**Налады > Прылады і службы > Дадаць інтэграцыю > HDL
Buspro**); прылады наладжваюцца праз яго. Пасля змянення YAML перазапусціце
Home Assistant.

Запісы платформаў, напрыклад `light:` з `platform: buspro`, — гэта трэці,
старэйшы фармат; глядзіце [README](../../README.md#platform-configuration).

## Фармат па сутнасцях

Апішыце сутнасці прылады-датчыка па адной. Падтрымліваюцца толькі значэнні
датчыкаў і бінарных датчыкаў.

### Характарыстыкі

- Адзін запіс на прыладу са спісам яе сутнасцей
- Кожнай сутнасці патрэбныя `type`, `name` і `object_id` (slug ідэнтыфікатара сутнасці)
- Тыпы сутнасцей: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- Калі `profile` не ўказаны, ён бярэцца з мадэлі
- Сутнасці групуюцца пад прыладай у рэестры прылад

### Прыклад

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

Неабавязковыя ключы сутнасці: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (секунды, `0` = без апытання) і `offset` (дадаецца да
тэмпературы).

## Фармат па прыладах

Апішыце поўную прыладу з яе каналамі. Ствараюцца тыя самыя сутнасці, з тымі
самымі ідэнтыфікатарамі сутнасцей і ўнікальнымі ідэнтыфікатарамі, што і пры
дадаванні прылады ў **Наладзіць > Дадаць прыладу**.

### Характарыстыкі

- Адзін запіс на фізічны модуль, усе каналы разам
- Працуе для кожнага тыпу прылады і кожнай мадэлі з каталога
- Каналы, якіх няма ў спісе або якія маюць `enabled: false`, ствараюцца як
  адключаныя сутнасці
- Калі той самы адрас дададзены і праз UI, выкарыстоўваецца апісанне з UI, а ў
  журнал запісваецца папярэджанне

### Прыклад

```yaml
buspro:
  devices:
    # Модуль рэле з 8 каналамі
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

    # Модуль дымера з 6 каналамі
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

Гэта стварае `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
і `light.hdl_light_guestroom_bra_door`. Астатнія каналы — адключаныя
сутнасці з ідэнтыфікатарамі `switch.hdl_buspro_relay_2_4_3` … і
`light.hdl_buspro_dimmer_2_5_3` ….

## Падрабязнасці фармату каналаў па прыладах

### Абавязковыя палі

```yaml
address: "2.5"                    # Адрас прылады (subnet.device)
name: "Device Name"               # Зразумелая назва прылады
model: "HDL-MD0602.432"           # Мадэль з каталога (глядзіце README)
device_type: "dimmer"             # Павінен адпавядаць тыпу прылады мадэлі
```

### Неабавязковыя палі

```yaml
channels:                         # Без channels: усе каналы з назвамі
                                  # "<назва прылады> <канал>"
  - number: 1                     # Нумар канала (1-N) або назва магчымасці
    name: "Channel Name"          # Назва сутнасці; абавязковая для канала ў спісе
    enabled: true                 # false стварае адключаную сутнасць
    object_id: "hdl_light_guestroom_bra_window"   # Slug ідэнтыфікатара сутнасці
    unique_id: "buspro-2.5-dimmer-1"              # Ідэнтычнасць у рэестры
```

Без `object_id` ідэнтыфікатар сутнасці мае выгляд
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; без
`unique_id` ён мае выгляд `buspro-<address>-<device_type>-<channel>`, як і для
прылады, дададзенай праз UI.

Нумары каналаў:
- Модулі з фіксаванай колькасцю каналаў (рэле, дымеры, сухія кантакты, цёплая
  падлога, `HDL-MW02.431`): ад `1` да колькасці каналаў мадэлі.
- Мадэлі з наладжвальнай колькасцю выхадаў (`HDL-MWM45.431`, агульныя
  вентылятарныя выхады, `HDL Buspro Universal Switch`): ствараюцца толькі
  нумары са спісу (1-64).
- Мультысэнсары і кантролеры кандыцыянераў выкарыстоўваюць назвы магчымасцей:
  `temperature`, `illuminance`, `humidity`, `motion`, `dry_contact_1`,
  `dry_contact_2`, а для кантролераў кандыцыянераў — `climate`.

## Падтрымоўваныя тыпы прылад

**Асвятленне:**
- `relay` - Выхады ўкл./выкл. (сутнасці `switch`)
- `dimmer` - Святло з рэгуляваннем яркасці, 0-100 % (сутнасці `light`)
- `mixed_output` - Модулі з каналамі дымера і рэле, напрыклад
  `HDL-MHIOU.432`; кожны канал атрымлівае платформу свайго віду

**Датчыкі і ўваходы:**
- `dry_contact` - Бінарныя датчыкі (кантакты дзвярэй/вокнаў)
- `multisensor` - Тэмпература, асветленасць, вільготнасць, рух і сухія кантакты
- `universal_switch` - Станы ўніверсальных перамыкачоў як бінарныя датчыкі

**Клімат і HVAC:**
- `floor_heating` - Каналы цёплай падлогі
- `ac` - Кантролеры кандыцыянераў

**З маторамі:**
- `cover` - Шторы, жалюзі і ролеты (адкрыць, закрыць, спыніць)
- `fan` - Вентылятарныя выхады (хуткасць у працэнтах або ўкл./выкл.)

Мадэль павінна адпавядаць тыпу прылады; мадэлі пералічаны ў
[табліцы мадэляў у README](../../README.md#supported-models).

## Спалучэнне абодвух падыходаў

Абодва фарматы можна выкарыстоўваць у адным спісе, калі кожны адрас апісаны
адзін раз:

```yaml
buspro:
  devices:
    # Па сутнасцях: мультысэнсар
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Па прыладах: рэле з каналамі
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Важна:** Апісвайце кожны адрас адзін раз. Калі ён сустракаецца больш за адзін
раз, у журнал запісваецца папярэджанне: запісы па сутнасцях наладжваюцца ўсе, а
з запісаў па прыладах — толькі апошні. Не апісвайце адну і тую ж фізічную
прыладу ў абодвух фарматах, у YAML і праз UI або ў YAML па прыладах і ў
запісах платформаў, бо гэта стварае дублікаты сутнасцей (у YAML прапускаецца
толькі адрас, які дададзены і праз UI).

## Групаванне ў рэестры прылад

Абодва фарматы групуюць сутнасці пад іх фізічнай прыладай у рэестры прылад
Home Assistant:

- Прылады ідэнтыфікуюцца па адрасе (напрыклад, `2.5`), які паказваецца як
  серыйны нумар
- Усе каналы і сутнасці аднаго адраса належаць гэтай прыладзе
- Назва і мадэль прылады бяруцца з запісу YAML

### Прыклад іерархіі ў рэестры прылад

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Падзел канфігурацыі на файлы

Home Assistant можа аб'ядноўваць спісы YAML з каталога. Кожны файл у
`buspro_devices/` змяшчае спіс прылад у любым з фарматаў:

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

## Рэкамендацыі

### Для фармату па сутнасцях:
- Выкарыстоўвайце яго для значэнняў датчыкаў, калі хочаце выбраць асобныя
  сутнасці і задаць іх `device_class`, адзінку вымярэння або карэкцыю
- Выбірайце значэнні `object_id`, якія хочаце захаваць; яны становяцца
  ідэнтыфікатарамі сутнасцей

### Для фармату па прыладах:
- Выкарыстоўвайце яго для модуляў выхадаў (рэле, дымеры, жалюзі, вентылятары,
  клімат) і для канфігурацыі, якая захоўваецца ў сістэме кантролю версій
- Пералічвайце толькі каналы, якімі карыстаецеся; астатнія ствараюцца адключанымі
- Трымайце адзін файл на пакой або групу прылад

### Для абодвух:
- Не апісвайце адрас у абодвух фарматах або ў YAML і праз UI
- Новыя прылады прасцей за ўсё дадаваць праз UI; выкарыстоўвайце YAML, калі
  хочаце мець канфігурацыю ў файлах
