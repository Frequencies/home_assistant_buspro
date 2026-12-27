# Configuration YAML à deux formats

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | 🇫🇷 Français | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

La section `buspro:` de `configuration.yaml` liste les appareils physiques sous
`devices:` dans deux formats :

1. **Centré sur les entités** - un appareil avec une liste d'`entities` (valeurs
   de capteur, mouvement, contacts secs d'un multicapteur ou d'un panneau)
2. **Centré sur les appareils** - un appareil avec un `device_type` et ses
   `channels`, configuré exactement comme un appareil ajouté dans l'interface

Vous pouvez utiliser **l'un des formats ou les deux** dans la même liste.
Ajoutez d'abord la passerelle dans l'interface (**Paramètres > Appareils et
services > Ajouter une intégration > HDL Buspro**) ; les appareils sont
configurés à travers elle. Redémarrez Home Assistant après avoir modifié le
YAML.

Les entrées de plateforme comme `light:` avec `platform: buspro` sont un
troisième format, plus ancien ; consultez le
[README](../../README.md#platform-configuration).

## Format centré sur les entités

Définissez une par une les entités d'un appareil capteur. Seules les valeurs de
capteur et de capteur binaire sont prises en charge.

### Caractéristiques

- Une entrée par appareil, avec la liste de ses entités
- Chaque entité nécessite `type`, `name` et `object_id` (la partie variable de
  l'ID d'entité)
- Types d'entité : `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` est déduit du modèle s'il est omis
- Les entités sont regroupées sous l'appareil dans le registre des appareils

### Exemple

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

Clés d'entité facultatives : `unique_id`, `device_class`,
`unit_of_measurement`, `scan_interval` (secondes, `0` = pas d'interrogation) et
`offset` (ajouté à la température).

## Format centré sur les appareils

Définissez un appareil complet avec ses canaux. Il crée les mêmes entités, avec
les mêmes ID d'entité et ID uniques, que l'ajout de l'appareil via
**Configurer > Ajouter un appareil**.

### Caractéristiques

- Une entrée par module physique, avec tous ses canaux
- Fonctionne pour chaque type d'appareil et chaque modèle du catalogue
- Les canaux non listés, ou avec `enabled: false`, sont créés comme entités
  désactivées
- Si la même adresse est aussi ajoutée dans l'interface, c'est la définition de
  l'interface qui est utilisée et un avertissement est journalisé

### Exemple

```yaml
buspro:
  devices:
    # Module relais à 8 canaux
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

    # Module variateur à 6 canaux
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

Cela crée `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
et `light.hdl_light_guestroom_bra_door`. Les autres canaux sont des entités
désactivées nommées `switch.hdl_buspro_relay_2_4_3` … et
`light.hdl_buspro_dimmer_2_5_3` ….

## Détails du format des canaux centré sur les appareils

### Champs obligatoires

```yaml
address: "2.5"                    # Adresse de l'appareil (subnet.device)
name: "Device Name"               # Nom lisible de l'appareil
model: "HDL-MD0602.432"           # Modèle du catalogue (voir le README)
device_type: "dimmer"             # Doit correspondre au type d'appareil du modèle
```

### Champs facultatifs

```yaml
channels:                         # Sans channels : tous les canaux, nommés
                                  # "<nom de l'appareil> <canal>"
  - number: 1                     # Numéro de canal (1-N) ou nom de capacité
    name: "Channel Name"          # Nom de l'entité ; requis pour un canal listé
    enabled: true                 # false crée une entité désactivée
    object_id: "hdl_light_guestroom_bra_window"   # Partie variable de l'ID d'entité
    unique_id: "buspro-2.5-dimmer-1"              # Identité dans le registre
```

Sans `object_id`, l'ID d'entité est
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>` ; sans
`unique_id`, il vaut `buspro-<address>-<device_type>-<channel>`, comme pour un
appareil ajouté dans l'interface.

Numéros de canal :
- Modules avec un nombre de canaux fixe (relais, variateurs, contacts secs,
  plancher chauffant, `HDL-MW02.431`) : de `1` au nombre de canaux du modèle.
- Modèles avec un nombre de sorties configurable (`HDL-MWM45.431`, les sorties
  ventilateur génériques, `HDL Buspro Universal Switch`) : seuls les numéros
  listés (1-64) sont créés.
- Les multicapteurs et les contrôleurs de climatisation utilisent des noms de
  capacité : `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`, et `climate` pour les contrôleurs de
  climatisation.

## Types d'appareils pris en charge

**Éclairage :**
- `relay` - Sorties marche/arrêt (entités `switch`)
- `dimmer` - Lumières à variation, 0-100 % (entités `light`)
- `mixed_output` - Modules avec des canaux de variateur et de relais, comme
  `HDL-MHIOU.432` ; chaque canal reçoit la plateforme correspondant à son type

**Capteurs et entrées :**
- `dry_contact` - Capteurs binaires (contacts de porte/fenêtre)
- `multisensor` - Température, éclairement, humidité, mouvement et contacts secs
- `universal_switch` - États des commutateurs universels comme capteurs binaires

**Climatisation et CVC :**
- `floor_heating` - Canaux de plancher chauffant
- `ac` - Contrôleurs de climatisation

**Motorisé :**
- `cover` - Rideaux, stores et volets (ouverture, fermeture, arrêt)
- `fan` - Sorties ventilateur (vitesse en pourcentage, ou marche/arrêt)

Le modèle doit appartenir au type d'appareil ; le
[tableau des modèles du README](../../README.md#supported-models) liste les
modèles.

## Combiner les deux approches

Vous pouvez utiliser les deux formats dans la même liste, à condition que chaque
adresse soit définie une seule fois :

```yaml
buspro:
  devices:
    # Centré sur les entités : multicapteur
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Centré sur les appareils : relais avec canaux
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Important :** définissez chaque adresse une seule fois. Si elle apparaît
plusieurs fois, un avertissement est journalisé : les entrées centrées sur les
entités sont toutes configurées, mais parmi les entrées centrées sur les
appareils, seule la dernière l'est. Ne définissez pas le même appareil physique
dans les deux formats, en YAML et dans l'interface, ni en YAML centré sur les
appareils et dans des entrées de plateforme, car cela crée des entités en double
(seule une adresse également ajoutée dans l'interface est ignorée en YAML).

## Regroupement dans le registre des appareils

Les deux formats regroupent les entités sous leur appareil physique dans le
registre des appareils de Home Assistant :

- Les appareils sont identifiés par leur adresse (p. ex. `2.5`), affichée comme
  numéro de série
- Tous les canaux et entités d'une adresse appartiennent à cet appareil
- Le nom et le modèle de l'appareil proviennent de l'entrée YAML

### Exemple de hiérarchie du registre des appareils

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Répartir la configuration en plusieurs fichiers

Home Assistant peut fusionner des listes YAML depuis un dossier. Chaque fichier
de `buspro_devices/` contient une liste d'appareils dans l'un ou l'autre
format :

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

## Bonnes pratiques

### Pour le format centré sur les entités :
- Utilisez-le pour les valeurs de capteur quand vous voulez choisir des entités
  individuelles et définir leur `device_class`, leur unité ou leur décalage
- Choisissez des valeurs `object_id` que vous voulez garder ; elles deviennent
  les ID d'entité

### Pour le format centré sur les appareils :
- Utilisez-le pour les modules de sortie (relais, variateurs, volets,
  ventilateurs, climatisation) et pour une configuration sous gestion de
  versions
- Ne listez que les canaux que vous utilisez ; les autres sont créés désactivés
- Gardez un fichier par pièce ou par groupe d'appareils

### Pour les deux :
- Ne définissez pas une adresse dans les deux formats, ni en YAML et dans
  l'interface
- Les nouveaux appareils sont plus faciles à ajouter dans l'interface ; utilisez
  YAML quand vous voulez la configuration dans des fichiers
