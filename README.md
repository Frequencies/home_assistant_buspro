# HDL Buspro

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

## Languages

[![English](https://flagcdn.com/24x18/gb.png) English](README.md) |
[![Deutsch](https://flagcdn.com/24x18/de.png) Deutsch](docs/de/README.md) |
[![Français](https://flagcdn.com/24x18/fr.png) Français](docs/fr/README.md) |
[![Nederlands](https://flagcdn.com/24x18/nl.png) Nederlands](docs/nl/README.md) |
[![Español](https://flagcdn.com/24x18/es.png) Español](docs/es/README.md) |
[![Italiano](https://flagcdn.com/24x18/it.png) Italiano](docs/it/README.md) |
[![Русский](https://flagcdn.com/24x18/ru.png) Русский](docs/ru/README.md) |
[![Українська](https://flagcdn.com/24x18/ua.png) Українська](docs/uk/README.md) |
[![Беларуская](https://flagcdn.com/24x18/by.png) Беларуская](docs/be/README.md) |
[![Norsk](https://flagcdn.com/24x18/no.png) Norsk](docs/no/README.md)

# The HDL Buspro integration allows you to control your HDL Buspro system from Home Assistant.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Open **HACS > Integrations**.
2. Open the three-dot menu and select **Custom repositories**.
3. Add `https://github.com/Frequencies/home_assistant_buspro` with category
   **Integration**.
4. Search for **HDL Buspro**, open it, and select **Download**.
5. Restart Home Assistant when HACS requests it.

Future releases can then be installed from **HACS > Integrations**. Restart
Home Assistant after each integration update.

### Manual installation

1. Download the integration repository.
2. Copy its `custom_components/buspro` directory to
   `/config/custom_components/buspro` in Home Assistant.
3. Restart Home Assistant.

## First setup

### Gateway configuration
1. Open **Settings > Devices & services > Add integration** and select
   **HDL Buspro**.
2. Enter the gateway host and UDP ports. Port `6000` is the normal default.
3. Enter an unused Home Assistant Buspro address in `subnet.device` format.
   The default is `200.200`; it must not belong to another Buspro device.

### Adding devices
After gateway setup is complete:

1. Open **Settings > Devices & services > HDL Buspro > Configure**.
2. Choose **Add device** to add a Buspro physical module.
3. **Select the device type** (Relay, Dimmer, Curtain / cover controller, Floor
   heating module, Multisensor / panel sensor, etc.).
4. **Enter the device name** (e.g., "Living room lights"), the **Buspro
   address** in `subnet.device` format (e.g., `1.5`) and the **exact model**
   matching your hardware.
5. **Name each channel** — leave empty to disable a channel.
6. Select **Submit**.

Home Assistant automatically groups entities by physical module in the Device Registry.

**For UI and YAML configuration examples of all device types, see [DEVICE_EXAMPLES.md](docs/en/DEVICE_EXAMPLES.md).**

### Editing devices

To change an existing device, open **Configure > Edit device**. You can:
- Rename the device
- Rename, enable, or disable individual channels
- Change the model (which may change the channel count)
- Remove the device entirely

UI-managed devices support full editing. Legacy YAML devices can expose registry naming controls, but their protocol configuration must still be changed in YAML. Restart Home Assistant after changing YAML.

### Quick example: Adding a 4-channel relay module

1. Model: `HDL-MR0410.431` (4 relay channels)
2. Buspro address: `1.10`
3. Device name: "Room relays"
4. Channel names: "Ceiling light", "Wall lamp", "", "Fan"
5. Select **Submit**

Home Assistant creates one switch per named channel: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` and `switch.hdl_buspro_relay_1_10_4`, named
"Ceiling light", "Wall lamp" and "Fan". Channel 3 has no name, so it stays
disabled. Entity IDs can be renamed in Home Assistant.

For complete UI and YAML examples for all device types, see **[DEVICE_EXAMPLES.md](docs/en/DEVICE_EXAMPLES.md)**.

## Configuration Options

The buspro integration supports both **UI-based setup** and **YAML configuration**:

### UI Setup
The easiest way to add devices — see **[DEVICE_EXAMPLES.md](docs/en/DEVICE_EXAMPLES.md)** for step-by-step examples of all device types.

### YAML Configuration
Devices can also be listed under `buspro: devices:` in `configuration.yaml`,
in two formats that can be mixed:
- **Device-centric** — a device with its `device_type` and `channels`; set up
  exactly like a device added in the UI, with the same entity IDs
- **Entity-centric** — a sensor device with a list of `entities`
  (temperature, illuminance, humidity, motion, dry contacts)

The older platform entries (`light:` with `platform: buspro` …) are described
under [Platform YAML configuration](#platform-yaml-configuration-legacy).

**For complete YAML documentation, examples, and best practices, see [DUAL_MODE_YAML.md](docs/en/DUAL_MODE_YAML.md)** (also available in [Беларуская](docs/be/DUAL_MODE_YAML.md) | [Deutsch](docs/de/DUAL_MODE_YAML.md) | [Español](docs/es/DUAL_MODE_YAML.md) | [Français](docs/fr/DUAL_MODE_YAML.md) | [Italiano](docs/it/DUAL_MODE_YAML.md) | [Nederlands](docs/nl/DUAL_MODE_YAML.md) | [Norsk](docs/no/DUAL_MODE_YAML.md) | [Русский](docs/ru/DUAL_MODE_YAML.md) | [Українська](docs/uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Command confirmation

Devices defined as platform YAML entries can wait for the device to confirm
each command.

- **Without confirmation** (default): a command is sent once and Home
  Assistant shows the new state right away. Lights and fans resend a command
  once if the device has not answered within 0.8 s (`ack_retry_enabled`).
- **With confirmation:** the action waits until the device answers. A command
  counts as confirmed when the device sends its response for it: the channel
  response with success for lights, switches and fans, the curtain response
  for the commanded channel for covers, and the control response for AC
  panels and floor heating. Without an answer within `confirmation_timeout`
  the command is sent again, up to `confirmation_retries` more times. If it
  is still not confirmed, the action fails with an error in Home Assistant
  and the entity goes back to the last state the device reported.

Use it where a lost command matters: important loads, heating, or a bus with
interference.

### Configuration

Available for platform YAML `light`, `switch`, `cover`, `fan` and `climate`
entries (devices added in the UI or as device-centric YAML do not have these
options):

```yaml
light:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Critical Light"
        enable_confirmation: true
        confirmation_timeout: 5.0        # seconds
        confirmation_retries: 3          # extra attempts
```

**Parameters:**
- `enable_confirmation` (boolean, default: `false`) — Enable/disable confirmation
- `confirmation_timeout` (float, default: `5.0`) — Seconds to wait for each answer (0.1-60)
- `confirmation_retries` (integer, default: `3`) — Extra attempts after the first (0-10)

**Suggested settings:**
- Relay/Switch/Light/Fan: `timeout: 5.0`, `retries: 3`
- Cover/Curtain: `timeout: 10.0`, `retries: 2` (mechanical, slower)
- Climate: `timeout: 5.0`, `retries: 3`

For complete examples, see **[DEVICE_EXAMPLES.md](docs/en/DEVICE_EXAMPLES.md)**.

## Breaking changes in 2.2.0

Read this section before upgrading from 2.1.x.

> [!WARNING]
> This release changes device ownership, channel creation, panel event
> semantics, and the embedded Python constructor. Complete the upgrade
> checklist before removing legacy YAML.

1. **Installation-specific devices are no longer built into the integration.**
   Device addresses, names, channel assignments, and device counts now belong
   to config-entry options or the Home Assistant Device Registry. The device
   catalog contains hardware capabilities only.

2. **UI-managed relay modules use their physical channel count.**
   `HDL-MR1210.433` always exposes 12 channel slots and
   `HDL-MR1610.433` always exposes 16. An existing device cannot be reduced
   below its model's physical channel count.

3. **An empty channel name disables the channel.**
   Disabled channels are not instantiated, do not create protocol objects, and
   are marked disabled by the integration in the Entity Registry. Entering a
   name enables the channel again.

4. **The exact model controls generated entities.**
   A generic `HDL panel` has no known button count. Select the physical model
   to create button events. Changing a model reloads the config entry.

5. **Home Assistant has its own Buspro address.**
   Existing config entries migrate to `200.200`. This address must be unused on
   the Buspro network and can be changed under **Configure > Gateway settings**.

6. **Packet source IP is no longer hardcoded.**
   The integration derives it from the route to the configured gateway. A
   multi-interface Home Assistant host must route the gateway through the
   intended LAN interface.

7. **Panel action events are now decoded.**
   Automations consuming old raw action values should be checked. Events use
   `channel_on`, `channel_off`, `channel_level`, `scene`,
   `universal_switch_on`, or `universal_switch_off`, with target and summary
   attributes where they can be resolved.

8. **The embedded Python API changed.**
   Direct `pybuspro.Buspro` users must provide `client_address`; see
   [pybuspro/README.md](custom_components/buspro/pybuspro/README.md).

The integration still reads legacy YAML entities during migration. Do not keep
the same physical channel in both YAML and UI-managed configuration, because
that can create duplicate entities and duplicate protocol subscriptions.

## Upgrade checklist

1. Restart Home Assistant after replacing the custom component.
2. Open **Settings > Devices & services > HDL Buspro > Configure**.
3. Check the gateway host, ports, and unused Home Assistant Buspro address.
4. Open each physical device and select its exact model.
5. Check every relay channel name. Empty channels intentionally remain disabled.
6. Verify automations that consume panel action events.
7. Remove or comment migrated YAML entities only after their UI-managed
   replacements have retained the expected entity IDs.

## Gateway setup

Add **HDL Buspro** from **Settings > Devices & services** and configure:

- **Host**: HDL IP gateway host name or IPv4 address.
- **Port**: primary UDP port, normally `6000`.
- **UDP send/receive ports**: only change these for a nonstandard gateway.
- **Home Assistant Buspro address**: an unused `subnet.device` identity, such
  as the migration default `200.200`.

UDP has no connection handshake. Setup validates address resolution, routing,
and creation of the local receive socket without assuming that a device exists
at a hardcoded Buspro address.

## Device management

Open **Configure** on the integration and choose:

- **Gateway settings** to update network settings and client identity.
- **Add device** to select a device type, model, Buspro address, and channel or
  capability names.
- **Edit device** to rename channels, enable or disable channels, remove a
  UI-managed device, or correct the model of an existing registry device.

Physical addresses are shown in Home Assistant as the device serial number.
Entities belonging to one physical module are attached to the same Device
Registry entry.

## Supported models

| Model | Home Assistant support |
| --- | --- |
| `HDL-MBUS01IP.431` | Gateway device metadata |
| `HDL-MCLog.431` | Connectivity, firmware query, last seen, logic events |
| `HDL-MR0410.431` | 4 relay channels |
| `HDL-MR0810.432` | 8 relay channels |
| `HDL-MR1210.433` | 12 relay channels |
| `HDL-MR1610.433` | 16 relay channels |
| `HDL-MR0416.431` | 4 high-power relay channels |
| `HDL-MR0416C.431` | 4 high-power relay channels |
| `HDL-MR0416D.431` | 4 high-power relay channels |
| `HDL-MR0816.432` | 8 high-power relay channels |
| `HDL-MR0816C.232` | 8 high-power relay channels |
| `HDL-MR0816D.432` | 8 high-power relay channels |
| `HDL-MR1216.433` | 12 high-power relay channels |
| `HDL-MR1616.434` | 16 high-power relay channels |
| `HDL-MR1216D.433` | 12 high-power relay channels |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 high-current relay channels |
| `HDL-MD0206.432` | 2 dimmer channels |
| `HDL-MD0403.432` | 4 dimmer channels |
| `HDL-MD0602.432` | 6 dimmer channels |
| `HDL-MDT0203.433` | 2 trailing-edge dimmer channels |
| `HDL-MDT0203.532` | 2 trailing-edge dimmer channels |
| `HDL-MDT04015.433` | 4 trailing-edge dimmer channels |
| `HDL-MDT04015.532` | 4 trailing-edge dimmer channels |
| `HDL-MDT06015.433` | 6 trailing-edge dimmer channels |
| `HDL-MDT06015.533` | 6 trailing-edge dimmer channels |
| `HDL-MDLED0605.432` | 6 dimmer channels and diagnostics; settings per channel: low limit, high limit, max dimming, dimming curve |
| `HDL-MRDA0610.432` | 6 ballast-control dimmer channels |
| `HDL-MRDA0610.433` | 6 ballast-control dimmer channels |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 dimmer channels (1-2) and 10 relay channels (3-12) |
| `SB-DN-DALI64` | Up to 64 DALI channels; settings per channel (disabled by default, enable the ones you use): low limit, high limit, fail level, power-on level |
| `HDL-MS04.432` | 4 dry-contact channels |
| `HDL-MS24.232` | 24 dry-contact channels |
| `HDL-MSP02.4C` | Temperature, illuminance, motion; settings: PIR sensitivity, temperature and illuminance compensation, sensor enables, PIR LED, constant lighting |
| `HDL-MSP07M.4C` | Temperature, illuminance, humidity, motion, two contacts; settings: PIR sensitivity, temperature compensation, sensor and dry-contact enables, LEDs, constant lighting |
| `HDL-MS08M.4C` | Temperature, illuminance, motion |
| `HDL-MS12M.4C` | Temperature, illuminance, humidity, motion, two contacts |
| `HDL-MPTL3C.48` | Temperature and panel actions |
| `HDL-MPTL4C.48` | Temperature and panel actions; Granite settings: indicator brightness, eco mode, proximity, temperature / humidity compensation, temperature broadcast, displayed values, display accuracy, broadcast voltage, screensaver password, language |
| `HDL-MPTL4.460` | Temperature and panel actions |
| `HDL-MP4S/TILE.48` | Temperature, four button events, panel actions; settings: same as `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperature, two button events, panel actions; settings: indicator brightness / colors / RGB mode, backlight, eco mode, press times, min dimming, lock, wake up, proximity, temperature broadcast / compensation |
| `HDL-MP4B-A/TILE.48` | Temperature, four button events, panel actions; settings: same as `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperature, four button events, panel actions; settings: same as `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperature, two button events, panel actions |
| `HDL-MP4B.480` | Temperature, four button events, panel actions |
| `HDL-MPL8.431` | Temperature, eight button events, panel actions |
| `HDL-M/PT4.1` | Temperature, four button events, panel actions |
| `HDL-MFH04.432` | 4 floor-heating channels |
| `HDL-MFH06.432` | 6 floor-heating channels |
| `HDL-M/HVAC8.1` | AC climate entities |
| `HDL-MPED4.431` | AC climate entities |
| `HDL-MW02.431` | 2 curtain / cover channels |
| `HDL-MWM45.431` | Curtain / cover entities (configurable channels) |

Generic AC, curtain, variable-speed fan, on/off fan, universal-switch, and
panel profiles are also available. Their physical address and any configurable
output count are provided by the user; they are not installation inventory.

Some models are added via family mapping or generic protocol compatibility.
During integration startup, Buspro logs explicit model-support notes for those
models (for example, model-validated vs. family-mapped behavior) together with
detected physical addresses.

For legacy YAML devices, the integration now normalizes missing profiles using
catalog model metadata. Unknown models and unsupported profile strings are
reported as startup warnings, then fall back to generic `sensor_status`
behavior to keep the setup functional.

## Catalog maintenance helper

To compare the integration catalog with the maintained official HDL model list,
run:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

The helper reads `custom_components/buspro/catalog/official_models.json` and
prints:

- official models missing in `DEVICE_CATALOG`
- catalog models not present in the official list
- virtual integration-only generic models

Use strict mode for CI-style checks (non-zero exit when official models are
missing in the catalog):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Entity behavior

### Relays

One shared coordinator queries relay status once per physical module and
distributes the response to all enabled channel entities. Disabled channels do
not subscribe to or query the bus.

### Panels

Known button panels create one `event` entity per physical button, an `Action`
event, and a `Last action` sensor. UI button event entities represent received
physical Buspro button telegrams; they do not simulate a hardware press.

Panels with settings in the model table also get configuration entities
(numbers, switches and selects for brightness, colors, eco mode, press times
and so on), one diagnostic sensor per button with its name and targets, and
one text entity per button action holding its target list, for example
`2.5:4, 2.5:5=50` (`subnet.device:channel`, optional `=level`). Editing the
text rewrites the panel's targets, like the Button setting tab of HDL Buspro
Setup Tool. The `buspro.set_panel_button_target` and
`buspro.clear_panel_button_target` actions change single targets.

### Dimmers

Supported dimmers can expose connectivity, per-channel maximum brightness,
load type, and protocol-reported minimum brightness. `Not reported` means the
device returned the protocol sentinel rather than a usable value. Dimmers with
settings in the model table expose them as number and select entities, read
at startup and re-read after every confirmed write.

### Colour lights (RGB / RGBW)

Three or four channels of one dimmer that drive a colour LED strip can be
grouped into a single `light` with an RGB or RGBW colour picker. Enter the
channels in **Colour groups** on the channel step of the dimmer, in the order
red, green, blue (and white), separating groups with `;`, for example
`1, 2, 3; 4, 5, 6`. Grouped channels no longer have their own light. Each
colour is sent as a normal channel level, so any dimmer works. See
[DEVICE_EXAMPLES.md](docs/en/DEVICE_EXAMPLES.md#colour-lights-rgb--rgbw).

**DALI:** on an `SB-DN-DALI64`, a fixture that uses one DALI address per
colour (multi-channel DT6 drivers) is grouped the same way, with its DALI
channels. Fixtures that take colour or colour temperature on a single address
(DALI-2 DT8, e.g. behind an HDL-MDL64-BP.53) are not supported: the Buspro
colour command is not publicly documented. If you have such a controller,
open an **Unsupported device** issue with a `buspro.telegram` debug log of
setting a few colours and colour temperatures from HDL software.

### Multisensors

Multisensors with settings in the model table expose them as number and switch
entities (PIR sensitivity, compensation, sensor enables, LEDs, constant
lighting).

### Logic controller

`HDL-MCLog.431` exposes read-only connectivity, firmware version, last seen,
and logic event entities. Some firmware does not answer the standard firmware
query; in that case the firmware entity remains unavailable. Logic blocks are
not writable because changing them can overwrite controller programming.

## Services

With more than one Buspro gateway, add `gateway` to a service call: the
config entry ID, its title, the gateway host, or `yaml`. A call that could
go to several gateways is rejected and sends nothing. Panel services find the
gateway of the panel by themselves when only one has it.

- `buspro.activate_scene` — run a scene: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — set a universal switch: `address`,
  `switch_number`, `status` (`1` on, `0` off).
- `buspro.send_message` — send a raw telegram: `address`, `operate_code`
  (two bytes), `payload` (list of bytes).
- `buspro.set_panel_button_target` — set one target of a panel button:
  `address`, `button`, `action` (`first`/`second`), `position` (1-based;
  without it the target is added at the end), `target_address`, `channel`,
  `level` (default 100).
- `buspro.clear_panel_button_target` — remove the target at `position` (later
  targets move up), or without `position` all targets of that action.

`buspro.send_message` sends a raw protocol command and should only be used with
a verified HDL operation code and payload.

<a id="platform-yaml-configuration-legacy"></a>

## Platform YAML configuration (legacy)

Platform entries define single entities under the Home Assistant domains
(`light`, `switch`, `cover`, `fan`, `climate`, `sensor`, `binary_sensor`) while
the gateway is managed in the UI.

**Note**: New devices should use **Configure > Add device** or
[device-centric YAML](docs/en/DUAL_MODE_YAML.md), which group the entities
under their device and use the model's capabilities. Platform entries are
useful for:
- Devices with non-standard or legacy profiles
- Migration from older Buspro integrations
- The [command confirmation](#command-confirmation) options, which only
  platform entries have

### YAML syntax example

Add to your `configuration.yaml`:

```yaml
light:
  - platform: buspro
    running_time: 2              # default transition, seconds
    devices:
      "1.5.1":
        name: "Ceiling light"
      "1.5.2":
        name: "Wall lamp"
        dimmable: false
        running_time: 0

switch:
  - platform: buspro
    devices:
      "1.6.3":
        name: "Pump"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living room curtain"
        invert: false

fan:
  - platform: buspro
    devices:
      "1.7.1":
        name: "Bathroom fan"
        dimmable: false

climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Bedroom AC"
        type: ac
      - address: "3.2"
        name: "Bathroom floor"
        type: floor_heating
        preset_modes: [home, away, sleep]
        relay_address: "1.6.4"

sensor:
  - platform: buspro
    devices:
      - address: "1.20"
        name: "Hall temperature"
        type: temperature

binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20"
        name: "Hall motion"
        type: motion
      - address: "1.21.5"
        name: "Scene switch 5"
        type: universal_switch
```

### Platform configuration

`light`, `switch`, `cover` and `fan` take a `devices` mapping keyed by
`subnet.device.channel` (for example `"1.5.2"`). `climate`, `sensor` and
`binary_sensor` take a `devices` list whose items have an `address`.

| Platform | Options |
| --- | --- |
| `light`, `fan` | Platform: `running_time` (default transition, seconds), `ack_retry_enabled` (default `true`). Device: `name`, `running_time`, `dimmable` (default `true`), `ack_retry_enabled`. |
| `switch` | Device: `name`. |
| `cover` | Device: `name`, `invert` (swap open and close). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` default, or `ac`), `floor_heating_device_type` (`dlp` or `module`), `channel` (1-6, module channel), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` of the heating relay, for the heating/idle state), `min_temp`, `max_temp`, `precision` (`1`, `0.5` or `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (sensor profile, e.g. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (seconds, `0` = no polling). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, or `universal_switch`, `single_channel`, `dry_contact` with `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

All devices also accept `object_id` (entity ID slug) and `unique_id`;
`light`, `switch`, `cover`, `fan` and `climate` accept the
[command confirmation](#command-confirmation) options.

## Development

### Run the test suites

The tests run without Home Assistant installed (they use lightweight stubs).
Each file runs as its own script, as CI does; from the repository root:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` covers the `pybuspro` library: telegram parsing,
settings protocols, command confirmation and transport. `tests/buspro_integration/`
covers the Home Assistant side: config flow, setup, platforms, services, the
device catalog and YAML normalization.
