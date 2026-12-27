# YAML-configuratie in twee formaten

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | 🇳🇱 Nederlands | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

De sectie `buspro:` van `configuration.yaml` bevat onder `devices:` fysieke
apparaten in twee formaten:

1. **Entiteitgericht** - een apparaat met een lijst `entities` (sensorwaarden,
   beweging, droge contacten van een multisensor of paneel)
2. **Apparaatgericht** - een apparaat met een `device_type` en zijn `channels`,
   precies zo ingesteld als een apparaat dat via de UI is toegevoegd

U kunt **één van beide formaten of beide** in dezelfde lijst gebruiken. Voeg
eerst de gateway toe via de UI (**Instellingen > Apparaten & diensten >
Integratie toevoegen > HDL Buspro**); de apparaten worden via die gateway
ingesteld. Start Home Assistant opnieuw nadat u de YAML hebt gewijzigd.

Platformitems zoals `light:` met `platform: buspro` zijn een derde, ouder
formaat; zie de [README](../../README.md#platform-configuration).

## Entiteitgericht formaat

Definieer de entiteiten van een sensorapparaat één voor één. Alleen waarden van
sensoren en binaire sensoren worden ondersteund.

### Kenmerken

- Eén item per apparaat, met een lijst van zijn entiteiten
- Elke entiteit heeft `type`, `name` en `object_id` (het slug-deel van de entiteit-ID) nodig
- Entiteitstypen: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` wordt van het model overgenomen als het ontbreekt
- Entiteiten worden in het apparaatregister onder het apparaat gegroepeerd

### Voorbeeld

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

Optionele sleutels voor entiteiten: `unique_id`, `device_class`,
`unit_of_measurement`, `scan_interval` (seconden, `0` = niet pollen) en
`offset` (wordt bij de temperatuur opgeteld).

## Apparaatgericht formaat

Definieer een volledig apparaat met zijn kanalen. Dit maakt dezelfde entiteiten
aan, met dezelfde entiteit-ID's en unieke ID's, als wanneer u het apparaat
toevoegt via **Configureren > Apparaat toevoegen**.

### Kenmerken

- Eén item per fysieke module, met alle kanalen samen
- Werkt voor elk apparaattype en elk model in de catalogus
- Kanalen die niet in de lijst staan, of `enabled: false` hebben, worden als
  uitgeschakelde entiteiten aangemaakt
- Als hetzelfde adres ook via de UI is toegevoegd, wordt de UI-definitie
  gebruikt en wordt een waarschuwing gelogd

### Voorbeeld

```yaml
buspro:
  devices:
    # Relaismodule met 8 kanalen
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

    # Dimmermodule met 6 kanalen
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

Dit maakt `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
en `light.hdl_light_guestroom_bra_door` aan. De andere kanalen zijn
uitgeschakelde entiteiten met de namen `switch.hdl_buspro_relay_2_4_3` … en
`light.hdl_buspro_dimmer_2_5_3` ….

## Details van het kanaalformaat (apparaatgericht)

### Verplichte velden

```yaml
address: "2.5"                    # Apparaatadres (subnet.device)
name: "Device Name"               # Leesbare apparaatnaam
model: "HDL-MD0602.432"           # Model uit de catalogus (zie de README)
device_type: "dimmer"             # Moet overeenkomen met het apparaattype van het model
```

### Optionele velden

```yaml
channels:                         # Zonder channels: elk kanaal, met de naam
                                  # "<apparaatnaam> <kanaal>"
  - number: 1                     # Kanaalnummer (1-N) of naam van de mogelijkheid
    name: "Channel Name"          # Entiteitsnaam; verplicht voor een vermeld kanaal
    enabled: true                 # false maakt een uitgeschakelde entiteit aan
    object_id: "hdl_light_guestroom_bra_window"   # Slug-deel van de entiteit-ID
    unique_id: "buspro-2.5-dimmer-1"              # Registeridentiteit
```

Zonder `object_id` is de entiteit-ID
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; zonder
`unique_id` is de unieke ID `buspro-<address>-<device_type>-<channel>`, net als
bij een apparaat dat via de UI is toegevoegd.

Kanaalnummers:
- Modules met een vast aantal kanalen (relais, dimmers, droge contacten,
  vloerverwarming, `HDL-MW02.431`): `1` tot en met het aantal kanalen van het model.
- Modellen met een instelbaar aantal uitgangen (`HDL-MWM45.431`, de generieke
  ventilatoruitgangen, `HDL Buspro Universal Switch`): alleen de vermelde
  nummers (1-64) worden aangemaakt.
- Multisensoren en AC-regelaars gebruiken namen van mogelijkheden: `temperature`,
  `illuminance`, `humidity`, `motion`, `dry_contact_1`, `dry_contact_2`, en
  `climate` voor AC-regelaars.

## Ondersteunde apparaattypen

**Verlichting:**
- `relay` - Aan/uit-uitgangen (`switch`-entiteiten)
- `dimmer` - Dimbare lampen, 0-100 % (`light`-entiteiten)
- `mixed_output` - Modules met dimmer- en relaiskanalen, zoals
  `HDL-MHIOU.432`; elk kanaal krijgt het platform dat bij zijn soort hoort

**Sensoren en ingangen:**
- `dry_contact` - Binaire sensoren (deur-/raamcontacten)
- `multisensor` - Temperatuur, verlichtingssterkte, luchtvochtigheid, beweging en droge contacten
- `universal_switch` - Statussen van universele schakelaars als binaire sensoren

**Klimaat en HVAC:**
- `floor_heating` - Vloerverwarmingskanalen
- `ac` - Airconditioning-regelaars

**Gemotoriseerd:**
- `cover` - Gordijnen, jaloezieën en rolluiken (openen, sluiten, stoppen)
- `fan` - Ventilatoruitgangen (snelheid in procenten, of aan/uit)

Het model moet bij het apparaattype horen; de
[modeltabel in de README](../../README.md#supported-models) bevat de modellen.

## Beide benaderingen combineren

U kunt beide formaten in dezelfde lijst gebruiken, zolang elk adres maar één
keer is gedefinieerd:

```yaml
buspro:
  devices:
    # Entiteitgericht: multisensor
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Apparaatgericht: relais met kanalen
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Belangrijk:** Definieer elk adres één keer. Komt een adres meer dan eens
voor, dan wordt een waarschuwing gelogd: entiteitgerichte items worden allemaal
ingesteld, van apparaatgerichte items alleen het laatste. Definieer hetzelfde
fysieke apparaat niet in beide formaten, in YAML én via de UI, of in
apparaatgerichte YAML én in platformitems, want dan ontstaan dubbele entiteiten
(alleen een adres dat ook via de UI is toegevoegd, wordt in YAML overgeslagen).

## Groepering in het apparaatregister

Beide formaten groeperen entiteiten onder hun fysieke apparaat in het
apparaatregister van Home Assistant:

- Apparaten worden herkend aan hun adres (bijv. `2.5`), dat als serienummer
  wordt getoond
- Alle kanalen en entiteiten van een adres horen bij dat apparaat
- De apparaatnaam en het model komen uit het YAML-item

### Voorbeeld van de hiërarchie in het apparaatregister

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## De configuratie over bestanden verdelen

Home Assistant kan YAML-lijsten uit een map samenvoegen. Elk bestand in
`buspro_devices/` bevat een lijst apparaten in één van beide formaten:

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

## Best practices

### Voor entiteitgericht:
- Gebruik dit voor sensorwaarden wanneer u afzonderlijke entiteiten wilt kiezen
  en hun `device_class`, eenheid of offset wilt instellen
- Kies `object_id`-waarden die u wilt behouden; ze worden de entiteit-ID's

### Voor apparaatgericht:
- Gebruik dit voor uitgangsmodules (relais, dimmers, gordijnen, ventilatoren,
  klimaat) en voor configuratie in versiebeheer
- Vermeld alleen de kanalen die u gebruikt; de andere worden uitgeschakeld aangemaakt
- Houd één bestand per ruimte of apparaatgroep aan

### Voor beide:
- Definieer een adres niet in beide formaten, of in YAML én via de UI
- Nieuwe apparaten voegt u het makkelijkst toe via de UI; gebruik YAML wanneer
  u de configuratie in bestanden wilt hebben
