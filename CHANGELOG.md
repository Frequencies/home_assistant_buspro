# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Per-unit AC capability limits.** An AC's supported HVAC modes and target
  temperature range can now be set per device, in the options flow (on the
  AC's device details step) or with `hvac_modes` / `min_temp` / `max_temp` in
  device-centric YAML. Left unset, a unit offers every mode and the
  pre-existing 16-30 °C range, exactly as before.
- **Wider bus-scan coverage.** The options flow's bus scan now also
  recognizes floor heating, dry contacts, sensors-in-one multisensors and AC
  panels as import candidates (previously only relays, dimmers, mixed
  outputs, universal switches and curtains were offered); a multisensor is
  matched to a conservative default model you can still correct afterwards.
  A discovered device's installer-configured name, when the module reports
  one, is now shown next to its address in the scan checklist and log.
  The **Scan bus for devices** menu entry now says it takes about 30 seconds.

### Fixed

- **Startup reads could leave lights, switches, covers, relays, universal
  switches, colour lights and the AC panel without data.** Each sent
  exactly one status read on startup, as floor heating used to; if a module
  did not answer it, the entity stayed empty until the next periodic poll.
  They now share the retry (up to five times, until the module answers)
  that floor heating was already fixed to use.

## [3.12.0] - 2026-12-28

### Added

- **Colour lights (RGB / RGBW).** Three or four channels of a dimmer can be
  grouped into one light with a colour picker, in the options flow (**Colour
  groups** on the channel step) or with `color_groups` in device-centric YAML.
  Each colour is sent as a normal channel level and a channel that does not
  answer is sent once more. Grouped channels no longer have their own light.
  On an `SB-DN-DALI64` this covers fixtures with one DALI address per colour;
  DALI-2 DT8 colour on a single address is not supported.
- Services accept `gateway` (config entry ID, title, host or `yaml`).
- The colour lights (RGB / RGBW) documentation and the `gateway` field of the
  services are translated into all ten languages.

### Fixed

- **Floor heating channels showed 5 °C as the current temperature.** A
  floor heating module broadcasts one temperature per sensor channel, and
  every channel took the last broadcast whatever its channel number, so
  another sensor of the module (5 °C) overwrote them. A channel now uses only
  the broadcast with its own channel number.
- **Floor heating channels could show no data until the next hourly poll.**
  Each channel sent a single status read at startup; if the module did not
  answer it, the entity stayed empty (the thermostat dial showed its lower
  limit) until the 60-minute poll. The startup read is now repeated, up to
  five times, until the module answers.
- **Services go to the gateway you mean.** They were bound to the gateway set
  up last, so with two gateways every call went through that one. A call that
  could go to several gateways is now rejected and sends nothing.
- **Telegrams from another gateway are ignored.** Every gateway listens on the
  same UDP port, so a second gateway, a neighbouring HDL site or HDL software
  on the LAN updated entities that shared a subnet/device number. Datagrams
  are accepted only from the configured gateway's IP; a broadcast gateway
  address keeps accepting every sender.
- **A frame relayed by two IP devices is handled once.** With a wired and a
  wireless gateway on one bus, a keypad press fired panel events twice.
- **Replies are routed by sender only.** A module's reply to the panel, sensor
  or logic module that commanded it was also delivered to that device, so its
  own channel state showed the other module's level.
- **Universal switch status.** A status reply for switch 5 overwrote switches
  1-5, and the switch reported "on" after any reply or after `set_off`.
- **YAML devices no longer attach to a disabled config entry.** Disabled and
  ignored entries are skipped when choosing the gateway that sets them up.

## [3.11.0] - 2026-12-27

### Added

- **Granite Display Panel settings for the HDL-MPTL4C.48**, decoded from an
  HDL Buspro Setup Tool capture (Basic information tab) and shown as
  configuration entities on the device. Granite panels use a parameter
  protocol (`0x2F02`..`0x2F05`) instead of the TILE.48 blocks:
  - numbers: indicator brightness (on), eco mode delay, proximity
    sensitivity, temperature compensation (-8..+8 °C), humidity compensation
    (-10..+10 %RH), temperature broadcast subnet / device;
  - switches: eco mode, proximity sensing, temperature broadcast, display of
    humidity and of the indoor temperature, broadcast voltage, screensaver
    password and universal password, the seven page enables (scene,
    lighting, shading, music, HVAC, floor heating, fresh air) and the three
    scene shortcut enables;
  - select: display language (Simplified / Traditional Chinese, lower and
    capital case English, Russian, French, Italian, Serbian, Spanish, Czech,
    Ukrainian, Turkish), temperature display accuracy (0.5 °C / 1 °C) and the four
    function shortcuts of the Page setting Overview tab;
  - sensors: humidity (polled every minute, the panel does not broadcast it)
    and the supply voltage (diagnostic);
  - text: the four digit screensaver password (hidden in the UI, but stored
    as the entity state).
  Values are read at startup and re-read after every confirmed write,
  including writes made by the Setup Tool. Not supported yet: the source type
  and bus address of the environment rows, the other environment rows
  (outdoor temperature, TVOC, CO2, PM2.5), the date and time display, the
  lighting and floor heating targets, the scene shortcut scenes and the Sleep
  group.

## [3.10.1] - 2026-12-27

### Fixed

- **Floor heating module channels showed a wrong current temperature.** The
  current temperature of a module channel is byte 9 of the status reply
  (`1C5F`) and of the status broadcast (`1C5D`); it was read from separate
  temperature requests instead, and the status broadcast was parsed with the
  wrong layout. Both now update the temperature, and the extra requests are
  no longer sent.
- **Writing a module channel's settings sent two extra bytes** that HDL Setup
  Tool does not send (one of them was the current temperature). The write
  now matches the Setup Tool frame.

## [3.10.0] - 2026-12-27

### Changed

- **An empty channel name now disables the channel for every device type.**
  This was only applied to relays, floor heating and the channels of mixed
  (MHIOU) modules; dimmers, covers, fans, dry contacts, universal switches
  and multisensor capabilities created every channel. **After updating**,
  entities of unnamed channels of those devices are disabled by the
  integration; name the channel under **Configure > Edit device** to enable
  it again. Entities you disabled yourself stay disabled. For device-centric
  YAML, `enabled: false` or a missing channel has the same effect.

### Fixed

- **Climate entities work again on Home Assistant before 2026.12.** 3.8.1
  switched to the `native_*` temperature properties, which older releases
  do not have, so climate entities failed to load there. Both the old and the
  `native_*` names are now provided; 2026.12 and later use the native ones
  without a deprecation warning.
- **The YAML options `enable_confirmation`, `confirmation_timeout` and
  `confirmation_retries` now work.** They were stored on the devices but
  never read. With confirmation enabled, a light, switch, fan, cover or
  climate command waits for the device's response, is resent on timeout,
  and the action fails with an error if the device never confirms. Off by
  default; nothing changes for configurations that do not set it.
- **Device-centric YAML devices now work.** A `buspro: devices:` entry with
  `device_type` (and optional `channels`) created no entities, and a single
  one made the whole sensor and binary_sensor platforms fail
  (`KeyError: 'entities'`). Such entries are now set up like devices added
  in the UI, with the same entity and unique IDs, through the first HDL
  Buspro gateway entry. If the same address is also added in the UI, the UI
  definition is used and a warning is logged.
- **`services.yaml` describes all services.** `activate_scene`,
  `set_universal_switch` and `send_message` had no name, description or
  field selectors in Home Assistant.
- **Floor heating changes made less than 4 seconds apart are no longer
  lost.** A change first reads the current status and writes it back from
  the reply; that read was dropped as a repeat of a recent read, so the
  write was never sent.

### Changed

- **Internal code reorganized; no behavioral changes.**
  - Entities share one lifecycle mixin (`entity.py`: attach to the physical
    device, state callbacks, staggered polling, teardown) and one registry
    helper instead of a copy per platform.
  - `__init__.py` is split into `module.py` (gateway connection),
    `services.py` and `schema.py`; `config_flow.py` keeps `ConfigFlow` and
    moves the options flow and helpers to `flow/`.
  - Dimmer, logic-controller and smart-panel code is grouped into `dimmer/`,
    `logic_controller/` and `panel/`.
  - Legacy YAML platform setup moves to `yaml_compat/<platform>.py`.
  - In `pybuspro/devices/`, `panel_settings.py` is split into `panel/`, the
    dimmer and sensor modules are grouped into `dimmer/` and `sensor/`.
  - Removed the unused `*_confirmable.py` device variants of pybuspro and
    their tests; confirmation is now part of the regular devices.
  - Tests are sorted into `buspro_protocol/` and `buspro_integration/`.

## [3.9.0] - 2026-12-27

### Added

- **Dimmer channel settings for the HDL-MDLED0605.432**, decoded from HDL
  Buspro Setup Tool captures and shown as configuration entities on the
  device, one set per channel:
  - numbers: low limit, high limit and max dimming (0-100 %);
  - select: dimming curve (Curve 1.0 / 1.5 / 2.0 / 3.0).
  Values are read at startup and re-read after every confirmed write,
  including writes made by the Setup Tool. The function type (Lighting /
  Switching) is not supported yet.
- **Dimmer channel settings for the SB-DN-DALI64**, decoded from Setup Tool
  captures: per-channel low limit, high limit, fail level and power-on level
  (0-100 %) as numbers. The module has no max dimming or curve. It answers a
  write after about 1.5 s with an "accepted" reply and announces completion
  later, which HDL Studio reports as a time out although the value is stored.
  Its 256 entities are disabled by default; enable the channels you use.

### Changed

- On the HDL-MDLED0605.432 the diagnostic *Minimum brightness* and
  *Channel N maximum brightness* sensors are replaced by the new low limit /
  high limit / max dimming numbers. The old sensors polled the limit block
  without the Setup Tool's type byte and would now misread the typed
  replies.

## [3.8.1] - 2026-12-27

### Fixed

- Climate entities now use `native_temperature_unit`,
  `native_current_temperature` and `native_target_temperature`, replacing
  the properties Home Assistant deprecated (removal in 2027.11).

## [3.8.0] - 2026-12-27

### Added

- **Smart-panel settings for the HDL TILE.48 panels** (MP2B, MP4B, MP4S,
  MP4B-A), decoded from HDL Buspro Setup Tool captures of an MP2B and an
  MP4B (MP4S and MP4B-A share the family and are enabled without a capture
  of their own) and shown as configuration entities on the device:
  - numbers: indicator brightness (off / on / eco), eco mode delay
    (10-99 s), temperature compensation (-8..+8 °C), backlight brightness
    (0-10), long press (0.3-25.0 s) and double click (0.1-2.0 s) time, min
    dimming brightness, proximity sensitivity, temperature broadcast target
    subnet / device;
  - switches: lock panel, eco mode, wake up and trigger, proximity sensing,
    broadcast temperature;
  - selects, per button: indicator RGB mode (no action / flash once / last
    status), on / off indicator color (black, red, green, blue, yellow,
    cyan, magenta, white; other colors set in the Setup Tool show as
    unknown) and button mode (Invalid, Single ON / OFF / ON/OFF,
    Combination ON / OFF / ON/OFF, Dblclick/Single, Dblclick/Combined,
    Momentary, Short / Long Press, Short Press / Long Jog).
  Every write is preceded by the same `0x354D` prelude the Setup Tool sends,
  waits for the panel's confirmation and is read back.
- **Button names and targets** (opcodes 0xE000-0xE00B): a diagnostic sensor
  per button whose state is the button name (Windows cp1251) and whose
  attributes list its targets (slot, subnet, device, channel, level, time),
  the button mode and how many targets that mode supports (Invalid 0,
  Combination 99, Dblclick / Short-Long modes 49 per action, others 1).
  In the two-action modes the second action's targets (slots 50 and up) are
  read too and tagged with an `action` (`single_click` / `double_click`,
  `combination`, `short_press` / `long_press` / `long_jog`).
- **Button targets can be edited.** Each panel button (up to four) gets a
  configuration text entity "Button N targets" holding the whole list as
  `subnet.device:channel` separated by commas, with an optional `=level`
  (100 is ON): `2.5:4, 2.5:5=50`. Editing it rewrites only the slots that
  changed and keeps the time of unchanged targets; an empty text removes all
  targets. The two-action modes also get "Button N second action targets"
  (unavailable otherwise). A target of another type or with a time is shown
  as `#` plus its raw bytes and is kept when the text is saved unchanged.
  Changing a button's mode reads its targets again.
- **Services `buspro.set_panel_button_target` and
  `buspro.clear_panel_button_target`** do the same for automations: `action`
  picks the first or second action, the first free position is used unless
  `position` is given, and clearing one target moves the later ones up. The
  target time (Param 3) is kept when replacing and 0:00 for new targets.
- **A panel's Action event and Last action sensor say which button caused a
  channel command.** The command's target (module, channel) is matched with
  the targets read from the panel: `button` and `button_name` are added to the
  attributes, plus `button_action` in the two-action modes. When several
  buttons control the same output only `buttons` (the list) is set. The
  sensor's state text is unchanged.

### Fixed

- **A panel's Button 1 / Button 2 events no longer stay "Unknown" when the
  keys send channel commands.** They only reacted to Universal Switch
  commands, but keys set up as single channel control (the Setup Tool
  default) send the command straight to the output. The button now fires
  `on` / `off` when such a command goes to one of its targets (read from the
  panel, so after the first read at startup) and no other button shares that
  output. A press that controls several outputs fires once. The event carries
  `channel` and, in the two-action modes, `button_action`.
- **Setup could fail with `_DeadlockError ... pybuspro.devices`** (and then
  `KeyError: 'buspro'` in the light / climate platforms). Config-entry setup
  and the platform modules imported the protocol library from different
  threads in opposite order. The integration now imports it once when the
  package loads. The hazard existed before; the new platform modules made it
  more likely.

## [3.7.0] - 2026-12-26

### Added

- **Multisensor settings for HDL-MSP02.4C and HDL-MSP07M.4C.** PIR
  sensitivity (%) and temperature compensation appear as configuration
  numbers on the device; the MSP02.4C also gets illuminance compensation.
  These are the values HDL Buspro Setup Tool edits (opcodes 0x1600-0x1603),
  with the same ranges: MSP02.4C -5..+5 °C and -100..+100 lx, MSP07M.4C
  -10..+10 °C.
- **Multisensor options as configuration switches** for the same models:
  sensor broadcast, enable temperature / brightness / PIR sensor, enable
  UV switch 1 / 2, logic status as condition and PIR LED; the MSP07M.4C also
  gets enable dry contact 1 / 2 and the working status LED (opcodes
  0x161C-0x161F, 0x16B3-0x16B6, 0xDB3C-0xDB3F).
- **Constant lighting on the HDL-MSP02.4C and HDL-MSP07M.4C** (opcodes
  0x16A9-0x16AC): an on/off switch plus target value (0-5000 lx), control
  cycle (0.1-5.0 s), minimum dimming brightness, KP and KI (1-100 %).
- Every settings write waits for the sensor's confirmation and is then read
  back; changes made in HDL Buspro Setup Tool are picked up too.

## [3.6.0] - 2026-12-25

### Added

- **HDL-MHIOU.432 and HDL-MHIOU-II.432 mixed-output modules** can be added
  from the options flow. Channels 1-2 become lights (dimmer) and channels
  3-12 become switches (relay) on the same physical address.

### Fixed

- **An explicit YAML `profile` is honoured again for `configured_devices`.**
  3.5.1 let the catalog profile override it. The catalog profile is now used
  only when `profile` is omitted; an explicit `sensor_status` is kept.
- **Temperature sensors no longer report a false 0 °C.** `Sensor.temperature`
  returned `0` before any reading had arrived, so a lux or motion update that
  came first published 0 °C. It is now `None` (entity unavailable) until a real
  temperature frame arrives, and the entity offset also applies at 0 °C.
- **Short universal-switch broadcasts are ignored safely.** A `0xE017` frame
  claiming more switches than it carries no longer raises or changes state.
- **Unconfigured MHIOU dimmer channels release their bus callback** and startup
  read instead of leaking them (Home Assistant never adds a disabled entity).
- **Real-time motion no longer depends on setup order.** When a legacy YAML
  sensor and a catalog-driven entity shared one physical multisensor, whichever
  was set up first decided whether UV switch #201 was tracked. The motion UV
  switch is now enabled on the shared sensor whenever a caller provides it.
- **Motion UV switch is also read from `0xE017` and `0xE019` frames**, not only
  `0xE01D`, and only frames sent by the sensor itself are accepted.
- **`0xE441` lux broadcasts are checked before use**: the sub-type byte must be
  `1` and the frame must come from the sensor itself, so unrelated frames no
  longer overwrite the illuminance value.

### Changed

- The device-type dropdown and the "Enter IP manually" label use selector
  translations (`selector.device_type`, `selector.gateway_selection`) as
  required by hassfest. The MHIOU label is translated in all languages.
- The channel-name step of a mixed-output module now shows which channel
  ranges are dimmers and which are relays (e.g. `1-2: Dimmer; 3-12: Relay`).
- The README model tables list the MHIOU modules in every language.
- Illuminance sensor type is normalised once when the entity is created
  instead of being checked against both keys everywhere. Unique IDs are
  unchanged.

### Upgrade notes

- 3.5.4 changed the illuminance unit from `lux` to `lx` (Home Assistant's
  standard unit). If Home Assistant shows a statistics repair for an
  illuminance sensor, choose to update the unit of the existing statistics.

[3.6.0]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.6.0

## [3.5.4] - 2026-08-26

### Fixed

- Illuminance sensors now returns lx instead of lux.

[3.5.4]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.5.4

## [3.5.3] - 2026-08-26

### Fixed

- Motion sensor for MSP02.4C device.

[3.5.3]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.5.3

## [3.5.2] - 2026-08-26

### Fixed

- **Lux now updates in real time via the `0xE441` broadcast.** The MSP02.4C
  (and other sensors-in-one devices) automatically broadcast illuminance every
  ~60 s as opcode `0xE441` (`[?, 1, HIGH, LOW, ?, ?]`). The opcode was
  previously unmapped (`operate_code: None` in debug logs). It is now registered
  as `BroadcastLuminanceResponse` in the `OperateCode` enum and handled in the
  `Sensor` device: `brightness = (payload[2] << 8) | payload[3]`. Lux becomes
  available immediately on first broadcast without any poll.

[3.5.2]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.5.2

## [3.5.1] - 2026-08-26

### Fixed

- **HDL-MSP02.4C motion now updates in real time.** The device broadcasts PIR
  state as a Universal Switch event (switch #201, opcode `0xE01D`) in addition
  to the polled `0x1605` sensors-in-one frame. The integration now subscribes
  to that UV switch broadcast, so the motion binary sensor flips immediately on
  occupancy change instead of waiting up to one poll interval. The catalog entry
  for `HDL-MSP02.4C` records `motion_uv_switch: 201`; the `Sensor` device, the
  `BusproModule.get_sensor()` factory, and the managed sensor/binary-sensor
  setup all thread the value through.

- **Illuminance sensors now poll, report `available`, and carry correct
  metadata.** The catalog uses `"illuminance"` as the capability key, but the
  `ILLUMINANCE` constant equals `"lux"`. The string comparison
  `sensor_type == ILLUMINANCE` therefore never matched for catalog-managed
  devices, causing four silent failures: the poll flag was not set (lux froze
  after the first reading), `available` always returned `True` even when no
  value had arrived, `device_class` and `native_unit_of_measurement` fell
  through to `None`, and `state_class` was not set. All comparisons now accept
  both `ILLUMINANCE` and `"illuminance"` via a small `_is_illuminance()` helper.

[3.5.1]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.5.1

## [3.5.0] - 2026-08-26

Introduces automatic gateway discovery and bus scanning for device import.
Also contains a broad stability pass targeting HA 2025 compatibility, gateway
availability tracking, config-flow edge cases, and sensor correctness.

### Added

- **Automatic gateway discovery.** When starting the integration setup, Home
  Assistant now broadcasts harmless UDP probes to every local interface and
  presents a dropdown of discovered HDL IP gateways (IP address, number of bus
  devices heard). If nothing is found the flow falls through to manual entry
  automatically — no extra click required. Implemented in
  `gateway_discovery.py` (`async_discover_gateways`).

- **Bus scanner — import devices from the UI.** A new **Scan bus for devices**
  option is available in the integration's options menu. It broadcasts a spread
  of read requests for 12 seconds, listens for replies, and identifies relays,
  dimmers, sensors, covers, floor-heating modules, and AC units by their
  telegram pattern. Results are shown as a checklist; selected devices are added
  as managed entities without restarting HA. A directed follow-up phase asks
  each found device individually for its channel status, which many relay and
  dimmer modules only answer when addressed directly. Implemented in
  `bus_scanner.py` (`BusScanner`).

- **CI/CD workflows.** A `tests.yml` workflow runs the full test suite on Python
  3.12 and 3.13 on every push and pull request. A `release.yml` workflow creates
  a GitHub Release with the matching CHANGELOG section when a `v*` tag is pushed.

### Changed

- **Internal code reorganized into four subpackages.** The flat `buspro/`
  directory is split into `catalog/` (device definitions and model registry),
  `managed/` (runtime device tracking and logic), `yaml_compat/` (YAML loading
  helpers), and `helpers/` (shared HA entity and network utilities). All 54
  tests pass; no behavioral changes.

- **UTF-8 BOM stripped from pybuspro source files.** Seven files under
  `pybuspro/` were saved with a BOM by a Windows editor. `hassfest` on Python
  3.14 rejects `U+FEFF` as an invalid non-printable character; all seven files
  are now clean UTF-8.

### Fixed

**Critical / Home Assistant compatibility**

- **`hass.loop` replaced with `asyncio.get_running_loop()`.** The deprecated
  `hass.loop` attribute was removed in Home Assistant 2025.x. The integration
  used it in two places (`__init__.py` and `config_flow.py`); both are now
  updated. On affected HA versions the integration would fail to start or log a
  hard error.

**High — gateway / startup**

- **Gateway startup failure now raises `ConfigEntryNotReady`.** When the UDP
  socket cannot be bound (port already in use, OS error), HA will now
  automatically schedule a retry instead of leaving the entry in a broken,
  non-retrying state.
- **`async_step_scan_bus` empty-selection no longer silently saves nothing.**
  Submitting the scan form with no devices selected previously called
  `async_create_entry` — which wrote an unchanged options dict and gave no
  feedback. It now aborts with `scan_no_new_devices`, which surfaces a clear
  message in the UI.
- **Fire-and-forget reload removed from `async_step_edit_legacy_device`.**
  Device name/model edits scheduled a bare `async_create_task` coroutine that
  was never awaited; exceptions were silently dropped and the reload could
  complete in an indeterminate order relative to the options write. The task is
  removed; HA reloads the entry through the normal `async_update_entry` +
  `async_create_entry` path.

**High — entity availability**

- **Connectivity and diagnostic sensors now track gateway state.** The `module`
  parameter was not forwarded to `BusproLogicControllerConnectivitySensor`,
  `BusproDimmerConnectivitySensor`, and their diagnostic counterparts, so
  `available` was always `True` regardless of whether the gateway was connected.
  All four classes now accept `module=None` and check `module.connected` when
  the module is present.
- **Climate, switch, and binary-sensor `available` properties also updated.**
  The same `module`-forwarding fix was applied to climate channel entities and
  switch entities so all platform types consistently reflect gateway connectivity.

**Medium — correctness**

- **Private `_device_address` and `_device_type` replaced with public
  properties** across `climate.py`, `cover.py`, `light.py`, and `fan.py`. The
  pybuspro `FloorHeating` and `ConfirmableFloorHeating` classes now expose a
  public `device_type` property.
- **Climate callback no longer replaces `self._device` on every push update.**
  `async_register_callbacks` was reassigning `self._device = device` on each
  state push, discarding the original reference; removed.
- **`BusproSensor.should_poll` fixed.** The property previously forced polling
  whenever `native_value` was `None`, which made sensors poll indefinitely even
  when no scan interval was configured. Polling is now controlled exclusively by
  the configured `scan_interval`.
- **Deprecated `state` and `unit_of_measurement` properties removed from
  `BusproSensor`.** These shadowed `native_value` / `native_unit_of_measurement`
  and caused HA to emit deprecation warnings on each state update.
- **Cover `supported_features` migrated to `_attr_supported_features`.** Tilt
  features (`OPEN_TILT`, `CLOSE_TILT`, `STOP_TILT`) were advertised but never
  implemented; they are removed. The remaining features are now set once in
  `__init__` rather than recomputed on every property access.
- **Bus scanner uses a `time.monotonic()` deadline.** The previous
  elapsed-accumulation pattern could overshoot or undershoot the scan window due
  to `asyncio.sleep` jitter; the deadline approach is drift-free.
- **Bus scanner preserves the existing `all_messages` callback.** Registering
  the scan handler previously replaced the UDP client's running callback, which
  could drop other in-flight messages; callbacks are now chained.
- **YAML sensor: malformed `relay_address` is now skipped with a warning.**
  An address with fewer than three dot-separated segments previously raised an
  `IndexError`; it now logs a clear warning and continues.

**Config flow**

- **Manual step preserves user input on validation errors.** Host, port, send
  port, receive port, and client address fields were reset to defaults whenever
  validation failed; they now repopulate from the submitted values.
- **`async_step_reconfigure` skips socket probe when entry is already loaded.**
  Attempting to bind the same receive port twice raises `OSError`; the probe is
  now skipped for loaded entries where the socket is already open.
- **`async_step_gateway` double-reload race fixed.** Options were written across
  two separate `async_update_entry` calls, creating a window where a reload
  could see stale options; options are now written in the first call.

**UI strings**

- Fixed typo: "An error occured." → "An error occurred." (`strings.json`).
- Removed dead `selector.gateway_manual` key from the `config` block of
  `strings.json`.

**Sensor protocol**

- **HDL-MSP02.4C lux and motion now populate.** The device answers the
  *sensors-in-one* query (`0x1604`/`0x1605`), not the standard sensor query
  (`0x1645`), so its catalog profile was switched from `12in1` to
  `sensors_in_one`. Home Assistant now polls the frame that actually carries
  illuminance and motion.
- **Sensors-in-one temperature offset corrected.** The `0x1605` frame encodes
  temperature with a `+20` offset (20 == 0 °C). It is now decoded as
  `payload[1] - 20`, matching the `0xE3E5` broadcast value (confirmed on the
  MSP02.4C: raw 49 → 29 °C).
- **Humidity `0xFF` sentinel handled.** Devices without a humidity sensor (e.g.
  MSP02.4C) report `0xFF` in the humidity byte; this is now surfaced as `None`
  instead of 255.

[3.5.0]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.5.0

## [3.4.0] - 2026-08-25

Fixes illuminance (lux) and motion on the **HDL-MSP02.4C** multi-sensor, based
on live `buspro.telegram` captures from a real device.

### Fixed

- **HDL-MSP02.4C now reports lux and motion.** The model was catalogued with
  the `12in1` profile, so the integration polled it with `ReadSensorStatus`
  (`0x1645`), which the device never answers. Captures show it is a
  *sensors-in-one* device: it replies to `ReadSensorsInOneStatus` (`0x1604`)
  with a `0x1605` frame carrying lux in `payload[2..3]` and motion in
  `payload[7]`. The catalog profile is corrected to `sensors_in_one`.
- **UI-managed multi-sensors now poll for lux/humidity instead of reading
  once.** `sensors-in-one` lux and humidity only arrive in the polled `0x1605`
  response, but managed measurement entities were created with
  `scan_interval = 0`, so they read a single value at startup and then froze
  (`should_poll` stayed false once a non-`None` value was cached). The
  illuminance channel of a managed multi-sensor now polls, and because bus
  telegrams are dispatched to every device object at an address, that one poll
  also refreshes temperature, humidity, and motion on the sibling entities.
- **`sensors-in-one` temperature offset.** The `0x1605` frame encodes
  temperature as `actual + 20` (raw `49` → `29 °C`, matching the device's own
  `0xE3E5` broadcast). The runtime parser and the diagnostics decoder now
  subtract the offset, so a polled reading no longer disagrees with the
  broadcast value.
- **`sensors-in-one` humidity sentinel.** `payload[4] == 0xFF` on models
  without a humidity sensor (e.g. MSP02.4C) is now treated as "not present"
  (`None`) instead of a bogus `255 %` reading.

### Notes

- **Instant motion:** the MSP02.4C also broadcasts PIR state as a Universal
  Switch event (observed on switch `201`, `UniversalSwitchControlResponse`
  `[201, 1]` / `[201, 0]`). For zero-lag occupancy, add a Universal Switch
  binary sensor at the device address with that switch number; the polled
  `payload[7]` motion above is a lower-frequency fallback.
- **HDL-MS08M.4C** is still catalogued as `12in1` and may need the same
  `sensors_in_one` correction — left unchanged pending a capture from that
  model.

### Contributors

- Protocol and integration suites still pass:
  ```bash
  python3 -m unittest discover -s custom_components/buspro/tests/buspro_protocol -v
  python3 -m unittest discover -s custom_components/buspro/tests/buspro_integration -v
  ```
  A new regression test, `test_sensors_in_one_decodes_real_msp02_frame`, locks
  in the captured MSP02.4C `0x1605` payload
  (`[248, 49, 0, 6, 255, 255, 255, 1, 0, 0, 0, 0, 255]` → 29 °C, 6 lux, motion
  on, no humidity).

[3.4.0]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.4.0

## [3.3.0] - 2026-08-25

Packaging release. The integration is now shipped in the **standard Home
Assistant / HACS repository layout**. This is a structural change only — there
are **no functional or behavioral changes** to the integration itself, and no
device, entity, or configuration changes.

### Changed

- **Repository restructured to the standard `custom_components/buspro/` layout.**
  All integration code (`__init__.py`, platform modules, `manifest.json`,
  `strings.json`, `services.yaml`, `pybuspro/`, `devices/`, `tools/`,
  `translations/`, `tests/`) now lives under `custom_components/buspro/` instead
  of the repository root. `README.md`, `LICENSE`, `hacs.json`, and `docs/` remain
  at the repository root. Moves were done with `git mv`, so file history is
  preserved. (107 files relocated, 0 code changes.)

### Fixed

- **`tools/check_catalog_models.py` now resolves its paths correctly.** In the
  previous flat layout its repo-root calculation pointed outside the repository,
  so the catalog-vs-official-model check could not find
  `devices/official_models.json`. It works again in the standard layout.

### Removed

- **Stale compiled artifacts** (a leftover `custom_components/buspro/*.pyc`
  copy and stray `.DS_Store` files) that were shadowing the real source during
  local test runs.

### Upgrade notes

- **HACS users:** because the source layout changed, HACS may ask you to
  reinstall/redownload the integration. Your config entry, devices, and entities
  are unaffected — no reconfiguration is required.
- **Manual installers:** copy `custom_components/buspro/` from the repository
  into your Home Assistant `config/custom_components/` directory (previously the
  files sat at the repository root).
- **Contributors:** the documented test suites are unchanged and still pass:
  ```bash
  python3 -m unittest discover -s custom_components/buspro/tests/buspro_protocol -v
  python3 -m unittest discover -s custom_components/buspro/tests/buspro_integration -v
  ```
  The full-integration tests under `tests/pybuspro/` and the root `tests/test_*`
  modules import the whole integration and therefore require a real Home
  Assistant environment (e.g. `pytest-homeassistant-custom-component`); they are
  not covered by the lightweight stub used by the suites above.

[3.3.0]: https://github.com/Frequencies/home_assistant_buspro/releases/tag/3.3.0
