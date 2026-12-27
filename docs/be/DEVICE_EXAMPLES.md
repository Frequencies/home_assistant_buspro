# Прыклады канфігурацыі прылад HDL Buspro
🇧🇾 Беларуская | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

У гэтым кіраўніцтве ёсць прыклады UI і YAML для кожнага тыпу прылад інтэграцыі
HDL Buspro.

**Змест:**
- [Фарматы канфігурацыі](#configuration-formats)
- [Пацвярджэнне каманд](#command-confirmation)
- [Рэле](#relay-devices)
- [Дымеры](#dimmer-devices)
- [Жалюзі і шторы](#cover-devices)
- [Вентылятары](#fan-devices)
- [Кліматычныя прылады](#climate-devices)
- [Датчыкі](#sensor-devices)
- [Бінарныя датчыкі](#binary-sensor-devices)
- [Складаны прыклад з некалькімі прыладамі](#complex-multi-device-example)
- [Парады і рэкамендацыі](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Фарматы канфігурацыі

Спачатку дадайце шлюз праз UI (**Налады > Прылады і службы > Дадаць
інтэграцыю > HDL Buspro**). Пасля гэтага прылады можна дадаць трыма спосабамі:

- **UI** — **Наладзіць > Дадаць прыладу**. Рэкамендуецца для новых прылад.
- **YAML па прыладах** — запіс `buspro: devices:` з `device_type` і
  `channels`. Ён наладжваецца гэтак жа, як прылада, дададзеная праз UI, з тымі
  самымі ідэнтыфікатарамі сутнасцей. Глядзіце [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **YAML платформаў** (састарэлы) — запісы `light:`, `switch:`, `sensor:` … з
  `platform: buspro`, адна сутнасць на запіс. Патрэбны для опцый
  [пацвярджэння каманд](#command-confirmation).

Канал з пустой назвай (UI), а таксама канал, якога няма ў спісе або які мае
`enabled: false` (YAML па прыладах), ствараецца як адключаная сутнасць.

Ідэнтыфікатары сутнасцей прылад з UI і з YAML па прыладах маюць выгляд
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, напрыклад
`switch.hdl_buspro_relay_1_10_1`. Іх можна перайменаваць у Home Assistant або
задаць `object_id` для кожнага канала ў YAML.

---

<a id="command-confirmation"></a>

## Пацвярджэнне каманд

Калі пацвярджэнне ўключана, дзеянне чакае, пакуль прылада адкажа на каманду.
Калі адказу няма на працягу `confirmation_timeout`, каманда адпраўляецца
зноў, але не больш за `confirmation_retries` дадатковых разоў; пасля гэтага
дзеянне завяршаецца памылкай, а сутнасць вяртаецца да апошняга стану, пра які
паведаміла прылада. Без пацвярджэння (па змаўчанні) каманда адпраўляецца адзін
раз, і Home Assistant адразу паказвае новы стан. Што лічыцца адказам, глядзіце ў
[README](../../README.md#command-confirmation).

Опцыі даступныя для прылад `light`, `switch`, `cover`, `fan` і `climate` у YAML
платформаў.

### Для важнага рэле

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

### Для некалькіх важных прылад

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Важная - чакаць пацвярджэння ад дымера
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Неважная - па змаўчанні, без пацвярджэння
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Даўжэй для механічных прылад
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

### Параметры канфігурацыі

| Параметр | Тып | Па змаўчанні | Дыяпазон | Прызначэнне |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Уключыць/адключыць пацвярджэнне |
| `confirmation_timeout` | float | `5.0` | 0.1-60 секунд | Час чакання кожнага адказу |
| `confirmation_retries` | integer | `3` | 0-10 | Дадатковыя спробы пасля першай |

### Рэкамендацыі па тыпах прылад

| Тып прылады | Час чакання | Паўторы | Заўвагі |
|------------|---------|---------|-------|
| Рэле/перамыкач | 5.0s | 3 | Хуткая электронная прылада |
| Святло/дымер | 5.0s | 3 | Хуткая электронная прылада |
| Вентылятар | 5.0s | 3 | Хуткая электронная прылада |
| Жалюзі/шторы | 10.0s | 2 | Механічная прылада, павольнейшая |
| Кандыцыянер | 5.0s | 3 | Электронная прылада |
| Цёплая падлога | 5.0s | 3 | Перад кожнай зменай чытае стан |

---

<a id="relay-devices"></a>

## Рэле

Каналы рэле — гэта выхады ўкл./выкл. для асвятлення, вентылятараў і іншых
нагрузак. Кожны канал становіцца сутнасцю `switch`.

**Падтрымоўваныя мадэлі:**
- `HDL-MR0410.431` - 4 каналы рэле
- `HDL-MR0810.432` - 8 каналаў рэле
- `HDL-MR1210.433` - 12 каналаў рэле
- `HDL-MR1610.433` - 16 каналаў рэле
- Варыянты магутных і сільнатокавых рэле HDL (MR0416, MR0816, MR1216, MR1616, MR0420C і г.д.)

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Рэле**
4. Назва прылады: "Living Room Lights", Buspro-адрас: `1.10`,
   мадэль: **HDL-MR0410.431**
5. Дайце назвы каналам:
   - Канал 1: "Ceiling Light"
   - Канал 2: "Table Lamp"
   - Канал 3: "Wall Sconce"
   - Канал 4: пакіньце пустым (адключаны)
6. Выберыце **Адправіць**

**Вынік:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (адключаны)

### Прыклад канфігурацыі YAML

**Па прыладах:**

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
      # канала 4 няма ў спісе, таму ён адключаны
```

**YAML платформаў:**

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

**YAML платформаў з пацвярджэннем:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Важная прылада - уключыць пацвярджэнне
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Неважная - па змаўчанні, без пацвярджэння
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Даўжэйшы час чакання для ненадзейнай шыны
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Дымеры

Каналы дымера задаюць яркасць 0-100 %. Кожны канал становіцца сутнасцю
`light`.

**Падтрымоўваныя мадэлі:**
- `HDL-MD0206.432` - 2 каналы дымера
- `HDL-MD0403.432` - 4 каналы дымера
- `HDL-MD0602.432` - 6 каналаў дымера
- Дымеры HDL па задняму фронту (MDT0203, MDT04015, MDT06015 і г.д.)
- `HDL-MDLED0605.432` - 6 каналаў дымера з дыягностыкай і наладамі каналаў
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - змешаныя модулі: каналы 1-2 — дымеры
  (`light`), каналы 3-12 — рэле (`switch`); тып прылады
  **Змешаны модуль дымер / рэле**

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Дымер**
4. Назва прылады: "Bedroom Dimmers", Buspro-адрас: `1.5`,
   мадэль: **HDL-MD0602.432**
5. Дайце назвы каналам:
   - Канал 1: "Main Light"
   - Канал 2: "Bedside Left"
   - Канал 3: "Bedside Right"
   - Каналы 4-6: пакіньце пустымі (адключаныя)
6. Выберыце **Адправіць**

**Вынік:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- з `light.hdl_buspro_dimmer_1_5_4` па `_6` (адключаныя)

### Прыклад канфігурацыі YAML

**Па прыладах:**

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
          enabled: false        # адключаны, хоць мае назву
```

**YAML платформаў:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # пераход па змаўчанні, секунды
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

### Каляровыя свяцільні (RGB / RGBW)

Аб'яднайце тры (RGB) або чатыры (RGBW) каналы дымера, якія кіруюць адной
каляровай святлодыёднай стужкай. Група становіцца адным `light` з выбарам
колеру; яе каналы больш не маюць уласнага свяцільні.

**Інтэрфейс:** на кроку каналаў дымера запоўніце **Каляровыя групы (RGB / RGBW)**
каналамі ў парадку чырвоны, зялёны, сіні (і белы). Для `HDL-MDLED0605.432` з
адрасам `1.40` і стужкай RGBW на каналах 1-4:

- Каляровыя групы: `1, 2, 3, 4`

**Вынік:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", колер RGBW)
- `light.hdl_buspro_dimmer_1_40_5` і `_6` (звычайныя каналы дымера)

Некалькі груп раздзяляюцца сімвалам `;`, напрыклад `1, 2, 3; 4, 5, 6` для двух
RGB-стужак.

**Па прыладах:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # чырвоны, зялёны, сіні, белы
          name: "Under cabinet"
```

Недапушчальная група (няправільны памер, невядомы або паўторна выкарыстаны
канал) прапускаецца з папярэджаннем у журнале.

---

<a id="cover-devices"></a>

## Жалюзі і шторы

Каналы жалюзі кіруюць маторнымі шторамі, жалюзі і ролетамі (адкрыць, закрыць,
спыніць; без пазіцыі).

**Падтрымоўваныя мадэлі:**
- `HDL-MW02.431` - 2 каналы штор / жалюзі
- `HDL-MWM45.431` - Выхады штор / жалюзі (увядзіце колькасць каналаў)

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Кантролер жалюзі / засланак**
4. Назва прылады: "Living Room Blinds", Buspro-адрас: `2.10`,
   мадэль: **HDL-MW02.431**
5. Дайце назвы каналам:
   - Канал 1: "Windows"
   - Канал 2: "Patio Door"
6. Выберыце **Адправіць**

**Вынік:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Прыклад канфігурацыі YAML

**Па прыладах:**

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

**YAML платформаў:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # памяняць месцамі адкрыццё і закрыццё
```

---

<a id="fan-devices"></a>

## Вентылятары

Вентылятарныя выхады — гэта каналы дымера або рэле, якія кіруюць
вентылятарам. Выхад з рэгуляваннем хуткасці задае хуткасць у працэнтах; выхад
укл./выкл. толькі ўключае і выключае.

**Падтрымоўваныя мадэлі:**
- `HDL Buspro Variable-speed Fan Output` - агульны выхад з рэгуляваннем хуткасці
- `HDL Buspro On/Off Fan Output` - агульны выхад укл./выкл.

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Вентылятарны выхад**
4. Назва прылады: "Bathroom Exhaust Fan", Buspro-адрас: `3.5`,
   мадэль: **HDL Buspro Variable-speed Fan Output**, колькасць каналаў: `1`
5. Дайце назву каналу 1: "Main Fan"
6. Выберыце **Адправіць**

**Вынік:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", хуткасць у працэнтах)

### Прыклад канфігурацыі YAML

**Па прыладах:**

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

**YAML платформаў:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # толькі ўкл./выкл.
```

---

<a id="climate-devices"></a>

## Кліматычныя прылады

Кліматычныя прылады кіруюць панэлямі кандыцыянераў і цёплай падлогай.

**Падтрымоўваныя мадэлі:**
- `HDL-MFH04.432` - 4 каналы цёплай падлогі
- `HDL-MFH06.432` - 6 каналаў цёплай падлогі
- `HDL-M/HVAC8.1` - кіраванне кандыцыянерам
- `HDL-MPED4.431` - кіраванне кандыцыянерам
- `HDL Buspro AC Controller` - агульны профіль кандыцыянера

### Прыклад канфігурацыі праз UI - кандыцыянер

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Кантролер кандыцыянера**
4. Назва прылады: "Living Room AC", Buspro-адрас: `3.1`,
   мадэль: **HDL-M/HVAC8.1**
5. Пакіньце прапанаваную назву магчымасці **Клімат**
6. Выберыце **Адправіць**

**Вынік:**
- `climate.hdl_buspro_ac_3_1_climate` (мэтавая тэмпература, ахаладжэнне, укл./выкл.)

### Прыклад канфігурацыі праз UI - цёплая падлога

**Крокі:**
1. Тып прылады: **Модуль цёплай падлогі**
2. Назва прылады: "Master Bedroom Floor Heating", Buspro-адрас: `4.2`,
   мадэль: **HDL-MFH06.432**
3. Дайце каналу 1 назву "Zone 1", а каналу 2 — "Zone 2"; каналы 3-6 пакіньце пустымі
4. Выберыце **Адправіць**

**Вынік:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- з `climate.hdl_buspro_floor_heating_4_2_3` па `_6` (адключаныя)

### Прыклад канфігурацыі YAML

**Па прыладах:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # без channels: магчымасць climate ствараецца з назвай па змаўчанні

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

**YAML платформаў:**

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
        relay_address: "1.6.4"    # рэле ацяплення, паказвае ацяпленне / прастой
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Датчыкі

Мультысэнсары паведамляюць тэмпературу, асветленасць, вільготнасць і рух;
некаторыя таксама маюць два сухія кантакты.

**Падтрымоўваныя мадэлі:**
- `HDL-MSP02.4C` - Тэмпература, асветленасць, рух
- `HDL-MSP07M.4C` - Тэмпература, асветленасць, вільготнасць, рух, 2 кантакты
- `HDL-MS08M.4C` - Тэмпература, асветленасць, рух
- `HDL-MS12M.4C` - Тэмпература, асветленасць, вільготнасць, рух, 2 кантакты
- `HDL-MCLog.431` - Лагічны кантролер (дыягностыка толькі для чытання)
- Датчыкі тэмпературы ў панэлях (MPTL, MP2B, MP4B, MPL8 і г.д.)

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Мультысэнсар / панэльны сэнсар**
4. Назва прылады: "Living Room Sensor", Buspro-адрас: `2.5`,
   мадэль: **HDL-MSP07M.4C**
5. Пакіньце або змяніце прапанаваныя назвы магчымасцей; ачысціце назву, каб адключыць магчымасць
6. Выберыце **Адправіць**

**Вынік:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` і `_2`

### Прыклад канфігурацыі YAML

**Па прыладах:**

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
      # dry_contact_2 няма ў спісе, таму ён адключаны
```

**Па сутнасцях:**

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

**YAML платформаў:**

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

## Бінарныя датчыкі

Модулі сухіх кантактаў паведамляюць стан уваходаў укл./выкл., напрыклад
кантактаў дзвярэй і вокнаў.

**Падтрымоўваныя мадэлі:**
- `HDL-MS04.432` - 4 каналы сухіх кантактаў
- `HDL-MS24.232` - 24 каналы сухіх кантактаў
- Мультысэнсары з убудаванымі кантактамі (MSP07M, MS12M, глядзіце
  [Датчыкі](#sensor-devices))
- `HDL Buspro Universal Switch` - уваходы ўніверсальнага перамыкача (тып прылады
  **Уваходы ўніверсальнага перамыкача**)

### Прыклад канфігурацыі праз UI

**Крокі:**
1. Адкрыйце **Налады > Прылады і службы > HDL Buspro > Наладзіць**
2. Выберыце **Дадаць прыладу**
3. Тып прылады: **Модуль сухіх кантактаў**
4. Назва прылады: "Door & Window Sensors", Buspro-адрас: `1.20`,
   мадэль: **HDL-MS04.432**
5. Дайце назвы каналам:
   - Канал 1: "Front Door"
   - Канал 2: "Garage Door"
   - Канал 3: "Living Room Window"
   - Канал 4: пакіньце пустым (адключаны)
6. Выберыце **Адправіць**

**Вынік:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (адключаны)

### Прыклад канфігурацыі YAML

**Па прыладах:**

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
        - number: 5            # нумар універсальнага перамыкача (1-64)
          name: "Night Mode"
```

**YAML платформаў:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.кантакт
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.нумар перамыкача
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Складаны прыклад з некалькімі прыладамі

Поўная канфігурацыя па прыладах з некалькімі тыпамі прылад. Шлюз дададзены
праз UI.

```yaml
# configuration.yaml
buspro:
  devices:
    # Модуль рэле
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

    # Модуль дымера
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

    # Панэль кандыцыянера
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Мультысэнсар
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

    # Сухія кантакты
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

## Парады і рэкамендацыі

### Агульная канфігурацыя

1. **Выкарыстоўвайце UI для новых прылад** - Ён не патрабуе YAML і дазваляе
   пазней перайменоўваць, уключаць і адключаць каналы, а таксама змяняць мадэль.

2. **Выкарыстоўвайце YAML па прыладах для канфігурацыі ў сістэме кантролю
   версій** - Ён стварае тыя самыя сутнасці, што і UI. Пасля змянення YAML
   перазапусціце Home Assistant. Калі адрас дададзены і праз UI, выкарыстоўваецца
   апісанне з UI.

3. **Фармат адраса** - Адрасы прылад маюць выгляд `subnet.device` (напрыклад,
   `1.5`, `2.10`); YAML платформаў для асобных каналаў выкарыстоўвае
   `subnet.device.channel`.

4. **Нумарацыя каналаў** - Каналы нумаруюцца з 1. Пустая назва (UI), а таксама
   канал, якога няма ў спісе, або `enabled: false` (YAML па прыладах) стварае
   адключаную сутнасць.

5. **Назвы прылад** - Выкарыстоўвайце зразумелыя назвы паводле месца (напрыклад,
   "Святло ў гасцёўні" замест "Рэле"). Так аўтаматызацыі і сцэны лягчэй
   зразумець.

6. **Object ID** - У YAML `object_id` неабавязковы. Ён задае slug
   ідэнтыфікатара сутнасці; без яго інтэграцыя стварае ідэнтыфікатар сама
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unique ID** - Задавайце `unique_id`, толькі калі трэба захаваць
   ідэнтычнасць наяўнай сутнасці ў рэестры, напрыклад пры пераносе з іншай
   канфігурацыі.

### Рэкамендацыі па пацвярджэнні каманд

8. **Пачынайце асцярожна** - Пакіньце пацвярджэнне адключаным (па змаўчанні) і
   ўключайце яго толькі там, дзе яно патрэбна:
   - Важныя прылады аўтаматызацыі (аварыйныя прыпынкі, галоўнае сілкаванне)
   - Прылады на ненадзейнай шыне
   - Прылады ацяплення і клімату, дзе стан мае значэнне

9. **Сачыце за шынай** - Частыя збоі пацвярджэння паказваюць на праблемы шыны
   або шлюза. Магчымыя крокі:
   - Павялічыць `confirmation_timeout` (па змаўчанні 5.0 с)
   - Павялічыць `confirmation_retries` (па змаўчанні 3)
   - Шукаць перашкоды на шыне
   - Праверыць сілкаванне і праводку прылад

10. **Затрымка** - З пацвярджэннем дзеянне завяршаецца толькі тады, калі
    прылада адкажа, звычайна за долю секунды. Аўтаматызацыі, якія чакаюць
    дзеянне, таксама чакаюць гэты час.

11. **Асаблівасці тыпаў прылад**:
    - **Механічныя прылады** (жалюзі, шторы): выкарыстоўвайце даўжэйшы час
      чакання (10 с) і менш паўтораў (2)
    - **Электронныя прылады** (рэле, святло): значэнні па змаўчанні добра
      падыходзяць (5 с, 3 паўторы)
    - **Цёплая падлога**: кожная змена спачатку чытае бягучы стан, таму
      пакіньце 5 с па змаўчанні або больш

12. **Праверка пацвярджэння**:
    - Спачатку ўключыце яго на адной неважнай прыладзе
    - Праверце, што дзеянні выконваюцца паспяхова
    - Праверце журнал Home Assistant на памылкі "did not confirm"
    - Потым уключыце яго на іншых прыладах

13. **Вырашэнне праблем**:
    - **Памылкі "did not confirm"**: праверце сілкаванне прылады і шыну;
      павялічце час чакання або колькасць паўтораў
    - **Дзеянні занадта павольныя**: адключыце пацвярджэнне на неважных прыладах
    - **Каманды губляюцца без памылак**: уключыце пацвярджэнне, каб атрымліваць
      памылку, калі прылада не адказвае

Больш пра фарматы YAML глядзіце ў [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
