# Dual-Mode YAML Configuration

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | 🇬🇧 English | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

The `buspro:` section of `configuration.yaml` lists physical devices under
`devices:` in two formats:

1. **Entity-centric** - a device with a list of `entities` (sensor values,
   motion, dry contacts of a multisensor or panel)
2. **Device-centric** - a device with a `device_type` and its `channels`, set up
   exactly like a device added in the UI

You can use **either format or both** in the same list. Add the gateway in the
UI first (**Settings > Devices & services > Add integration > HDL Buspro**);
the devices are set up through it. Restart Home Assistant after changing the
YAML.

Platform entries such as `light:` with `platform: buspro` are a third, older
format; see the [README](../../README.md#platform-configuration).

## Entity-Centric Format

Define the entities of a sensor device one by one. Only sensor and binary
sensor values are supported.

### Characteristics

- One entry per device, with a list of its entities
- Each entity needs `type`, `name` and `object_id` (the entity ID slug)
- Entity types: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` is taken from the model when omitted
- Entities are grouped under the device in the Device Registry

### Example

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

Optional entity keys: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (seconds, `0` = no polling) and `offset` (added to the
temperature).

## Device-Centric Format

Define a complete device with its channels. It creates the same entities, with
the same entity and unique IDs, as adding the device under **Configure > Add
device**.

### Characteristics

- One entry per physical module, all channels together
- Works for every device type and model in the catalog
- Channels that are not listed, or have `enabled: false`, are created as
  disabled entities
- If the same address is also added in the UI, the UI definition is used and a
  warning is logged

### Example

```yaml
buspro:
  devices:
    # Relay module with 8 channels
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

    # Dimmer module with 6 channels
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

This creates `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
and `light.hdl_light_guestroom_bra_door`. The other channels are disabled
entities named `switch.hdl_buspro_relay_2_4_3` … and
`light.hdl_buspro_dimmer_2_5_3` ….

## Device-Centric Channel Format Details

### Required Fields

```yaml
address: "2.5"                    # Device address (subnet.device)
name: "Device Name"               # Human-readable device name
model: "HDL-MD0602.432"           # Model from the catalog (see the README)
device_type: "dimmer"             # Must match the model's device type
```

### Optional Fields

```yaml
channels:                         # Without channels: every channel, named
                                  # "<device name> <channel>"
  - number: 1                     # Channel number (1-N) or capability name
    name: "Channel Name"          # Entity name; required for a listed channel
    enabled: true                 # false creates a disabled entity
    object_id: "hdl_light_guestroom_bra_window"   # Entity ID slug
    unique_id: "buspro-2.5-dimmer-1"              # Registry identity
```

Without `object_id` the entity ID is
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; without
`unique_id` it is `buspro-<address>-<device_type>-<channel>`, the same as for a
device added in the UI.

Channel numbers:
- Modules with a fixed channel count (relays, dimmers, dry contacts, floor
  heating, `HDL-MW02.431`): `1` to the model's channel count.
- Models with a configurable output count (`HDL-MWM45.431`, the generic fan
  outputs, `HDL Buspro Universal Switch`): only the listed numbers (1-64) are
  created.
- Multisensors and AC controllers use capability names: `temperature`,
  `illuminance`, `humidity`, `motion`, `dry_contact_1`, `dry_contact_2`, and
  `climate` for AC controllers.

## Supported Device Types

**Lighting:**
- `relay` - On/off outputs (`switch` entities)
- `dimmer` - Dimmable lights, 0-100 % (`light` entities)
- `mixed_output` - Modules with dimmer and relay channels, such as
  `HDL-MHIOU.432`; each channel gets the platform of its kind

**Sensors & Input:**
- `dry_contact` - Binary sensors (door/window contacts)
- `multisensor` - Temperature, illuminance, humidity, motion and dry contacts
- `universal_switch` - Universal switch states as binary sensors

**Climate & HVAC:**
- `floor_heating` - Floor heating channels
- `ac` - Air conditioning controllers

**Motorized:**
- `cover` - Curtains, blinds and shutters (open, close, stop)
- `fan` - Fan outputs (speed in percent, or on/off)

The model must belong to the device type; the
[README model table](../../README.md#supported-models) lists the models.

## Mixing Both Approaches

You can use both formats in the same list, as long as each address is defined
once:

```yaml
buspro:
  devices:
    # Entity-centric: multisensor
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Device-centric: relay with channels
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Important:** Define each address once. If it appears more than once, a
warning is logged: entity-centric entries are all set up, of device-centric
entries only the last one. Do not define the same physical device in both
formats, in YAML and in the UI, or in device-centric YAML and in platform
entries, because that creates duplicate entities (only an address also added
in the UI is skipped in YAML).

## Device Registry Grouping

Both formats group entities under their physical device in Home Assistant's
Device Registry:

- Devices are identified by their address (e.g., `2.5`), shown as the serial
  number
- All channels and entities of an address belong to that device
- The device name and model come from the YAML entry

### Example Device Registry Hierarchy

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Splitting the Configuration into Files

Home Assistant can merge YAML lists from a folder. Each file in
`buspro_devices/` holds a list of devices in either format:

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

## Best Practices

### For Entity-Centric:
- Use it for sensor values when you want to pick individual entities and set
  their `device_class`, unit or offset
- Choose `object_id` values you want to keep; they become the entity IDs

### For Device-Centric:
- Use it for output modules (relays, dimmers, covers, fans, climate) and for
  configuration kept in version control
- List only the channels you use; the others are created disabled
- Keep one file per room or device group

### For Both:
- Don't define an address in both formats, or in YAML and in the UI
- New devices are easiest to add in the UI; use YAML when you want the
  configuration in files
