# YAML-konfigurasjon i to formater

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | 🇳🇴 Norsk | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

`buspro:`-delen av `configuration.yaml` lister fysiske enheter under
`devices:` i to formater:

1. **Entitetssentrert** - en enhet med en liste over `entities` (sensorverdier,
   bevegelse, tørrkontakter på en multisensor eller et panel)
2. **Enhetssentrert** - en enhet med en `device_type` og sine `channels`, satt
   opp akkurat som en enhet lagt til i grensesnittet

Du kan bruke **ett av formatene eller begge** i samme liste. Legg først til
gatewayen i grensesnittet (**Innstillinger > Enheter og tjenester > Legg til
integrasjon > HDL Buspro**); enhetene settes opp gjennom den. Start Home
Assistant på nytt etter endringer i YAML.

Plattformoppføringer som `light:` med `platform: buspro` er et tredje, eldre
format; se [README](../../README.md#platform-configuration).

## Entitetssentrert format

Definer entitetene til en sensorenhet én etter én. Bare verdier for sensorer og
binære sensorer støttes.

### Egenskaper

- Én oppføring per enhet, med en liste over entitetene
- Hver entitet trenger `type`, `name` og `object_id` (delen av entitets-ID-en
  etter domenet)
- Entitetstyper: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` hentes fra modellen når den utelates
- Entitetene grupperes under enheten i enhetsregisteret

### Eksempel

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

Valgfrie nøkler for entiteter: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (sekunder, `0` = ingen polling) og `offset` (legges til
temperaturen).

## Enhetssentrert format

Definer en fullstendig enhet med kanalene sine. Det oppretter de samme
entitetene, med de samme entitets-ID-ene og unike ID-ene, som når enheten legges
til under **Konfigurer > Legg til enhet**.

### Egenskaper

- Én oppføring per fysisk modul, alle kanaler samlet
- Fungerer for alle enhetstyper og modeller i katalogen
- Kanaler som ikke er oppført, eller som har `enabled: false`, opprettes som
  deaktiverte entiteter
- Hvis samme adresse også er lagt til i grensesnittet, brukes definisjonen fra
  grensesnittet, og en advarsel logges

### Eksempel

```yaml
buspro:
  devices:
    # Relémodul med 8 kanaler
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

    # Dimmermodul med 6 kanaler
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

Dette oppretter `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
og `light.hdl_light_guestroom_bra_door`. De andre kanalene er deaktiverte
entiteter med navnene `switch.hdl_buspro_relay_2_4_3` … og
`light.hdl_buspro_dimmer_2_5_3` ….

## Detaljer om kanalformatet i enhetssentrert YAML

### Obligatoriske felt

```yaml
address: "2.5"                    # Enhetsadresse (subnet.device)
name: "Device Name"               # Lesbart enhetsnavn
model: "HDL-MD0602.432"           # Modell fra katalogen (se README)
device_type: "dimmer"             # Må samsvare med modellens enhetstype
```

### Valgfrie felt

```yaml
channels:                         # Uten channels: alle kanaler, med navnet
                                  # "<enhetsnavn> <kanal>"
  - number: 1                     # Kanalnummer (1-N) eller funksjonsnavn
    name: "Channel Name"          # Entitetsnavn; påkrevd for en oppført kanal
    enabled: true                 # false oppretter en deaktivert entitet
    object_id: "hdl_light_guestroom_bra_window"   # Del av entitets-ID-en
    unique_id: "buspro-2.5-dimmer-1"              # Identitet i registeret
```

Uten `object_id` er entitets-ID-en
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; uten
`unique_id` er den `buspro-<address>-<device_type>-<channel>`, det samme som for
en enhet lagt til i grensesnittet.

Kanalnumre:
- Moduler med fast antall kanaler (releer, dimmere, tørrkontakter, gulvvarme,
  `HDL-MW02.431`): `1` til modellens antall kanaler.
- Modeller med justerbart antall utganger (`HDL-MWM45.431`, de generiske
  vifteutgangene, `HDL Buspro Universal Switch`): bare de oppførte numrene
  (1-64) opprettes.
- Multisensorer og AC-styringer bruker funksjonsnavn: `temperature`,
  `illuminance`, `humidity`, `motion`, `dry_contact_1`, `dry_contact_2`, og
  `climate` for AC-styringer.

## Støttede enhetstyper

**Belysning:**
- `relay` - På/av-utganger (`switch`-entiteter)
- `dimmer` - Dimbare lys, 0-100 % (`light`-entiteter)
- `mixed_output` - Moduler med dimmer- og relékanaler, for eksempel
  `HDL-MHIOU.432`; hver kanal får plattformen for sin type

**Sensorer og innganger:**
- `dry_contact` - Binære sensorer (dør-/vinduskontakter)
- `multisensor` - Temperatur, belysningsstyrke, luftfuktighet, bevegelse og tørrkontakter
- `universal_switch` - Tilstander for universalbrytere som binære sensorer

**Klima og HVAC:**
- `floor_heating` - Gulvvarmekanaler
- `ac` - Styringer for klimaanlegg

**Motorisert:**
- `cover` - Gardiner, persienner og rullesjalusier (åpne, lukke, stoppe)
- `fan` - Vifteutganger (hastighet i prosent, eller på/av)

Modellen må høre til enhetstypen;
[modelltabellen i README](../../README.md#supported-models) viser modellene.

## Kombinere begge formatene

Du kan bruke begge formatene i samme liste, så lenge hver adresse defineres
én gang:

```yaml
buspro:
  devices:
    # Entitetssentrert: multisensor
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Enhetssentrert: relé med kanaler
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Viktig:** Definer hver adresse én gang. Hvis den forekommer mer enn én gang,
logges en advarsel: entitetssentrerte oppføringer settes alle opp, av
enhetssentrerte oppføringer bare den siste. Ikke definer samme fysiske enhet i
begge formatene, i YAML og i grensesnittet, eller i enhetssentrert YAML og i
plattformoppføringer, fordi det gir dupliserte entiteter (bare en adresse som
også er lagt til i grensesnittet, hoppes over i YAML).

## Gruppering i enhetsregisteret

Begge formatene grupperer entiteter under den fysiske enheten i Home Assistants
enhetsregister:

- Enheter identifiseres med adressen sin (f.eks. `2.5`), som vises som
  serienummer
- Alle kanaler og entiteter for en adresse hører til den enheten
- Enhetsnavnet og modellen hentes fra YAML-oppføringen

### Eksempel på hierarki i enhetsregisteret

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Dele konfigurasjonen i filer

Home Assistant kan slå sammen YAML-lister fra en mappe. Hver fil i
`buspro_devices/` inneholder en liste over enheter i ett av formatene:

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

## Beste praksis

### For entitetssentrert:
- Bruk det for sensorverdier når du vil velge enkeltentiteter og angi
  `device_class`, enhet eller forskyvning for dem
- Velg `object_id`-verdier du vil beholde; de blir entitets-ID-ene

### For enhetssentrert:
- Bruk det for utgangsmoduler (releer, dimmere, gardiner, vifter, klima) og for
  konfigurasjon i versjonskontroll
- Før bare opp kanalene du bruker; de andre opprettes deaktivert
- Ha én fil per rom eller enhetsgruppe

### For begge:
- Ikke definer en adresse i begge formatene, eller i YAML og i grensesnittet
- Nye enheter er enklest å legge til i grensesnittet; bruk YAML når du vil ha
  konfigurasjonen i filer
