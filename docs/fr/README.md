# HDL Buspro pour Home Assistant

[🇧🇾 Беларуская](../be/README.md) | [🇩🇪 Deutsch](../de/README.md) | [🇬🇧 English](../../README.md) | [🇪🇸 Español](../es/README.md) | 🇫🇷 Français | [🇮🇹 Italiano](../it/README.md) | [🇳🇱 Nederlands](../nl/README.md) | [🇳🇴 Norsk](../no/README.md) | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# L'intégration HDL Buspro permet de contrôler votre système HDL Buspro depuis Home Assistant.

## Installation

### HACS (recommandé)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Ouvrez **HACS > Intégrations**.
2. Ouvrez le menu à trois points et sélectionnez **Dépôts personnalisés**.
3. Ajoutez `https://github.com/Frequencies/home_assistant_buspro` avec la
   catégorie **Intégration**.
4. Recherchez **HDL Buspro**, ouvrez-le et sélectionnez **Télécharger**.
5. Redémarrez Home Assistant lorsque HACS le demande.

Les versions suivantes pourront ensuite être installées depuis **HACS > Intégrations**.
Redémarrez Home Assistant après chaque mise à jour de l'intégration.

### Installation manuelle

1. Téléchargez le dépôt de l'intégration.
2. Copiez son répertoire `custom_components/buspro` dans
   `/config/custom_components/buspro` de Home Assistant.
3. Redémarrez Home Assistant.

## Première configuration

### Configuration de la passerelle
1. Ouvrez **Paramètres > Appareils et services > Ajouter une intégration** et
   sélectionnez **HDL Buspro**.
2. Saisissez l'hôte de la passerelle et les ports UDP. Le port par défaut
   habituel est `6000`.
3. Saisissez une adresse Buspro libre pour Home Assistant au format
   `subnet.device`. La valeur par défaut est `200.200` ; elle ne doit
   appartenir à aucun autre appareil Buspro.

### Ajouter des appareils
Une fois la configuration de la passerelle terminée :

1. Ouvrez **Paramètres > Appareils et services > HDL Buspro > Configurer**.
2. Choisissez **Ajouter un appareil** pour ajouter un module physique Buspro.
3. **Sélectionnez le type d'appareil** (Relais, Variateur, Contrôleur de volet /
   store, Module plancher chauffant, Multicapteur / capteur de panneau, etc.).
4. **Saisissez le nom de l'appareil** (p. ex. « Lumières du salon »), l'**adresse
   Buspro** au format `subnet.device` (p. ex. `1.5`) et le **modèle exact**
   correspondant à votre matériel.
5. **Nommez chaque canal** — laissez le champ vide pour désactiver un canal.
6. Sélectionnez **Valider**.

Home Assistant regroupe automatiquement les entités par module physique dans le registre des appareils.

**Pour des exemples de configuration UI et YAML de tous les types d'appareils, consultez [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Modifier les appareils

Pour modifier un appareil existant, ouvrez **Configurer > Modifier un appareil**. Vous pouvez :
- Renommer l'appareil
- Renommer, activer ou désactiver des canaux individuels
- Changer le modèle (ce qui peut changer le nombre de canaux)
- Supprimer complètement l'appareil

Les appareils gérés par l'interface peuvent être entièrement modifiés. Les appareils YAML hérités peuvent proposer les réglages de nommage du registre, mais leur configuration protocolaire doit toujours être modifiée dans YAML. Redémarrez Home Assistant après toute modification YAML.

### Exemple rapide : ajouter un module relais 4 canaux

1. Modèle : `HDL-MR0410.431` (4 canaux relais)
2. Adresse Buspro : `1.10`
3. Nom de l'appareil : « Relais de la pièce »
4. Noms des canaux : « Plafonnier », « Applique murale », « », « Ventilateur »
5. Sélectionnez **Valider**

Home Assistant crée un interrupteur par canal nommé : `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` et `switch.hdl_buspro_relay_1_10_4`, nommés
« Plafonnier », « Applique murale » et « Ventilateur ». Le canal 3 n'a pas de nom,
il reste donc désactivé. Les ID d'entité peuvent être renommés dans Home Assistant.

Pour des exemples UI et YAML complets de tous les types d'appareils, consultez **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Options de configuration

L'intégration buspro prend en charge la **configuration par l'interface** et la **configuration YAML** :

### Configuration par l'interface
La façon la plus simple d'ajouter des appareils — consultez **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** pour des exemples pas à pas de tous les types d'appareils.

### Configuration YAML
Les appareils peuvent aussi être listés sous `buspro: devices:` dans
`configuration.yaml`, dans deux formats combinables :
- **Centré sur les appareils** — un appareil avec son `device_type` et ses
  `channels` ; configuré exactement comme un appareil ajouté dans l'interface,
  avec les mêmes ID d'entité
- **Centré sur les entités** — un appareil capteur avec une liste d'`entities`
  (température, éclairement, humidité, mouvement, contacts secs)

Les anciennes entrées de plateforme (`light:` avec `platform: buspro` …) sont
décrites sous [Configuration YAML de plateforme](#platform-yaml-configuration-legacy).

**Pour la documentation YAML complète, des exemples et les bonnes pratiques, consultez [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (également disponible en [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](../de/DUAL_MODE_YAML.md) | [Español](../es/DUAL_MODE_YAML.md) | [Français](DUAL_MODE_YAML.md) | [Italiano](../it/DUAL_MODE_YAML.md) | [Nederlands](../nl/DUAL_MODE_YAML.md) | [Norsk](../no/DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Confirmation des commandes

Les appareils définis comme entrées YAML de plateforme peuvent attendre que
l'appareil confirme chaque commande.

- **Sans confirmation** (par défaut) : une commande est envoyée une fois et Home
  Assistant affiche immédiatement le nouvel état. Les lumières et les
  ventilateurs renvoient une commande une fois si l'appareil n'a pas répondu
  dans les 0,8 s (`ack_retry_enabled`).
- **Avec confirmation :** l'action attend la réponse de l'appareil. Une commande
  est considérée comme confirmée quand l'appareil envoie la réponse
  correspondante : la réponse de canal avec succès pour les lumières, les
  interrupteurs et les ventilateurs, la réponse de rideau pour le canal commandé
  pour les volets, et la réponse de commande pour les panneaux de climatisation
  et le plancher chauffant. Sans réponse dans le délai `confirmation_timeout`,
  la commande est renvoyée, jusqu'à `confirmation_retries` fois de plus. Si elle
  n'est toujours pas confirmée, l'action échoue avec une erreur dans Home
  Assistant et l'entité revient au dernier état signalé par l'appareil.

Utilisez-la lorsqu'une commande perdue pose problème : charges importantes,
chauffage, ou bus soumis à des interférences.

### Configuration

Disponible pour les entrées YAML de plateforme `light`, `switch`, `cover`, `fan`
et `climate` (les appareils ajoutés par l'interface ou en YAML centré sur les
appareils n'ont pas ces options) :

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

**Paramètres :**
- `enable_confirmation` (booléen, par défaut : `false`) — Active ou désactive la confirmation
- `confirmation_timeout` (flottant, par défaut : `5.0`) — Secondes d'attente pour chaque réponse (0.1-60)
- `confirmation_retries` (entier, par défaut : `3`) — Tentatives supplémentaires après la première (0-10)

**Réglages conseillés :**
- Relais/Interrupteur/Lumière/Ventilateur : `timeout: 5.0`, `retries: 3`
- Volet/Rideau : `timeout: 10.0`, `retries: 2` (mécanique, plus lent)
- Climatisation : `timeout: 5.0`, `retries: 3`

Pour des exemples complets, consultez **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Changements incompatibles dans la version 2.2.0

Lisez cette section avant de mettre à niveau depuis la version 2.1.x.

> [!WARNING]
> Cette version modifie l'appartenance des appareils, la création des canaux,
> la sémantique des événements des panneaux et le constructeur Python intégré.
> Suivez la liste de vérification de mise à niveau avant de supprimer le YAML hérité.

1. **Les appareils propres à une installation ne sont plus intégrés au composant.**
   Les adresses, noms, affectations de canaux et nombres d'appareils relèvent
   désormais des options de l'entrée de configuration ou du registre des
   appareils de Home Assistant. Le catalogue d'appareils ne contient que les
   capacités matérielles.

2. **Les modules relais gérés par l'interface utilisent leur nombre physique de canaux.**
   `HDL-MR1210.433` expose toujours 12 emplacements de canal et
   `HDL-MR1610.433` en expose toujours 16. Un appareil existant ne peut pas
   descendre en dessous du nombre physique de canaux de son modèle.

3. **Un nom de canal vide désactive le canal.**
   Les canaux désactivés ne sont pas instanciés, ne créent pas d'objets de
   protocole et sont marqués comme désactivés par l'intégration dans le registre
   des entités. Saisir un nom réactive le canal.

4. **Le modèle exact détermine les entités générées.**
   Un `HDL panel` générique n'a pas de nombre de boutons connu. Sélectionnez le
   modèle physique pour créer les événements de bouton. Changer de modèle
   recharge l'entrée de configuration.

5. **Home Assistant a sa propre adresse Buspro.**
   Les entrées de configuration existantes sont migrées vers `200.200`. Cette
   adresse doit être libre sur le réseau Buspro et peut être modifiée dans
   **Configurer > Paramètres de la passerelle**.

6. **L'IP source des paquets n'est plus codée en dur.**
   L'intégration la déduit de la route vers la passerelle configurée. Un hôte
   Home Assistant à plusieurs interfaces doit router la passerelle via
   l'interface LAN prévue.

7. **Les événements d'action des panneaux sont désormais décodés.**
   Vérifiez les automatisations qui utilisent les anciennes valeurs d'action
   brutes. Les événements utilisent `channel_on`, `channel_off`, `channel_level`,
   `scene`, `universal_switch_on` ou `universal_switch_off`, avec des attributs
   de cible et de résumé lorsqu'ils peuvent être résolus.

8. **L'API Python intégrée a changé.**
   Les utilisateurs directs de `pybuspro.Buspro` doivent fournir `client_address` ;
   voir [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

L'intégration lit toujours les entités YAML héritées pendant la migration. Ne
gardez pas le même canal physique à la fois dans YAML et dans la configuration
gérée par l'interface : cela peut créer des entités en double et des abonnements
au protocole en double.

## Liste de vérification de mise à niveau

1. Redémarrez Home Assistant après avoir remplacé le composant personnalisé.
2. Ouvrez **Paramètres > Appareils et services > HDL Buspro > Configurer**.
3. Vérifiez l'hôte de la passerelle, les ports et l'adresse Buspro libre de Home Assistant.
4. Ouvrez chaque appareil physique et sélectionnez son modèle exact.
5. Vérifiez le nom de chaque canal relais. Les canaux vides restent volontairement désactivés.
6. Vérifiez les automatisations qui utilisent les événements d'action des panneaux.
7. Supprimez ou commentez les entités YAML migrées uniquement après avoir vérifié
   que leurs remplaçants gérés par l'interface ont conservé les ID d'entité attendus.

## Configuration de la passerelle

Ajoutez **HDL Buspro** depuis **Paramètres > Appareils et services** et configurez :

- **Adresse IP de l'hôte** : nom d'hôte ou adresse IPv4 de la passerelle IP HDL.
- **Numéro de port** : port UDP principal, normalement `6000`.
- **Port UDP d'envoi / Port UDP de réception** : ne les modifiez que pour une passerelle non standard.
- **Adresse Buspro de Home Assistant** : une identité `subnet.device` inutilisée,
  comme la valeur de migration par défaut `200.200`.

UDP n'a pas de négociation de connexion. La configuration vérifie la résolution
d'adresse, le routage et la création du socket de réception local, sans supposer
qu'un appareil existe à une adresse Buspro codée en dur.

## Gestion des appareils

Ouvrez **Configurer** sur l'intégration et choisissez :

- **Paramètres de la passerelle** pour mettre à jour les paramètres réseau et l'identité du client.
- **Ajouter un appareil** pour sélectionner un type d'appareil, un modèle, une adresse Buspro et
  les noms des canaux ou des capacités.
- **Modifier un appareil** pour renommer des canaux, activer ou désactiver des canaux, supprimer
  un appareil géré par l'interface ou corriger le modèle d'un appareil existant du registre.

Les adresses physiques sont affichées dans Home Assistant comme numéro de série de l'appareil.
Les entités d'un même module physique sont rattachées à la même entrée du registre
des appareils.

## Modèles pris en charge

| Modèle | Prise en charge dans Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Métadonnées de l'appareil passerelle |
| `HDL-MCLog.431` | Connectivité, requête du micrologiciel, dernière activité, événements logiques |
| `HDL-MR0410.431` | 4 canaux relais |
| `HDL-MR0810.432` | 8 canaux relais |
| `HDL-MR1210.433` | 12 canaux relais |
| `HDL-MR1610.433` | 16 canaux relais |
| `HDL-MR0416.431` | 4 canaux relais haute puissance |
| `HDL-MR0416C.431` | 4 canaux relais haute puissance |
| `HDL-MR0416D.431` | 4 canaux relais haute puissance |
| `HDL-MR0816.432` | 8 canaux relais haute puissance |
| `HDL-MR0816C.232` | 8 canaux relais haute puissance |
| `HDL-MR0816D.432` | 8 canaux relais haute puissance |
| `HDL-MR1216.433` | 12 canaux relais haute puissance |
| `HDL-MR1616.434` | 16 canaux relais haute puissance |
| `HDL-MR1216D.433` | 12 canaux relais haute puissance |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 canaux relais fort courant |
| `HDL-MD0206.432` | 2 canaux de variateur |
| `HDL-MD0403.432` | 4 canaux de variateur |
| `HDL-MD0602.432` | 6 canaux de variateur |
| `HDL-MDT0203.433` | 2 canaux de variateur à coupure de phase descendante |
| `HDL-MDT0203.532` | 2 canaux de variateur à coupure de phase descendante |
| `HDL-MDT04015.433` | 4 canaux de variateur à coupure de phase descendante |
| `HDL-MDT04015.532` | 4 canaux de variateur à coupure de phase descendante |
| `HDL-MDT06015.433` | 6 canaux de variateur à coupure de phase descendante |
| `HDL-MDT06015.533` | 6 canaux de variateur à coupure de phase descendante |
| `HDL-MDLED0605.432` | 6 canaux de variateur et diagnostics ; réglages par canal : limite basse, limite haute, variation maximale, courbe de variation |
| `HDL-MRDA0610.432` | 6 canaux de variateur pour commande de ballast |
| `HDL-MRDA0610.433` | 6 canaux de variateur pour commande de ballast |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 canaux de variateur (1-2) et 10 canaux relais (3-12) |
| `SB-DN-DALI64` | Jusqu'à 64 canaux DALI ; réglages par canal (désactivés par défaut, activez ceux que vous utilisez) : limite basse, limite haute, niveau en cas de défaut, niveau à la mise sous tension |
| `HDL-MS04.432` | 4 canaux de contact sec |
| `HDL-MS24.232` | 24 canaux de contact sec |
| `HDL-MSP02.4C` | Température, éclairement, mouvement ; réglages : sensibilité PIR, compensation de température et d'éclairement, activation des capteurs, LED PIR, éclairage constant |
| `HDL-MSP07M.4C` | Température, éclairement, humidité, mouvement, deux contacts ; réglages : sensibilité PIR, compensation de température, activation des capteurs et des contacts secs, LED, éclairage constant |
| `HDL-MS08M.4C` | Température, éclairement, mouvement |
| `HDL-MS12M.4C` | Température, éclairement, humidité, mouvement, deux contacts |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Température et actions de panneau |
| `HDL-MPTL4.460` | Température et actions de panneau |
| `HDL-MP4S/TILE.48` | Température, quatre événements de bouton, actions de panneau ; réglages : identiques à `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Température, deux événements de bouton, actions de panneau ; réglages : luminosité / couleurs / mode RVB des voyants, rétroéclairage, mode éco, durées d'appui, variation minimale, verrouillage, réveil, proximité, diffusion / compensation de température |
| `HDL-MP4B-A/TILE.48` | Température, quatre événements de bouton, actions de panneau ; réglages : identiques à `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Température, quatre événements de bouton, actions de panneau ; réglages : identiques à `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Température, deux événements de bouton, actions de panneau |
| `HDL-MP4B.480` | Température, quatre événements de bouton, actions de panneau |
| `HDL-MPL8.431` | Température, huit événements de bouton, actions de panneau |
| `HDL-M/PT4.1` | Température, quatre événements de bouton, actions de panneau |
| `HDL-MFH04.432` | 4 canaux de plancher chauffant |
| `HDL-MFH06.432` | 6 canaux de plancher chauffant |
| `HDL-M/HVAC8.1` | Entités de climatisation |
| `HDL-MPED4.431` | Entités de climatisation |
| `HDL-MW02.431` | 2 canaux de rideau / volet |
| `HDL-MWM45.431` | Entités de rideau / volet (canaux configurables) |

Des profils génériques de climatisation, rideau, ventilateur à vitesse variable,
ventilateur marche/arrêt, commutateur universel et panneau sont également
disponibles. Leur adresse physique et l'éventuel nombre de sorties configurable
sont fournis par l'utilisateur ; ils ne font pas partie de l'inventaire de
l'installation.

Certains modèles sont ajoutés par correspondance de famille ou par compatibilité
avec le protocole générique. Au démarrage de l'intégration, Buspro journalise des
notes explicites sur la prise en charge de ces modèles (par exemple, comportement
validé pour le modèle ou comportement déduit de la famille), ainsi que les
adresses physiques détectées.

Pour les appareils YAML hérités, l'intégration complète désormais les profils
manquants à partir des métadonnées des modèles du catalogue. Les modèles inconnus
et les chaînes de profil non prises en charge sont signalés par des avertissements
au démarrage, puis reviennent au comportement générique `sensor_status` pour que
la configuration reste fonctionnelle.

## Outil de maintenance du catalogue

Pour comparer le catalogue de l'intégration avec la liste officielle des modèles
HDL tenue à jour, exécutez :

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

L'outil lit `custom_components/buspro/catalog/official_models.json` et
affiche :

- les modèles officiels absents de `DEVICE_CATALOG`
- les modèles du catalogue absents de la liste officielle
- les modèles génériques virtuels propres à l'intégration

Utilisez le mode strict pour des vérifications de type CI (code de sortie non nul
lorsque des modèles officiels manquent dans le catalogue) :

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Comportement des entités

### Relais

Un coordinateur partagé interroge l'état des relais une fois par module physique
et distribue la réponse à toutes les entités de canal activées. Les canaux
désactivés ne s'abonnent pas au bus et ne l'interrogent pas.

### Panneaux

Les panneaux à boutons connus créent une entité `event` par bouton physique, un
événement `Action` et un capteur `Last action`. Les entités d'événement de bouton
de l'interface représentent les télégrammes de bouton Buspro physiques reçus ;
elles ne simulent pas un appui matériel.

Les panneaux qui ont des réglages dans le tableau des modèles reçoivent aussi des
entités de configuration (nombres, interrupteurs et listes de sélection pour la
luminosité, les couleurs, le mode éco, les durées d'appui, etc.), un capteur de
diagnostic par bouton avec son nom et ses cibles, et une entité texte par action
de bouton contenant sa liste de cibles, par exemple `2.5:4, 2.5:5=50`
(`subnet.device:channel`, `=level` facultatif). Modifier ce texte réécrit les
cibles du panneau, comme l'onglet de réglage des boutons de HDL Buspro Setup Tool.
Les actions `buspro.set_panel_button_target` et
`buspro.clear_panel_button_target` modifient une seule cible.

### Variateurs

Les variateurs pris en charge peuvent exposer la connectivité, la luminosité
maximale par canal, le type de charge et la luminosité minimale signalée par le
protocole. `Not reported` signifie que l'appareil a renvoyé la valeur sentinelle
du protocole et non une valeur utilisable. Les variateurs qui ont des réglages
dans le tableau des modèles les exposent sous forme d'entités nombre et liste de
sélection, lues au démarrage et relues après chaque écriture confirmée.

### Lumières couleur (RGB / RGBW)

Trois ou quatre canaux d'un variateur qui pilotent un ruban LED couleur peuvent
être regroupés en une seule entité `light` avec un sélecteur de couleur RGB ou
RGBW. Saisissez les canaux dans **Groupes de couleur (RGB / RGBW)** à l'étape
des canaux du variateur, dans l'ordre rouge, vert, bleu (et blanc), en séparant
les groupes par `;`, par exemple `1, 2, 3; 4, 5, 6`. Les canaux regroupés n'ont
plus leur propre lumière. Chaque couleur est envoyée comme un niveau de canal
normal, donc n'importe quel variateur fonctionne. Voir
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI :** sur un `SB-DN-DALI64`, un luminaire qui utilise une adresse DALI par
couleur (drivers DT6 multicanaux) se regroupe de la même façon, avec ses canaux
DALI. Les luminaires qui reçoivent la couleur ou la température de couleur sur
une seule adresse (DALI-2 DT8, p. ex. derrière un HDL-MDL64-BP.53) ne sont pas
pris en charge : la commande couleur Buspro n'est pas documentée publiquement.
Si vous disposez d'un tel contrôleur, ouvrez une issue **Unsupported device**
avec un journal de débogage `buspro.telegram` pendant que vous réglez quelques
couleurs et températures de couleur depuis le logiciel HDL.

### Multicapteurs

Les multicapteurs qui ont des réglages dans le tableau des modèles les exposent
sous forme d'entités nombre et interrupteur (sensibilité PIR, compensation,
activation des capteurs, LED, éclairage constant).

### Contrôleur logique

`HDL-MCLog.431` expose en lecture seule des entités de connectivité, de version du
micrologiciel, de dernière activité et d'événements logiques. Certains
micrologiciels ne répondent pas à la requête standard de version ; dans ce cas,
l'entité du micrologiciel reste indisponible. Les blocs logiques ne sont pas
modifiables, car les changer peut écraser la programmation du contrôleur.

## Services

Avec plusieurs passerelles Buspro, ajoutez `gateway` à l'appel du service :
l'ID de l'entrée de configuration, son titre, l'hôte de la passerelle ou
`yaml`. Un appel qui pourrait aller vers plusieurs passerelles est refusé et
n'envoie rien. Les services de panneau trouvent eux-mêmes la passerelle du
panneau lorsqu'une seule l'a.

- `buspro.activate_scene` — exécute une scène : `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — règle un commutateur universel : `address`,
  `switch_number`, `status` (`1` marche, `0` arrêt).
- `buspro.send_message` — envoie un télégramme brut : `address`, `operate_code`
  (deux octets), `payload` (liste d'octets).
- `buspro.set_panel_button_target` — définit une cible d'un bouton de panneau :
  `address`, `button`, `action` (`first`/`second`), `position` (à partir de 1 ;
  sans elle, la cible est ajoutée à la fin), `target_address`, `channel`,
  `level` (100 par défaut).
- `buspro.clear_panel_button_target` — supprime la cible à `position` (les cibles
  suivantes remontent), ou, sans `position`, toutes les cibles de cette action.

`buspro.send_message` envoie une commande de protocole brute et ne doit être
utilisé qu'avec un code d'opération HDL et une charge utile vérifiés.

<a id="platform-yaml-configuration-legacy"></a>

## Configuration YAML de plateforme (héritée)

Les entrées de plateforme définissent des entités individuelles sous les
domaines Home Assistant (`light`, `switch`, `cover`, `fan`, `climate`, `sensor`,
`binary_sensor`) pendant que la passerelle est gérée dans l'interface.

**Remarque** : les nouveaux appareils doivent passer par **Configurer > Ajouter
un appareil** ou par le [YAML centré sur les appareils](DUAL_MODE_YAML.md), qui
regroupent les entités sous leur appareil et utilisent les capacités du modèle.
Les entrées de plateforme sont utiles pour :
- Les appareils avec des profils non standard ou hérités
- La migration depuis d'anciennes intégrations Buspro
- Les options de [confirmation des commandes](#command-confirmation), que seules
  les entrées de plateforme proposent

### Exemple de syntaxe YAML

Ajoutez à votre `configuration.yaml` :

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

### Configuration des plateformes

`light`, `switch`, `cover` et `fan` prennent un dictionnaire `devices` dont les
clés sont au format `subnet.device.channel` (par exemple `"1.5.2"`). `climate`,
`sensor` et `binary_sensor` prennent une liste `devices` dont chaque élément a
une `address`.

| Plateforme | Options |
| --- | --- |
| `light`, `fan` | Plateforme : `running_time` (transition par défaut, en secondes), `ack_retry_enabled` (`true` par défaut). Appareil : `name`, `running_time`, `dimmable` (`true` par défaut), `ack_retry_enabled`. |
| `switch` | Appareil : `name`. |
| `cover` | Appareil : `name`, `invert` (inverse l'ouverture et la fermeture). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` par défaut, ou `ac`), `floor_heating_device_type` (`dlp` ou `module`), `channel` (1-6, canal du module), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` du relais de chauffage, pour l'état chauffe/repos), `min_temp`, `max_temp`, `precision` (`1`, `0.5` ou `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (profil de capteur, p. ex. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (secondes, `0` = pas d'interrogation). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, ou `universal_switch`, `single_channel`, `dry_contact` avec une `address` au format `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Tous les appareils acceptent aussi `object_id` (slug de l'ID d'entité) et `unique_id` ;
`light`, `switch`, `cover`, `fan` et `climate` acceptent les options de
[confirmation des commandes](#command-confirmation).

## Développement

### Exécuter les suites de tests

Les tests s'exécutent sans que Home Assistant soit installé (ils utilisent des
bouchons légers). Chaque fichier s'exécute comme un script indépendant, comme
dans la CI ; depuis la racine du dépôt :

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` couvre la bibliothèque `pybuspro` : analyse des télégrammes,
protocoles de réglage, confirmation des commandes et transport. `tests/buspro_integration/`
couvre la partie Home Assistant : flux de configuration, installation, plateformes,
services, catalogue d'appareils et normalisation YAML.
