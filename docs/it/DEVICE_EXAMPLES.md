# Esempi di configurazione dei dispositivi HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | 🇮🇹 Italiano | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Questa guida fornisce esempi di configurazione tramite interfaccia e YAML per
ogni tipo di dispositivo dell'integrazione HDL Buspro.

**Indice dei contenuti:**
- [Formati di configurazione](#configuration-formats)
- [Conferma dei comandi](#command-confirmation)
- [Dispositivi relè](#relay-devices)
- [Dispositivi dimmer](#dimmer-devices)
- [Dispositivi copertura](#cover-devices)
- [Dispositivi ventilatore](#fan-devices)
- [Dispositivi di climatizzazione](#climate-devices)
- [Dispositivi sensore](#sensor-devices)
- [Dispositivi sensore binario](#binary-sensor-devices)
- [Esempio complesso con più dispositivi](#complex-multi-device-example)
- [Suggerimenti e buone pratiche](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Formati di configurazione

Aggiungere prima il gateway nell'interfaccia (**Impostazioni > Dispositivi e
servizi > Aggiungi integrazione > HDL Buspro**). I dispositivi si possono poi
aggiungere in tre modi:

- **Interfaccia** — **Configura > Aggiungi dispositivo**. Consigliato per i nuovi
  dispositivi.
- **YAML basato sui dispositivi** — una voce `buspro: devices:` con `device_type`
  e `channels`. Viene configurata esattamente come un dispositivo aggiunto
  tramite interfaccia, con gli stessi ID entità. Vedere
  [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **YAML di piattaforma** (legacy) — voci `light:`, `switch:`, `sensor:` … con
  `platform: buspro`, un'entità per voce. Necessario per le opzioni di
  [conferma dei comandi](#command-confirmation).

Un canale con nome vuoto (interfaccia), oppure assente o con `enabled: false`
(YAML basato sui dispositivi), viene creato come entità disabilitata.

Gli ID entità dei dispositivi aggiunti tramite interfaccia o YAML basato sui
dispositivi sono `<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`,
ad esempio `switch.hdl_buspro_relay_1_10_1`. È possibile rinominarli in Home
Assistant, oppure impostare `object_id` per ogni canale in YAML.

---

<a id="command-confirmation"></a>

## Conferma dei comandi

Con la conferma abilitata, un'azione attende finché il dispositivo non risponde
al comando. Se non arriva una risposta entro `confirmation_timeout`, il comando
viene inviato di nuovo, fino a `confirmation_retries` volte in più; poi l'azione
fallisce con un errore e l'entità torna all'ultimo stato segnalato dal
dispositivo. Senza conferma (il valore predefinito) un comando viene inviato una
volta e Home Assistant mostra subito il nuovo stato. Vedere il
[README](../../README.md#command-confirmation) per sapere cosa conta come
risposta.

Le opzioni sono disponibili per i dispositivi YAML di piattaforma `light`,
`switch`, `cover`, `fan` e `climate`.

### Per un relè critico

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

### Per più dispositivi critici

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Critico - attendere la conferma del dimmer
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Non critico - predefinito, nessuna conferma
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Più lungo per i dispositivi meccanici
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

### Parametri di configurazione

| Parametro | Tipo | Predefinito | Intervallo | Scopo |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | booleano | `false` | `true`/`false` | Abilita/disabilita la conferma |
| `confirmation_timeout` | decimale | `5.0` | 0,1-60 secondi | Attesa per ogni risposta |
| `confirmation_retries` | intero | `3` | 0-10 | Tentativi aggiuntivi dopo il primo |

### Raccomandazioni per tipo di dispositivo

| Tipo di dispositivo | Timeout | Tentativi | Note |
|------------|---------|---------|-------|
| Relè/interruttore | 5,0 s | 3 | Dispositivo elettronico veloce |
| Luce/dimmer | 5,0 s | 3 | Dispositivo elettronico veloce |
| Ventilatore | 5,0 s | 3 | Dispositivo elettronico veloce |
| Copertura/tenda | 10,0 s | 2 | Dispositivo meccanico, più lento |
| Climatizzatore AC | 5,0 s | 3 | Dispositivo elettronico |
| Riscaldamento a pavimento | 5,0 s | 3 | Legge lo stato prima di ogni modifica |

---

<a id="relay-devices"></a>

## Dispositivi relè

I canali relè sono uscite on/off per illuminazione, ventilatori e altri carichi.
Ogni canale diventa un'entità `switch`.

**Modelli supportati:**
- `HDL-MR0410.431` - 4 canali relè
- `HDL-MR0810.432` - 8 canali relè
- `HDL-MR1210.433` - 12 canali relè
- `HDL-MR1610.433` - 16 canali relè
- Varianti di relè HDL ad alta potenza e ad alta corrente (MR0416, MR0816, MR1216, MR1616, MR0420C, ecc.)

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Relè**
4. Nome del dispositivo: "Living Room Lights", indirizzo Buspro: `1.10`,
   modello: **HDL-MR0410.431**
5. Assegnare un nome ai canali:
   - Canale 1: "Ceiling Light"
   - Canale 2: "Table Lamp"
   - Canale 3: "Wall Sconce"
   - Canale 4: lasciare vuoto (disabilitato)
6. Selezionare **Invia**

**Risultato:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (disabilitato)

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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
      # il canale 4 non è elencato, quindi è disabilitato
```

**YAML di piattaforma:**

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

**YAML di piattaforma con conferma:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Dispositivo critico - abilitare la conferma
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Non critico - predefinito, nessuna conferma
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Timeout più lungo per un bus inaffidabile
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dispositivi dimmer

I canali dimmer impostano una luminosità da 0 a 100 %. Ogni canale diventa
un'entità `light`.

**Modelli supportati:**
- `HDL-MD0206.432` - 2 canali dimmer
- `HDL-MD0403.432` - 4 canali dimmer
- `HDL-MD0602.432` - 6 canali dimmer
- Dimmer HDL a taglio di fase discendente (MDT0203, MDT04015, MDT06015, ecc.)
- `HDL-MDLED0605.432` - 6 canali dimmer con diagnostica e impostazioni dei canali
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - moduli misti: i canali 1-2 sono dimmer
  (`light`), i canali 3-12 relè (`switch`); tipo di dispositivo
  **Modulo misto dimmer / relè**

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Dimmer**
4. Nome del dispositivo: "Bedroom Dimmers", indirizzo Buspro: `1.5`,
   modello: **HDL-MD0602.432**
5. Assegnare un nome ai canali:
   - Canale 1: "Main Light"
   - Canale 2: "Bedside Left"
   - Canale 3: "Bedside Right"
   - Canali 4-6: lasciare vuoti (disabilitati)
6. Selezionare **Invia**

**Risultato:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- da `light.hdl_buspro_dimmer_1_5_4` a `_6` (disabilitati)

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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
          enabled: false        # disabilitato anche se ha un nome
```

**YAML di piattaforma:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # transizione predefinita, secondi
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

### Luci a colori (RGB / RGBW)

Raggruppa tre (RGB) o quattro (RGBW) canali di un dimmer che pilotano una
striscia LED a colori. Il gruppo diventa un'unica entità `light` con selettore
di colore; i suoi canali non hanno più una luce propria.

**Interfaccia:** nel passaggio dei canali del dimmer, compila **Gruppi colore
(RGB / RGBW)** con i canali nell'ordine rosso, verde, blu (e bianco). Per un
`HDL-MDLED0605.432` all'indirizzo `1.40` con una striscia RGBW sui canali 1-4:

- Gruppi colore: `1, 2, 3, 4`

**Risultato:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", colore RGBW)
- `light.hdl_buspro_dimmer_1_40_5` e `_6` (normali canali dimmer)

Separa più gruppi con `;`, ad es. `1, 2, 3; 4, 5, 6` per due strisce RGB.

**Basato sui dispositivi:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # rosso, verde, blu, bianco
          name: "Under cabinet"
```

Un gruppo non valido (dimensione errata, canale sconosciuto o riutilizzato)
viene ignorato con un avviso nel log.

---

<a id="cover-devices"></a>

## Dispositivi copertura

I canali copertura comandano tende, veneziane e tapparelle motorizzate (apertura,
chiusura, arresto; nessuna posizione).

**Modelli supportati:**
- `HDL-MW02.431` - 2 canali tenda/copertura
- `HDL-MWM45.431` - Uscite tenda/copertura (inserire il numero di canali)

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Controllore tende / copertura**
4. Nome del dispositivo: "Living Room Blinds", indirizzo Buspro: `2.10`,
   modello: **HDL-MW02.431**
5. Assegnare un nome ai canali:
   - Canale 1: "Windows"
   - Canale 2: "Patio Door"
6. Selezionare **Invia**

**Risultato:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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

**YAML di piattaforma:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # scambia apertura e chiusura
```

---

<a id="fan-devices"></a>

## Dispositivi ventilatore

Le uscite ventilatore sono canali dimmer o relè che comandano un ventilatore.
Un'uscita a velocità variabile imposta la velocità in percentuale; un'uscita
on/off si limita ad accendere e spegnere.

**Modelli supportati:**
- `HDL Buspro Variable-speed Fan Output` - uscita generica a velocità variabile
- `HDL Buspro On/Off Fan Output` - uscita generica on/off

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Uscita ventilatore**
4. Nome del dispositivo: "Bathroom Exhaust Fan", indirizzo Buspro: `3.5`,
   modello: **HDL Buspro Variable-speed Fan Output**, numero di canali: `1`
5. Assegnare al canale 1 il nome "Main Fan"
6. Selezionare **Invia**

**Risultato:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", velocità in percentuale)

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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

**YAML di piattaforma:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # solo on/off
```

---

<a id="climate-devices"></a>

## Dispositivi di climatizzazione

I dispositivi di climatizzazione controllano i pannelli AC e il riscaldamento a
pavimento.

**Modelli supportati:**
- `HDL-MFH04.432` - 4 canali di riscaldamento a pavimento
- `HDL-MFH06.432` - 6 canali di riscaldamento a pavimento
- `HDL-M/HVAC8.1` - Controllo climatizzazione AC
- `HDL-MPED4.431` - Controllo climatizzazione AC
- `HDL Buspro AC Controller` - profilo AC generico

### Esempio di configurazione tramite interfaccia - Unità AC

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Controllore condizionatore**
4. Nome del dispositivo: "Living Room AC", indirizzo Buspro: `3.1`,
   modello: **HDL-M/HVAC8.1**
5. Mantenere il nome suggerito della capacità **Climatizzazione**
6. Selezionare **Invia**

**Risultato:**
- `climate.hdl_buspro_ac_3_1_climate` (temperatura target, raffreddamento, on/off)

### Esempio di configurazione tramite interfaccia - Riscaldamento a pavimento

**Passaggi:**
1. Tipo di dispositivo: **Modulo riscaldamento a pavimento**
2. Nome del dispositivo: "Master Bedroom Floor Heating", indirizzo
   Buspro: `4.2`, modello: **HDL-MFH06.432**
3. Assegnare al canale 1 il nome "Zone 1" e al canale 2 il nome "Zone 2";
   lasciare vuoti i canali 3-6
4. Selezionare **Invia**

**Risultato:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- da `climate.hdl_buspro_floor_heating_4_2_3` a `_6` (disabilitati)

### Esempio di configurazione YAML

**Basato sui dispositivi:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # nessun canale: la capacità di climatizzazione viene creata con un nome predefinito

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

**YAML di piattaforma:**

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
        relay_address: "1.6.4"    # relè di riscaldamento, mostra riscaldamento / inattivo
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Dispositivi sensore

I multisensori rilevano temperatura, illuminamento, umidità e movimento; alcuni
hanno anche due contatti puliti.

**Modelli supportati:**
- `HDL-MSP02.4C` - Temperatura, illuminamento, movimento
- `HDL-MSP07M.4C` - Temperatura, illuminamento, umidità, movimento, 2 contatti
- `HDL-MS08M.4C` - Temperatura, illuminamento, movimento
- `HDL-MS12M.4C` - Temperatura, illuminamento, umidità, movimento, 2 contatti
- `HDL-MCLog.431` - Controller logico (diagnostica in sola lettura)
- Sensori di temperatura dei pannelli (MPTL, MP2B, MP4B, MPL8, ecc.)

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Multisensore / sensore di pannello**
4. Nome del dispositivo: "Living Room Sensor", indirizzo Buspro: `2.5`,
   modello: **HDL-MSP07M.4C**
5. Mantenere o modificare i nomi suggeriti delle capacità; cancellare un nome
   per disabilitarla
6. Selezionare **Invia**

**Risultato:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` e `_2`

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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
      # dry_contact_2 non è elencato, quindi è disabilitato
```

**Basato sulle entità:**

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

**YAML di piattaforma:**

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

## Dispositivi sensore binario

I moduli a contatti puliti rilevano ingressi on/off, come i contatti di porte e
finestre.

**Modelli supportati:**
- `HDL-MS04.432` - 4 canali a contatto pulito
- `HDL-MS24.232` - 24 canali a contatto pulito
- Multisensori con contatti integrati (MSP07M, MS12M, vedere
  [Dispositivi sensore](#sensor-devices))
- `HDL Buspro Universal Switch` - ingressi interruttore universale (tipo di
  dispositivo **Ingressi interruttore universale**)

### Esempio di configurazione tramite interfaccia

**Passaggi:**
1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**
2. Scegliere **Aggiungi dispositivo**
3. Tipo di dispositivo: **Modulo contatto pulito**
4. Nome del dispositivo: "Door & Window Sensors", indirizzo Buspro: `1.20`,
   modello: **HDL-MS04.432**
5. Assegnare un nome ai canali:
   - Canale 1: "Front Door"
   - Canale 2: "Garage Door"
   - Canale 3: "Living Room Window"
   - Canale 4: lasciare vuoto (disabilitato)
6. Selezionare **Invia**

**Risultato:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (disabilitato)

### Esempio di configurazione YAML

**Basato sui dispositivi:**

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
        - number: 5            # numero dell'interruttore universale (1-64)
          name: "Night Mode"
```

**YAML di piattaforma:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contatto
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.numero interruttore
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Esempio complesso con più dispositivi

Una configurazione completa basata sui dispositivi con diversi tipi di
dispositivo. Il gateway viene aggiunto nell'interfaccia.

```yaml
# configuration.yaml
buspro:
  devices:
    # Modulo relè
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

    # Modulo dimmer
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

    # Tende
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Pannello AC
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Multisensore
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

    # Contatti puliti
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

## Suggerimenti e buone pratiche

### Configurazione generale

1. **Usare l'interfaccia per i nuovi dispositivi** - Non richiede YAML e permette
   in seguito di rinominare, abilitare o disabilitare i canali e cambiare il
   modello.

2. **Usare lo YAML basato sui dispositivi per la configurazione sotto controllo
   di versione** - Crea le stesse entità dell'interfaccia. Riavviare Home
   Assistant dopo aver modificato lo YAML. Se un indirizzo è aggiunto anche
   nell'interfaccia, viene usata la definizione dell'interfaccia.

3. **Formato dell'indirizzo** - Gli indirizzi dei dispositivi sono
   `subnet.device` (ad esempio `1.5`, `2.10`); lo YAML di piattaforma per i
   singoli canali usa `subnet.device.channel`.

4. **Numerazione dei canali** - I canali sono numerati a partire da 1. Un nome
   vuoto (interfaccia), oppure un canale assente o `enabled: false` (YAML basato
   sui dispositivi), crea un'entità disabilitata.

5. **Nomi dei dispositivi** - Usare nomi descrittivi basati sulla posizione (ad
   esempio "Luci del soggiorno" invece di "Relè"). Questo rende più facili da
   capire automazioni e scene.

6. **Object ID** - In YAML, `object_id` è facoltativo. Imposta lo slug dell'ID
   entità; senza di esso l'integrazione ne genera uno
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unique ID** - Impostare `unique_id` solo se serve mantenere l'identità nel
   registro di un'entità esistente, ad esempio quando la si sposta da un'altra
   configurazione.

### Buone pratiche per la conferma dei comandi

8. **Iniziare con prudenza** - Lasciare la conferma disabilitata (predefinito) e
   abilitarla solo dove serve:
   - Dispositivi di automazione critici (arresti di emergenza, alimentazione
     principale)
   - Dispositivi su un bus inaffidabile
   - Dispositivi di riscaldamento e climatizzazione in cui lo stato è importante

9. **Monitorare il bus** - Errori di conferma frequenti indicano problemi del bus
   o del gateway. Valutare di:
   - Aumentare `confirmation_timeout` (predefinito 5,0 s)
   - Aumentare `confirmation_retries` (predefinito 3)
   - Indagare sulle interferenze sul bus
   - Controllare l'alimentazione e il cablaggio dei dispositivi

10. **Latenza** - Con la conferma l'azione termina solo quando il dispositivo
    risponde, di solito entro una frazione di secondo. Anche le automazioni che
    attendono l'azione attendono lo stesso tempo.

11. **Considerazioni per tipo di dispositivo**:
    - **Dispositivi meccanici** (coperture, tende): usare un timeout più lungo
      (10 s) e meno tentativi (2)
    - **Dispositivi elettronici** (relè, luci): i valori predefiniti vanno bene
      (5 s, 3 tentativi)
    - **Riscaldamento a pavimento**: ogni modifica legge prima lo stato attuale,
      quindi lasciare i 5 s predefiniti o di più

12. **Testare la conferma**:
    - Abilitarla prima su un dispositivo non critico
    - Verificare che le azioni riescano
    - Controllare il log di Home Assistant per gli errori "did not confirm"
    - Poi abilitarla su altri dispositivi

13. **Risoluzione dei problemi**:
    - **Errori "did not confirm"**: controllare l'alimentazione dei dispositivi
      e il bus; aumentare il timeout o i tentativi
    - **Azioni troppo lente**: disabilitare la conferma sui dispositivi non
      critici
    - **Comandi persi senza errori**: abilitare la conferma per ottenere un
      errore quando un dispositivo non risponde

Per ulteriori informazioni sui formati YAML, vedere [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
