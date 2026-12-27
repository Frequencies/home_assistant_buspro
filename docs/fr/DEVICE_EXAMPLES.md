# Exemples de configuration d'appareils HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | 🇫🇷 Français | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Ce guide donne des exemples UI et YAML pour chaque type d'appareil de
l'intégration HDL Buspro.

**Table des matières :**
- [Formats de configuration](#configuration-formats)
- [Confirmation des commandes](#command-confirmation)
- [Appareils à relais](#relay-devices)
- [Variateurs](#dimmer-devices)
- [Volets et stores](#cover-devices)
- [Ventilateurs](#fan-devices)
- [Appareils de climatisation](#climate-devices)
- [Capteurs](#sensor-devices)
- [Capteurs binaires](#binary-sensor-devices)
- [Exemple complexe avec plusieurs appareils](#complex-multi-device-example)
- [Conseils et bonnes pratiques](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Formats de configuration

Ajoutez d'abord la passerelle dans l'interface (**Paramètres > Appareils et
services > Ajouter une intégration > HDL Buspro**). Les appareils peuvent
ensuite être ajoutés de trois façons :

- **Interface** — **Configurer > Ajouter un appareil**. Recommandé pour les
  nouveaux appareils.
- **YAML centré sur les appareils** — une entrée `buspro: devices:` avec
  `device_type` et `channels`. Elle est configurée exactement comme un appareil
  ajouté dans l'interface, avec les mêmes ID d'entité. Voir
  [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **YAML de plateforme** (hérité) — des entrées `light:`, `switch:`, `sensor:` …
  avec `platform: buspro`, une entité par entrée. Nécessaire pour les options de
  [confirmation des commandes](#command-confirmation).

Un canal dont le nom est vide (interface), ou qui est absent ou a
`enabled: false` (YAML centré sur les appareils), est créé comme entité
désactivée.

Les ID d'entité des appareils de l'interface et du YAML centré sur les appareils
sont de la forme `<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`,
par exemple `switch.hdl_buspro_relay_1_10_1`. Vous pouvez les renommer dans Home
Assistant, ou définir `object_id` pour chaque canal en YAML.

---

<a id="command-confirmation"></a>

## Confirmation des commandes

Quand la confirmation est activée, une action attend que l'appareil réponde à la
commande. Sans réponse dans le délai `confirmation_timeout`, la commande est
renvoyée, jusqu'à `confirmation_retries` fois de plus ; ensuite l'action échoue
avec une erreur et l'entité revient au dernier état signalé par l'appareil. Sans
confirmation (par défaut), une commande est envoyée une fois et Home Assistant
affiche immédiatement le nouvel état. Consultez le
[README](../../README.md#command-confirmation) pour savoir ce qui compte comme
une réponse.

Les options sont disponibles pour les appareils YAML de plateforme `light`,
`switch`, `cover`, `fan` et `climate`.

### Pour un relais critique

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

### Pour plusieurs appareils critiques

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Critique - attendre la confirmation du variateur
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Non critique - par défaut, sans confirmation
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Plus long pour les appareils mécaniques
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

### Paramètres de configuration

| Paramètre | Type | Par défaut | Plage | Rôle |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | booléen | `false` | `true`/`false` | Active/désactive la confirmation |
| `confirmation_timeout` | flottant | `5.0` | 0,1-60 secondes | Attente de chaque réponse |
| `confirmation_retries` | entier | `3` | 0-10 | Tentatives supplémentaires après la première |

### Recommandations par type d'appareil

| Type d'appareil | Délai | Nouvelles tentatives | Remarques |
|------------|---------|---------|-------|
| Relais/Interrupteur | 5,0 s | 3 | Appareil électronique rapide |
| Lumière/Variateur | 5,0 s | 3 | Appareil électronique rapide |
| Ventilateur | 5,0 s | 3 | Appareil électronique rapide |
| Volet/Rideau | 10,0 s | 2 | Appareil mécanique, plus lent |
| Climatisation | 5,0 s | 3 | Appareil électronique |
| Plancher chauffant | 5,0 s | 3 | Lit l'état avant chaque modification |

---

<a id="relay-devices"></a>

## Appareils à relais

Les canaux relais sont des sorties marche/arrêt pour l'éclairage, les
ventilateurs et d'autres charges. Chaque canal devient une entité `switch`.

**Modèles pris en charge :**
- `HDL-MR0410.431` - 4 canaux relais
- `HDL-MR0810.432` - 8 canaux relais
- `HDL-MR1210.433` - 12 canaux relais
- `HDL-MR1610.433` - 16 canaux relais
- Variantes de relais HDL haute puissance et fort courant (MR0416, MR0816, MR1216, MR1616, MR0420C, etc.)

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Relais**
4. Nom de l'appareil : « Living Room Lights », adresse Buspro : `1.10`,
   modèle : **HDL-MR0410.431**
5. Nommez les canaux :
   - Canal 1 : « Ceiling Light »
   - Canal 2 : « Table Lamp »
   - Canal 3 : « Wall Sconce »
   - Canal 4 : laissez vide (désactivé)
6. Sélectionnez **Valider**

**Résultat :**
- `switch.hdl_buspro_relay_1_10_1` (« Ceiling Light »)
- `switch.hdl_buspro_relay_1_10_2` (« Table Lamp »)
- `switch.hdl_buspro_relay_1_10_3` (« Wall Sconce »)
- `switch.hdl_buspro_relay_1_10_4` (désactivé)

### Exemple de configuration YAML

**Centré sur les appareils :**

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
      # le canal 4 n'est pas listé, il est donc désactivé
```

**YAML de plateforme :**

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

**YAML de plateforme avec confirmation :**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Appareil critique - activer la confirmation
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Non critique - par défaut, sans confirmation
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Délai plus long pour un bus peu fiable
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Variateurs

Les canaux de variateur règlent une luminosité de 0 à 100 %. Chaque canal
devient une entité `light`.

**Modèles pris en charge :**
- `HDL-MD0206.432` - 2 canaux de variateur
- `HDL-MD0403.432` - 4 canaux de variateur
- `HDL-MD0602.432` - 6 canaux de variateur
- Variateurs HDL à coupure de phase en fin d'onde (MDT0203, MDT04015, MDT06015, etc.)
- `HDL-MDLED0605.432` - 6 canaux de variateur avec diagnostics et réglages de canal
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - modules mixtes : les canaux 1-2 sont des
  variateurs (`light`), les canaux 3-12 des relais (`switch`) ; type d'appareil
  **Module mixte variateur / relais**

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Variateur**
4. Nom de l'appareil : « Bedroom Dimmers », adresse Buspro : `1.5`,
   modèle : **HDL-MD0602.432**
5. Nommez les canaux :
   - Canal 1 : « Main Light »
   - Canal 2 : « Bedside Left »
   - Canal 3 : « Bedside Right »
   - Canaux 4-6 : laissez vides (désactivés)
6. Sélectionnez **Valider**

**Résultat :**
- `light.hdl_buspro_dimmer_1_5_1` (« Main Light »)
- `light.hdl_buspro_dimmer_1_5_2` (« Bedside Left »)
- `light.hdl_buspro_dimmer_1_5_3` (« Bedside Right »)
- `light.hdl_buspro_dimmer_1_5_4` à `_6` (désactivés)

### Exemple de configuration YAML

**Centré sur les appareils :**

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
          enabled: false        # désactivé bien qu'il ait un nom
```

**YAML de plateforme :**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # transition par défaut, en secondes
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

### Lumières couleur (RGB / RGBW)

Regroupez trois (RGB) ou quatre (RGBW) canaux d'un variateur qui pilotent un
ruban LED couleur. Le groupe devient une seule entité `light` avec un sélecteur
de couleur ; ses canaux n'ont plus leur propre lumière.

**Interface :** à l'étape des canaux du variateur, remplissez **Groupes de
couleur (RGB / RGBW)** avec les canaux dans l'ordre rouge, vert, bleu (et
blanc). Pour un `HDL-MDLED0605.432` à l'adresse `1.40` avec un ruban RGBW sur
les canaux 1-4 :

- Groupes de couleur : `1, 2, 3, 4`

**Résultat :**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` (« Kitchen RGBW », couleur RGBW)
- `light.hdl_buspro_dimmer_1_40_5` et `_6` (canaux de variateur ordinaires)

Séparez plusieurs groupes par `;`, p. ex. `1, 2, 3; 4, 5, 6` pour deux rubans
RGB.

**Centré sur les appareils :**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # rouge, vert, bleu, blanc
          name: "Under cabinet"
```

Un groupe invalide (taille incorrecte, canal inconnu ou réutilisé) est ignoré
avec un avertissement dans le journal.

---

<a id="cover-devices"></a>

## Volets et stores

Les canaux de volet commandent des rideaux, stores et volets motorisés
(ouverture, fermeture, arrêt ; sans position).

**Modèles pris en charge :**
- `HDL-MW02.431` - 2 canaux de rideau/volet
- `HDL-MWM45.431` - Sorties rideau/volet (saisissez le nombre de canaux)

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Contrôleur de volet / store**
4. Nom de l'appareil : « Living Room Blinds », adresse Buspro : `2.10`,
   modèle : **HDL-MW02.431**
5. Nommez les canaux :
   - Canal 1 : « Windows »
   - Canal 2 : « Patio Door »
6. Sélectionnez **Valider**

**Résultat :**
- `cover.hdl_buspro_cover_2_10_1` (« Windows »)
- `cover.hdl_buspro_cover_2_10_2` (« Patio Door »)

### Exemple de configuration YAML

**Centré sur les appareils :**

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

**YAML de plateforme :**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # inverser ouverture et fermeture
```

---

<a id="fan-devices"></a>

## Ventilateurs

Les sorties ventilateur sont des canaux de variateur ou de relais qui
commandent un ventilateur. Une sortie à vitesse variable règle la vitesse en
pourcentage ; une sortie marche/arrêt ne fait que commuter.

**Modèles pris en charge :**
- `HDL Buspro Variable-speed Fan Output` - sortie générique à vitesse variable
- `HDL Buspro On/Off Fan Output` - sortie générique marche/arrêt

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Sortie ventilateur**
4. Nom de l'appareil : « Bathroom Exhaust Fan », adresse Buspro : `3.5`,
   modèle : **HDL Buspro Variable-speed Fan Output**, nombre de canaux : `1`
5. Nommez le canal 1 : « Main Fan »
6. Sélectionnez **Valider**

**Résultat :**
- `fan.hdl_buspro_fan_3_5_1` (« Main Fan », vitesse en pourcentage)

### Exemple de configuration YAML

**Centré sur les appareils :**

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

**YAML de plateforme :**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # marche/arrêt uniquement
```

---

<a id="climate-devices"></a>

## Appareils de climatisation

Les appareils de climatisation commandent les panneaux de climatisation et le
plancher chauffant.

**Modèles pris en charge :**
- `HDL-MFH04.432` - 4 canaux de plancher chauffant
- `HDL-MFH06.432` - 6 canaux de plancher chauffant
- `HDL-M/HVAC8.1` - Commande de climatisation
- `HDL-MPED4.431` - Commande de climatisation
- `HDL Buspro AC Controller` - profil de climatisation générique

### Exemple de configuration par l'interface - climatiseur

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Contrôleur de climatisation**
4. Nom de l'appareil : « Living Room AC », adresse Buspro : `3.1`,
   modèle : **HDL-M/HVAC8.1**
5. Gardez le nom proposé pour la capacité **Climatisation**
6. Sélectionnez **Valider**

**Résultat :**
- `climate.hdl_buspro_ac_3_1_climate` (température de consigne, refroidissement, marche/arrêt)

### Exemple de configuration par l'interface - plancher chauffant

**Étapes :**
1. Type d'appareil : **Module plancher chauffant**
2. Nom de l'appareil : « Master Bedroom Floor Heating », adresse Buspro : `4.2`,
   modèle : **HDL-MFH06.432**
3. Nommez le canal 1 « Zone 1 » et le canal 2 « Zone 2 » ; laissez 3-6 vides
4. Sélectionnez **Valider**

**Résultat :**
- `climate.hdl_buspro_floor_heating_4_2_1` (« Zone 1 »)
- `climate.hdl_buspro_floor_heating_4_2_2` (« Zone 2 »)
- `climate.hdl_buspro_floor_heating_4_2_3` à `_6` (désactivés)

### Exemple de configuration YAML

**Centré sur les appareils :**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # sans channels : la capacité climate est créée avec un nom par défaut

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

**YAML de plateforme :**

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
        relay_address: "1.6.4"    # relais de chauffage, affiche chauffe / inactif
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Capteurs

Les multicapteurs mesurent la température, l'éclairement, l'humidité et le
mouvement ; certains ont aussi deux contacts secs.

**Modèles pris en charge :**
- `HDL-MSP02.4C` - Température, éclairement, mouvement
- `HDL-MSP07M.4C` - Température, éclairement, humidité, mouvement, 2 contacts
- `HDL-MS08M.4C` - Température, éclairement, mouvement
- `HDL-MS12M.4C` - Température, éclairement, humidité, mouvement, 2 contacts
- `HDL-MCLog.431` - Contrôleur logique (diagnostics en lecture seule)
- Capteurs de température de panneau (MPTL, MP2B, MP4B, MPL8, etc.)

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Multicapteur / capteur de panneau**
4. Nom de l'appareil : « Living Room Sensor », adresse Buspro : `2.5`,
   modèle : **HDL-MSP07M.4C**
5. Gardez ou modifiez les noms de capacités proposés ; effacez un nom pour
   désactiver la capacité
6. Sélectionnez **Valider**

**Résultat :**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` et `_2`

### Exemple de configuration YAML

**Centré sur les appareils :**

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
      # dry_contact_2 n'est pas listé, il est donc désactivé
```

**Centré sur les entités :**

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

**YAML de plateforme :**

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

## Capteurs binaires

Les modules à contacts secs signalent des entrées marche/arrêt, comme les
contacts de porte et de fenêtre.

**Modèles pris en charge :**
- `HDL-MS04.432` - 4 canaux de contact sec
- `HDL-MS24.232` - 24 canaux de contact sec
- Multicapteurs avec contacts intégrés (MSP07M, MS12M, voir
  [Capteurs](#sensor-devices))
- `HDL Buspro Universal Switch` - entrées de commutateur universel (type
  d'appareil **Entrées commutateur universel**)

### Exemple de configuration par l'interface

**Étapes :**
1. Allez dans **Paramètres > Appareils et services > HDL Buspro > Configurer**
2. Choisissez **Ajouter un appareil**
3. Type d'appareil : **Module contact sec**
4. Nom de l'appareil : « Door & Window Sensors », adresse Buspro : `1.20`,
   modèle : **HDL-MS04.432**
5. Nommez les canaux :
   - Canal 1 : « Front Door »
   - Canal 2 : « Garage Door »
   - Canal 3 : « Living Room Window »
   - Canal 4 : laissez vide (désactivé)
6. Sélectionnez **Valider**

**Résultat :**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` (« Front Door »)
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` (« Garage Door »)
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` (« Living Room Window »)
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (désactivé)

### Exemple de configuration YAML

**Centré sur les appareils :**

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
        - number: 5            # numéro du commutateur universel (1-64)
          name: "Night Mode"
```

**YAML de plateforme :**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contact
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.numéro du commutateur
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Exemple complexe avec plusieurs appareils

Une configuration complète centrée sur les appareils, avec plusieurs types
d'appareils. La passerelle est ajoutée dans l'interface.

```yaml
# configuration.yaml
buspro:
  devices:
    # Module relais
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

    # Module variateur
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

    # Rideaux
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Panneau de climatisation
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Multicapteur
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

    # Contacts secs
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

## Conseils et bonnes pratiques

### Configuration générale

1. **Utilisez l'interface pour les nouveaux appareils** - Elle ne demande pas de
   YAML et permet plus tard de renommer, activer ou désactiver des canaux et de
   changer le modèle.

2. **Utilisez le YAML centré sur les appareils pour une configuration sous
   gestion de versions** - Il crée les mêmes entités que l'interface. Redémarrez
   Home Assistant après avoir modifié le YAML. Si une adresse est aussi ajoutée
   dans l'interface, c'est la définition de l'interface qui est utilisée.

3. **Format d'adresse** - Les adresses d'appareil sont au format
   `subnet.device` (par exemple `1.5`, `2.10`) ; le YAML de plateforme pour un
   canal unique utilise `subnet.device.channel`.

4. **Numérotation des canaux** - Les canaux sont numérotés à partir de 1. Un nom
   vide (interface), ou un canal absent ou `enabled: false` (YAML centré sur les
   appareils), crée une entité désactivée.

5. **Noms d'appareils** - Utilisez des noms descriptifs basés sur
   l'emplacement (par exemple « Lumières du salon » plutôt que « Relais »). Les
   automatisations et les scènes sont ainsi plus faciles à comprendre.

6. **Object IDs** - En YAML, `object_id` est facultatif. Il définit la partie
   variable de l'ID d'entité ; sans lui, l'intégration en génère une
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unique IDs** - Ne définissez `unique_id` que si vous devez conserver
   l'identité dans le registre d'une entité existante, par exemple en la
   déplaçant depuis une autre configuration.

### Bonnes pratiques pour la confirmation des commandes

8. **Commencez prudemment** - Laissez la confirmation désactivée (par défaut)
   et activez-la seulement là où c'est nécessaire :
   - Appareils d'automatisation critiques (arrêts d'urgence, alimentation
     principale)
   - Appareils sur un bus peu fiable
   - Appareils de chauffage et de climatisation dont l'état est important

9. **Surveillez le bus** - Des échecs de confirmation fréquents indiquent des
   problèmes de bus ou de passerelle. Envisagez de :
   - Augmenter `confirmation_timeout` (5,0 s par défaut)
   - Augmenter `confirmation_retries` (3 par défaut)
   - Rechercher des interférences sur le bus
   - Vérifier l'alimentation et le câblage des appareils

10. **Latence** - Avec la confirmation, l'action ne se termine que lorsque
    l'appareil répond, généralement en une fraction de seconde. Les
    automatisations qui attendent l'action attendent aussi ce temps.

11. **Selon le type d'appareil** :
    - **Appareils mécaniques** (volets, rideaux) : utilisez un délai plus long
      (10 s) et moins de nouvelles tentatives (2)
    - **Appareils électroniques** (relais, lumières) : les valeurs par défaut
      conviennent (5 s, 3 nouvelles tentatives)
    - **Plancher chauffant** : chaque modification lit d'abord l'état actuel,
      prévoyez donc les 5 s par défaut ou plus

12. **Tester la confirmation** :
    - Activez-la d'abord sur un appareil non critique
    - Vérifiez que les actions réussissent
    - Recherchez les erreurs « did not confirm » dans le journal de Home
      Assistant
    - Activez-la ensuite sur d'autres appareils

13. **Dépannage** :
    - **Erreurs « did not confirm »** : vérifiez l'alimentation de l'appareil
      et le bus ; augmentez le délai ou le nombre de nouvelles tentatives
    - **Actions trop lentes** : désactivez la confirmation sur les appareils
      non critiques
    - **Commandes perdues sans erreur** : activez la confirmation pour obtenir
      une erreur quand un appareil ne répond pas

Pour en savoir plus sur les formats YAML, consultez [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
