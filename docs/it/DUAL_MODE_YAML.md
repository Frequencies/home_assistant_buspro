# Configurazione YAML Dual-Mode

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | 🇮🇹 Italiano | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

La sezione `buspro:` di `configuration.yaml` elenca i dispositivi fisici sotto
`devices:` in due formati:

1. **Basato sulle entità** - un dispositivo con un elenco di `entities` (valori
   dei sensori, movimento, contatti puliti di un multisensore o di un pannello)
2. **Basato sui dispositivi** - un dispositivo con un `device_type` e i suoi
   `channels`, configurato esattamente come un dispositivo aggiunto tramite
   interfaccia

È possibile usare **uno dei due formati o entrambi** nello stesso elenco.
Aggiungere prima il gateway nell'interfaccia (**Impostazioni > Dispositivi e
servizi > Aggiungi integrazione > HDL Buspro**); i dispositivi vengono
configurati tramite il gateway. Riavviare Home Assistant dopo aver modificato lo
YAML.

Le voci di piattaforma come `light:` con `platform: buspro` sono un terzo
formato, più vecchio; vedere il [README](../../README.md#platform-configuration).

## Formato basato sulle entità

Definire le entità di un dispositivo sensore una per una. Sono supportati solo i
valori dei sensori e dei sensori binari.

### Caratteristiche

- Una voce per dispositivo, con l'elenco delle sue entità
- Ogni entità richiede `type`, `name` e `object_id` (lo slug dell'ID entità)
- Tipi di entità: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- Se `profile` è omesso, viene ricavato dal modello
- Le entità sono raggruppate sotto il dispositivo nel Registro dispositivi

### Esempio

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

Chiavi facoltative delle entità: `unique_id`, `device_class`,
`unit_of_measurement`, `scan_interval` (secondi, `0` = nessuna interrogazione
periodica) e `offset` (sommato alla temperatura).

## Formato basato sui dispositivi

Definire un dispositivo completo con i suoi canali. Crea le stesse entità, con
gli stessi ID entità e unique ID, che si ottengono aggiungendo il dispositivo da
**Configura > Aggiungi dispositivo**.

### Caratteristiche

- Una voce per modulo fisico, con tutti i canali insieme
- Funziona per ogni tipo di dispositivo e modello del catalogo
- I canali non elencati, o con `enabled: false`, vengono creati come entità
  disabilitate
- Se lo stesso indirizzo è aggiunto anche nell'interfaccia, viene usata la
  definizione dell'interfaccia e viene registrato un avviso nel log

### Esempio

```yaml
buspro:
  devices:
    # Modulo relè con 8 canali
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

    # Modulo dimmer con 6 canali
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

Questo crea `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
e `light.hdl_light_guestroom_bra_door`. Gli altri canali sono entità
disabilitate denominate `switch.hdl_buspro_relay_2_4_3` … e
`light.hdl_buspro_dimmer_2_5_3` ….

## Dettagli del formato dei canali basato sui dispositivi

### Campi obbligatori

```yaml
address: "2.5"                    # Indirizzo del dispositivo (subnet.device)
name: "Device Name"               # Nome leggibile del dispositivo
model: "HDL-MD0602.432"           # Modello del catalogo (vedere il README)
device_type: "dimmer"             # Deve corrispondere al tipo di dispositivo del modello
```

### Campi facoltativi

```yaml
channels:                         # Senza channels: tutti i canali, con nome
                                  # "<nome dispositivo> <canale>"
  - number: 1                     # Numero del canale (1-N) o nome della capacità
    name: "Channel Name"          # Nome dell'entità; obbligatorio per un canale elencato
    enabled: true                 # false crea un'entità disabilitata
    object_id: "hdl_light_guestroom_bra_window"   # Slug dell'ID entità
    unique_id: "buspro-2.5-dimmer-1"              # Identità nel registro
```

Senza `object_id` l'ID entità è
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; senza
`unique_id` l'unique ID è `buspro-<address>-<device_type>-<channel>`, come per
un dispositivo aggiunto tramite interfaccia.

Numeri dei canali:
- Moduli con un numero fisso di canali (relè, dimmer, contatti puliti,
  riscaldamento a pavimento, `HDL-MW02.431`): da `1` al numero di canali del
  modello.
- Modelli con un numero di uscite configurabile (`HDL-MWM45.431`, le uscite
  ventilatore generiche, `HDL Buspro Universal Switch`): vengono creati solo i
  numeri elencati (1-64).
- I multisensori e i controllori condizionatore usano i nomi delle capacità:
  `temperature`, `illuminance`, `humidity`, `motion`, `dry_contact_1`,
  `dry_contact_2`, e `climate` per i controllori condizionatore.

## Tipi di dispositivo supportati

**Illuminazione:**
- `relay` - Uscite on/off (entità `switch`)
- `dimmer` - Luci dimmerabili, 0-100 % (entità `light`)
- `mixed_output` - Moduli con canali dimmer e relè, come `HDL-MHIOU.432`; ogni
  canale ottiene la piattaforma del suo tipo

**Sensori e ingressi:**
- `dry_contact` - Sensori binari (contatti di porte/finestre)
- `multisensor` - Temperatura, illuminamento, umidità, movimento e contatti puliti
- `universal_switch` - Stati degli interruttori universali come sensori binari

**Clima e HVAC:**
- `floor_heating` - Canali di riscaldamento a pavimento
- `ac` - Controllori di aria condizionata

**Motorizzati:**
- `cover` - Tende, veneziane e tapparelle (apertura, chiusura, arresto)
- `fan` - Uscite ventilatore (velocità in percentuale, oppure on/off)

Il modello deve appartenere al tipo di dispositivo; la
[tabella dei modelli nel README](../../README.md#supported-models) elenca i
modelli.

## Combinare entrambi gli approcci

È possibile usare entrambi i formati nello stesso elenco, purché ogni indirizzo
sia definito una sola volta:

```yaml
buspro:
  devices:
    # Basato sulle entità: multisensore
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Basato sui dispositivi: relè con canali
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Importante:** definire ogni indirizzo una sola volta. Se compare più di una
volta, viene registrato un avviso nel log: le voci basate sulle entità vengono
configurate tutte, di quelle basate sui dispositivi solo l'ultima. Non definire
lo stesso dispositivo fisico in entrambi i formati, in YAML e nell'interfaccia,
oppure in YAML basato sui dispositivi e nelle voci di piattaforma, perché questo
crea entità duplicate (solo un indirizzo aggiunto anche nell'interfaccia viene
ignorato in YAML).

## Raggruppamento nel Registro dispositivi

Entrambi i formati raggruppano le entità sotto il loro dispositivo fisico nel
Registro dispositivi di Home Assistant:

- I dispositivi sono identificati dal loro indirizzo (ad es. `2.5`), mostrato
  come numero di serie
- Tutti i canali e le entità di un indirizzo appartengono a quel dispositivo
- Il nome e il modello del dispositivo provengono dalla voce YAML

### Esempio di gerarchia del Registro dispositivi

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Suddividere la configurazione in file

Home Assistant può unire elenchi YAML da una cartella. Ogni file in
`buspro_devices/` contiene un elenco di dispositivi in uno dei due formati:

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

## Buone pratiche

### Per il formato basato sulle entità:
- Usarlo per i valori dei sensori quando si vogliono scegliere le singole entità
  e impostarne `device_class`, unità o offset
- Scegliere valori di `object_id` da mantenere nel tempo; diventano gli ID entità

### Per il formato basato sui dispositivi:
- Usarlo per i moduli di uscita (relè, dimmer, coperture, ventilatori,
  climatizzazione) e per la configurazione sotto controllo di versione
- Elencare solo i canali usati; gli altri vengono creati disabilitati
- Tenere un file per stanza o gruppo di dispositivi

### Per entrambi:
- Non definire un indirizzo in entrambi i formati, oppure in YAML e
  nell'interfaccia
- I nuovi dispositivi si aggiungono più facilmente nell'interfaccia; usare lo
  YAML quando si vuole la configurazione in file
