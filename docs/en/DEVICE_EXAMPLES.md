# HDL Buspro Device Configuration Examples
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | 🇬🇧 English | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

This guide gives UI and YAML examples for every device type of the HDL Buspro
integration.

**Table of Contents:**
- [Configuration formats](#configuration-formats)
- [Command confirmation](#command-confirmation)
- [Relay Devices](#relay-devices)
- [Dimmer Devices](#dimmer-devices)
- [Cover Devices](#cover-devices)
- [Fan Devices](#fan-devices)
- [Climate Devices](#climate-devices)
- [Sensor Devices](#sensor-devices)
- [Binary Sensor Devices](#binary-sensor-devices)
- [Complex Multi-Device Example](#complex-multi-device-example)
- [Tips & Best Practices](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Configuration formats

Add the gateway in the UI first (**Settings > Devices & services > Add
integration > HDL Buspro**). Devices can then be added in three ways:

- **UI** — **Configure > Add device**. Recommended for new devices.
- **Device-centric YAML** — a `buspro: devices:` entry with `device_type` and
  `channels`. It is set up exactly like a device added in the UI, with the
  same entity IDs. See [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **Platform YAML** (legacy) — `light:`, `switch:`, `sensor:` … entries with
  `platform: buspro`, one entity per entry. Needed for the
  [command confirmation](#command-confirmation) options.

A channel whose name is empty (UI), or that is missing or has
`enabled: false` (device-centric YAML), is created as a disabled entity.

Entity IDs of UI and device-centric devices are
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, for example
`switch.hdl_buspro_relay_1_10_1`. You can rename them in Home Assistant, or set
`object_id` per channel in YAML.

---

<a id="command-confirmation"></a>

## Command confirmation

With confirmation enabled, an action waits until the device answers the
command. Without an answer within `confirmation_timeout` the command is sent
again, up to `confirmation_retries` more times; then the action fails with an
error and the entity returns to the last state the device reported. Without
confirmation (the default) a command is sent once and Home Assistant shows the
new state right away. See the [README](../../README.md#command-confirmation)
for what counts as an answer.

The options are available for platform YAML `light`, `switch`, `cover`, `fan`
and `climate` devices.

### For a Critical Relay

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

### For Multiple Critical Devices

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Critical - wait for the dimmer to confirm
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Non-critical - default, no confirmation
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Longer for mechanical devices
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

### Configuration Parameters

| Parameter | Type | Default | Range | Purpose |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Enable/disable confirmation |
| `confirmation_timeout` | float | `5.0` | 0.1-60 seconds | Wait for each answer |
| `confirmation_retries` | integer | `3` | 0-10 | Extra attempts after the first |

### Device Type Recommendations

| Device Type | Timeout | Retries | Notes |
|------------|---------|---------|-------|
| Relay/Switch | 5.0s | 3 | Fast electronic device |
| Light/Dimmer | 5.0s | 3 | Fast electronic device |
| Fan | 5.0s | 3 | Fast electronic device |
| Cover/Curtain | 10.0s | 2 | Mechanical device, slower |
| Climate AC | 5.0s | 3 | Electronic device |
| Floor Heating | 5.0s | 3 | Reads the status before each change |

---

<a id="relay-devices"></a>

## Relay Devices

Relay channels are on/off outputs for lighting, fans and other loads. Each
channel becomes a `switch` entity.

**Supported Models:**
- `HDL-MR0410.431` - 4 relay channels
- `HDL-MR0810.432` - 8 relay channels
- `HDL-MR1210.433` - 12 relay channels
- `HDL-MR1610.433` - 16 relay channels
- HDL high-power and high-current relay variants (MR0416, MR0816, MR1216, MR1616, MR0420C, etc.)

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Relay**
4. Device name: "Living Room Lights", Buspro address: `1.10`,
   model: **HDL-MR0410.431**
5. Name the channels:
   - Channel 1: "Ceiling Light"
   - Channel 2: "Table Lamp"
   - Channel 3: "Wall Sconce"
   - Channel 4: leave empty (disabled)
6. Select **Submit**

**Result:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (disabled)

### YAML Configuration Example

**Device-centric:**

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
      # channel 4 is not listed, so it is disabled
```

**Platform YAML:**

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

**Platform YAML with confirmation:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Critical device - enable confirmation
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Non-critical - default, no confirmation
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Longer timeout for an unreliable bus
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dimmer Devices

Dimmer channels set a brightness of 0-100 %. Each channel becomes a `light`
entity.

**Supported Models:**
- `HDL-MD0206.432` - 2 dimmer channels
- `HDL-MD0403.432` - 4 dimmer channels
- `HDL-MD0602.432` - 6 dimmer channels
- HDL trailing-edge dimmers (MDT0203, MDT04015, MDT06015, etc.)
- `HDL-MDLED0605.432` - 6 dimmer channels with diagnostics and channel settings
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - mixed modules: channels 1-2 are dimmers
  (`light`), channels 3-12 relays (`switch`); device type
  **Mixed dimmer / relay module**

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Dimmer**
4. Device name: "Bedroom Dimmers", Buspro address: `1.5`,
   model: **HDL-MD0602.432**
5. Name the channels:
   - Channel 1: "Main Light"
   - Channel 2: "Bedside Left"
   - Channel 3: "Bedside Right"
   - Channels 4-6: leave empty (disabled)
6. Select **Submit**

**Result:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` to `_6` (disabled)

### YAML Configuration Example

**Device-centric:**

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
          enabled: false        # disabled although it has a name
```

**Platform YAML:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # default transition, seconds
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

### Colour lights (RGB / RGBW)

Group three (RGB) or four (RGBW) channels of a dimmer that drive one colour
LED strip. The group becomes one `light` with a colour picker; its channels
no longer have their own light.

**UI:** on the channel step of the dimmer, fill in **Colour groups** with the
channels in the order red, green, blue (and white). For an `HDL-MDLED0605.432`
at `1.40` with an RGBW strip on channels 1-4:

- Colour groups: `1, 2, 3, 4`

**Result:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", RGBW colour)
- `light.hdl_buspro_dimmer_1_40_5` and `_6` (plain dimmer channels)

Separate several groups with `;`, e.g. `1, 2, 3; 4, 5, 6` for two RGB strips.

**Device-centric YAML:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # red, green, blue, white
          name: "Under cabinet"
```

An invalid group (wrong size, unknown or reused channel) is skipped with a
warning in the log.

---

<a id="cover-devices"></a>

## Cover Devices

Cover channels drive motorized curtains, blinds and shutters (open, close,
stop; no position).

**Supported Models:**
- `HDL-MW02.431` - 2 curtain/cover channels
- `HDL-MWM45.431` - Curtain/cover outputs (enter the number of channels)

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Curtain / cover controller**
4. Device name: "Living Room Blinds", Buspro address: `2.10`,
   model: **HDL-MW02.431**
5. Name the channels:
   - Channel 1: "Windows"
   - Channel 2: "Patio Door"
6. Select **Submit**

**Result:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### YAML Configuration Example

**Device-centric:**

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

**Platform YAML:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # swap open and close
```

---

<a id="fan-devices"></a>

## Fan Devices

Fan outputs are dimmer or relay channels that drive a fan. A variable-speed
output sets the speed in percent; an on/off output only switches.

**Supported Models:**
- `HDL Buspro Variable-speed Fan Output` - generic variable-speed output
- `HDL Buspro On/Off Fan Output` - generic on/off output

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Fan output**
4. Device name: "Bathroom Exhaust Fan", Buspro address: `3.5`,
   model: **HDL Buspro Variable-speed Fan Output**, number of channels: `1`
5. Name channel 1: "Main Fan"
6. Select **Submit**

**Result:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", speed in percent)

### YAML Configuration Example

**Device-centric:**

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

**Platform YAML:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # on/off only
```

---

<a id="climate-devices"></a>

## Climate Devices

Climate devices control AC panels and floor heating.

**Supported Models:**
- `HDL-MFH04.432` - 4 floor heating channels
- `HDL-MFH06.432` - 6 floor heating channels
- `HDL-M/HVAC8.1` - AC climate control
- `HDL-MPED4.431` - AC climate control
- `HDL Buspro AC Controller` - generic AC profile

### UI Configuration Example - AC Unit

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **AC controller**
4. Device name: "Living Room AC", Buspro address: `3.1`,
   model: **HDL-M/HVAC8.1**
5. Keep the suggested name of the **Climate** capability
6. Select **Submit**

**Result:**
- `climate.hdl_buspro_ac_3_1_climate` (target temperature, cooling, on/off)

### UI Configuration Example - Floor Heating

**Steps:**
1. Device type: **Floor heating module**
2. Device name: "Master Bedroom Floor Heating", Buspro address: `4.2`,
   model: **HDL-MFH06.432**
3. Name channel 1 "Zone 1" and channel 2 "Zone 2"; leave 3-6 empty
4. Select **Submit**

**Result:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` to `_6` (disabled)

### YAML Configuration Example

**Device-centric:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # no channels: the climate capability is created with a default name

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

**Platform YAML:**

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
        relay_address: "1.6.4"    # heating relay, shows heating / idle
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Sensor Devices

Multisensors report temperature, illuminance, humidity and motion; some also
have two dry contacts.

**Supported Models:**
- `HDL-MSP02.4C` - Temperature, illuminance, motion
- `HDL-MSP07M.4C` - Temperature, illuminance, humidity, motion, 2 contacts
- `HDL-MS08M.4C` - Temperature, illuminance, motion
- `HDL-MS12M.4C` - Temperature, illuminance, humidity, motion, 2 contacts
- `HDL-MCLog.431` - Logic controller (read-only diagnostics)
- Panel temperature sensors (MPTL, MP2B, MP4B, MPL8, etc.)

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Multisensor / panel sensor**
4. Device name: "Living Room Sensor", Buspro address: `2.5`,
   model: **HDL-MSP07M.4C**
5. Keep or change the suggested capability names; clear a name to disable it
6. Select **Submit**

**Result:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` and `_2`

### YAML Configuration Example

**Device-centric:**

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
      # dry_contact_2 is not listed, so it is disabled
```

**Entity-centric:**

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

**Platform YAML:**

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

## Binary Sensor Devices

Dry contact modules report on/off inputs, such as door and window contacts.

**Supported Models:**
- `HDL-MS04.432` - 4 dry contact channels
- `HDL-MS24.232` - 24 dry contact channels
- Multisensors with integrated contacts (MSP07M, MS12M, see
  [Sensor Devices](#sensor-devices))
- `HDL Buspro Universal Switch` - universal switch inputs (device type
  **Universal switch inputs**)

### UI Configuration Example

**Steps:**
1. Go to **Settings > Devices & services > HDL Buspro > Configure**
2. Choose **Add device**
3. Device type: **Dry contact module**
4. Device name: "Door & Window Sensors", Buspro address: `1.20`,
   model: **HDL-MS04.432**
5. Name the channels:
   - Channel 1: "Front Door"
   - Channel 2: "Garage Door"
   - Channel 3: "Living Room Window"
   - Channel 4: leave empty (disabled)
6. Select **Submit**

**Result:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (disabled)

### YAML Configuration Example

**Device-centric:**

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
        - number: 5            # universal switch number (1-64)
          name: "Night Mode"
```

**Platform YAML:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contact
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.switch number
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Complex Multi-Device Example

A complete device-centric configuration with several device types. The gateway
is added in the UI.

```yaml
# configuration.yaml
buspro:
  devices:
    # Relay module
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

    # Dimmer module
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

    # Curtains
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # AC panel
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Multisensor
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

    # Dry contacts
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

## Tips & Best Practices

### General Configuration

1. **Use the UI for new devices** - It needs no YAML and lets you rename,
   enable or disable channels and change the model later.

2. **Use device-centric YAML for configuration in version control** - It
   creates the same entities as the UI. Restart Home Assistant after editing
   YAML. If an address is also added in the UI, the UI definition is used.

3. **Address format** - Device addresses are `subnet.device` (for example
   `1.5`, `2.10`); platform YAML for single channels uses
   `subnet.device.channel`.

4. **Channel numbering** - Channels are numbered from 1. An empty name (UI), or
   a missing channel or `enabled: false` (device-centric YAML), creates a
   disabled entity.

5. **Device names** - Use descriptive, location-based names (for example
   "Living Room Lights" instead of "Relays"). This makes automations and scenes
   easier to understand.

6. **Object IDs** - In YAML, `object_id` is optional. It sets the entity ID
   slug; without it the integration generates one
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unique IDs** - Set `unique_id` only if you need to keep the registry
   identity of an existing entity, for example when moving it from another
   configuration.

### Command Confirmation Best Practices

8. **Start Conservative** - Leave confirmation disabled (default) and enable it
   only where needed:
   - Critical automation devices (emergency stops, main power)
   - Devices on an unreliable bus
   - Heating and climate devices where the state matters

9. **Monitor the bus** - Frequent confirmation failures point to bus or
   gateway problems. Consider:
   - Increasing `confirmation_timeout` (default 5.0 s)
   - Increasing `confirmation_retries` (default 3)
   - Investigating interference on the bus
   - Checking device power and wiring

10. **Latency** - With confirmation the action finishes only when the device
    answers, usually within a fraction of a second. Automations that wait for
    the action wait that long too.

11. **Device Type Considerations**:
    - **Mechanical devices** (covers, curtains): use a longer timeout (10 s)
      and fewer retries (2)
    - **Electronic devices** (relays, lights): the defaults work well (5 s, 3
      retries)
    - **Floor heating**: each change reads the current status first, so allow
      the default 5 s or more

12. **Testing Confirmation**:
    - Enable it on one non-critical device first
    - Check that actions succeed
    - Check the Home Assistant log for "did not confirm" errors
    - Then enable it on more devices

13. **Troubleshooting**:
    - **"did not confirm" errors**: check device power and the bus; increase
      the timeout or retries
    - **Actions too slow**: disable confirmation on non-critical devices
    - **Lost commands without errors**: enable confirmation to get an error
      when a device does not answer

For more on the YAML formats, see [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
