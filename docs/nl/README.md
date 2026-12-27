# HDL Buspro voor Home Assistant

[🇧🇾 Беларуская](../be/README.md) | [🇩🇪 Deutsch](../de/README.md) | [🇬🇧 English](../../README.md) | [🇪🇸 Español](../es/README.md) | [🇫🇷 Français](../fr/README.md) | [🇮🇹 Italiano](../it/README.md) | 🇳🇱 Nederlands | [🇳🇴 Norsk](../no/README.md) | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# Met de HDL Buspro-integratie bedient u uw HDL Buspro-systeem vanuit Home Assistant.

## Installatie

### HACS (aanbevolen)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Open **HACS > Integraties**.
2. Open het menu met de drie punten en selecteer **Aangepaste repositories**.
3. Voeg `https://github.com/Frequencies/home_assistant_buspro` toe met de
   categorie **Integratie**.
4. Zoek **HDL Buspro**, open het en selecteer **Downloaden**.
5. Start Home Assistant opnieuw wanneer HACS daarom vraagt.

Latere versies kunt u daarna via **HACS > Integraties** installeren. Start
Home Assistant na elke update van de integratie opnieuw.

### Handmatige installatie

1. Download de repository van de integratie.
2. Kopieer de map `custom_components/buspro` naar
   `/config/custom_components/buspro` in Home Assistant.
3. Start Home Assistant opnieuw.

## Eerste configuratie

### Gatewayconfiguratie
1. Open **Instellingen > Apparaten & diensten > Integratie toevoegen** en
   selecteer **HDL Buspro**.
2. Voer de gatewayhost en de UDP-poorten in. Poort `6000` is de normale standaardwaarde.
3. Voer een ongebruikt Buspro-adres voor Home Assistant in, in de vorm `subnet.device`.
   De standaardwaarde is `200.200`; dit adres mag niet bij een ander Buspro-apparaat horen.

### Apparaten toevoegen
Nadat de gatewayconfiguratie is voltooid:

1. Open **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**.
2. Kies **Apparaat toevoegen** om een fysieke Buspro-module toe te voegen.
3. **Selecteer het apparaattype** (Relais, Dimmer, Gordijn-/rolluikregelaar,
   Vloerverwarmingsmodule, Multisensor / paneelsensor, enz.).
4. **Voer de apparaatnaam in** (bijv. "Woonkamerverlichting"), het **Buspro-adres**
   in de vorm `subnet.device` (bijv. `1.5`) en het **exacte model** dat bij uw
   hardware past.
5. **Geef elk kanaal een naam** — laat het veld leeg om een kanaal uit te schakelen.
6. Selecteer **Verzenden**.

Home Assistant groepeert entiteiten automatisch per fysieke module in het apparaatregister.

**Voor UI- en YAML-configuratievoorbeelden van alle apparaattypen, zie [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Apparaten bewerken

Open **Configureren > Apparaat bewerken** om een bestaand apparaat te wijzigen. U kunt:
- Het apparaat hernoemen
- Afzonderlijke kanalen hernoemen, inschakelen of uitschakelen
- Het model wijzigen (dit kan het aantal kanalen veranderen)
- Het apparaat volledig verwijderen

Via de interface beheerde apparaten kunt u volledig bewerken. Bij verouderde YAML-apparaten zijn de naaminstellingen van het register soms beschikbaar, maar hun protocolconfiguratie moet u nog steeds in YAML wijzigen. Start Home Assistant opnieuw na een YAML-wijziging.

### Snel voorbeeld: een 4-kanaals relaismodule toevoegen

1. Model: `HDL-MR0410.431` (4 relaiskanalen)
2. Buspro-adres: `1.10`
3. Apparaatnaam: "Kamerrelais"
4. Kanaalnamen: "Plafondlamp", "Wandlamp", "", "Ventilator"
5. Selecteer **Verzenden**

Home Assistant maakt één schakelaar per kanaal met een naam: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` en `switch.hdl_buspro_relay_1_10_4`, met de namen
"Plafondlamp", "Wandlamp" en "Ventilator". Kanaal 3 heeft geen naam en blijft
daarom uitgeschakeld. Entiteit-ID's kunt u in Home Assistant hernoemen.

Voor volledige UI- en YAML-voorbeelden van alle apparaattypen, zie **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Configuratieopties

De buspro-integratie ondersteunt zowel **configuratie via de UI** als **YAML-configuratie**:

### Configuratie via de UI
De eenvoudigste manier om apparaten toe te voegen — zie **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** voor stapsgewijze voorbeelden van alle apparaattypen.

### YAML-configuratie
Apparaten kunnen ook onder `buspro: devices:` in `configuration.yaml` worden
opgenomen, in twee formaten die u kunt combineren:
- **Apparaatgericht** — een apparaat met zijn `device_type` en `channels`; het wordt
  precies zo ingesteld als een apparaat dat via de UI is toegevoegd, met dezelfde entiteit-ID's
- **Entiteitgericht** — een sensorapparaat met een lijst `entities`
  (temperatuur, verlichtingssterkte, luchtvochtigheid, beweging, droge contacten)

De oudere platformitems (`light:` met `platform: buspro` …) worden beschreven
onder [Platform-YAML-configuratie](#platform-yaml-configuration-legacy).

**Voor volledige YAML-documentatie, voorbeelden en best practices, zie [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (ook beschikbaar in [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](../de/DUAL_MODE_YAML.md) | [Español](../es/DUAL_MODE_YAML.md) | [Français](../fr/DUAL_MODE_YAML.md) | [Italiano](../it/DUAL_MODE_YAML.md) | [Nederlands](DUAL_MODE_YAML.md) | [Norsk](../no/DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Opdrachtbevestiging

Apparaten die als platform-YAML-items zijn gedefinieerd, kunnen wachten tot het
apparaat elke opdracht bevestigt.

- **Zonder bevestiging** (standaard): een opdracht wordt één keer verzonden en Home
  Assistant toont direct de nieuwe status. Lampen en ventilatoren verzenden een opdracht
  één keer opnieuw als het apparaat niet binnen 0,8 s heeft geantwoord (`ack_retry_enabled`).
- **Met bevestiging:** de actie wacht tot het apparaat antwoordt. Een opdracht
  geldt als bevestigd wanneer het apparaat het bijbehorende antwoord stuurt: het
  kanaalantwoord met succes voor lampen, schakelaars en ventilatoren, het gordijnantwoord
  voor het aangestuurde kanaal voor gordijnen, en het besturingsantwoord voor AC-panelen
  en vloerverwarming. Komt er binnen `confirmation_timeout` geen antwoord, dan wordt
  de opdracht opnieuw verzonden, tot maximaal `confirmation_retries` extra keren. Is
  de opdracht dan nog steeds niet bevestigd, dan mislukt de actie met een foutmelding
  in Home Assistant en keert de entiteit terug naar de laatste status die het apparaat meldde.

Gebruik dit waar een verloren opdracht ertoe doet: belangrijke belastingen, verwarming,
of een bus met storingen.

### Configuratie

Beschikbaar voor platform-YAML-items van het type `light`, `switch`, `cover`, `fan` en
`climate` (apparaten die via de UI of als apparaatgerichte YAML zijn toegevoegd, hebben
deze opties niet):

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
- `enable_confirmation` (boolean, standaard: `false`) — Bevestiging in-/uitschakelen
- `confirmation_timeout` (float, standaard: `5.0`) — Aantal seconden wachten op elk antwoord (0.1-60)
- `confirmation_retries` (integer, standaard: `3`) — Extra pogingen na de eerste (0-10)

**Aanbevolen instellingen:**
- Relais/Schakelaar/Lamp/Ventilator: `timeout: 5.0`, `retries: 3`
- Rolluik/Gordijn: `timeout: 10.0`, `retries: 2` (mechanisch, langzamer)
- Klimaat: `timeout: 5.0`, `retries: 3`

Voor volledige voorbeelden, zie **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Incompatibele wijzigingen in 2.2.0

Lees deze sectie voordat u bijwerkt vanaf 2.1.x.

> [!WARNING]
> Deze versie wijzigt het eigendom van apparaten, het aanmaken van kanalen, de
> betekenis van paneelgebeurtenissen en de ingebouwde Python-constructor. Werk
> de controlelijst voor het bijwerken af voordat u verouderde YAML verwijdert.

1. **Installatiespecifieke apparaten zijn niet langer ingebouwd in de integratie.**
   Apparaatadressen, namen, kanaaltoewijzingen en aantallen apparaten horen nu
   bij de opties van het configuratie-item of bij het apparaatregister van Home
   Assistant. De apparaatcatalogus bevat alleen hardwaremogelijkheden.

2. **Via de interface beheerde relaismodules gebruiken hun fysieke aantal kanalen.**
   `HDL-MR1210.433` biedt altijd 12 kanaalplaatsen en
   `HDL-MR1610.433` altijd 16. Een bestaand apparaat kan niet worden teruggebracht
   tot minder dan het fysieke aantal kanalen van zijn model.

3. **Een lege kanaalnaam schakelt het kanaal uit.**
   Uitgeschakelde kanalen worden niet aangemaakt, maken geen protocolobjecten aan
   en worden door de integratie als uitgeschakeld gemarkeerd in het entiteitenregister.
   Voert u een naam in, dan wordt het kanaal weer ingeschakeld.

4. **Het exacte model bepaalt de aangemaakte entiteiten.**
   Een generiek `HDL panel` heeft geen bekend aantal knoppen. Selecteer het fysieke
   model om knopgebeurtenissen aan te maken. Een modelwijziging laadt het
   configuratie-item opnieuw.

5. **Home Assistant heeft een eigen Buspro-adres.**
   Bestaande configuratie-items worden gemigreerd naar `200.200`. Dit adres moet
   ongebruikt zijn op het Buspro-netwerk en kan worden gewijzigd onder
   **Configureren > Gateway-instellingen**.

6. **Het bron-IP van pakketten is niet langer hardgecodeerd.**
   De integratie leidt het af uit de route naar de geconfigureerde gateway. Een
   Home Assistant-host met meerdere netwerkinterfaces moet de gateway via de
   bedoelde LAN-interface routeren.

7. **Paneelactiegebeurtenissen worden nu gedecodeerd.**
   Controleer automatiseringen die de oude ruwe actiewaarden gebruiken. Gebeurtenissen
   gebruiken `channel_on`, `channel_off`, `channel_level`, `scene`,
   `universal_switch_on` of `universal_switch_off`, met doel- en samenvattingsattributen
   waar die kunnen worden bepaald.

8. **De ingebouwde Python-API is gewijzigd.**
   Wie `pybuspro.Buspro` rechtstreeks gebruikt, moet `client_address` opgeven; zie
   [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

De integratie leest tijdens de migratie nog steeds verouderde YAML-entiteiten. Configureer
hetzelfde fysieke kanaal niet zowel in YAML als via de interface, want dat kan
dubbele entiteiten en dubbele protocolabonnementen veroorzaken.

## Controlelijst voor het bijwerken

1. Start Home Assistant opnieuw nadat het aangepaste component is vervangen.
2. Open **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**.
3. Controleer de gatewayhost, de poorten en het ongebruikte Buspro-adres van Home Assistant.
4. Open elk fysiek apparaat en selecteer het exacte model.
5. Controleer de naam van elk relaiskanaal. Lege kanalen blijven bewust uitgeschakeld.
6. Controleer automatiseringen die paneelactiegebeurtenissen gebruiken.
7. Verwijder gemigreerde YAML-entiteiten, of zet ze in commentaar, pas nadat hun
   via de interface beheerde vervangers de verwachte entiteit-ID's hebben behouden.

## Gateway-instellingen

Voeg **HDL Buspro** toe via **Instellingen > Apparaten & diensten** en configureer:

- **Host**: hostnaam of IPv4-adres van de HDL IP-gateway.
- **Poort**: primaire UDP-poort, normaal `6000`.
- **UDP-verzend-/ontvangstpoorten**: wijzig deze alleen bij een niet-standaard gateway.
- **Buspro-adres van Home Assistant**: een ongebruikte `subnet.device`-identiteit, zoals
  de migratiestandaard `200.200`.

UDP kent geen handshake bij het verbinden. De configuratie controleert adresresolutie,
routering en het aanmaken van de lokale ontvangstsocket, zonder aan te nemen dat er een
apparaat op een hardgecodeerd Buspro-adres bestaat.

## Apparaatbeheer

Open **Configureren** bij de integratie en kies:

- **Gateway-instellingen** om de netwerkinstellingen en de clientidentiteit bij te werken.
- **Apparaat toevoegen** om een apparaattype, model, Buspro-adres en kanaal- of
  functienamen te selecteren.
- **Apparaat bewerken** om kanalen te hernoemen, kanalen in of uit te schakelen, een
  via de interface beheerd apparaat te verwijderen, of het model van een bestaand
  registerapparaat te corrigeren.

Fysieke adressen worden in Home Assistant getoond als serienummer van het apparaat.
Entiteiten die bij één fysieke module horen, zijn gekoppeld aan hetzelfde item in het
apparaatregister.

## Ondersteunde modellen

| Model | Ondersteuning in Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Metagegevens van het gatewayapparaat |
| `HDL-MCLog.431` | Connectiviteit, firmwarequery, laatst gezien, logicagebeurtenissen |
| `HDL-MR0410.431` | 4 relaiskanalen |
| `HDL-MR0810.432` | 8 relaiskanalen |
| `HDL-MR1210.433` | 12 relaiskanalen |
| `HDL-MR1610.433` | 16 relaiskanalen |
| `HDL-MR0416.431` | 4 relaiskanalen met hoog vermogen |
| `HDL-MR0416C.431` | 4 relaiskanalen met hoog vermogen |
| `HDL-MR0416D.431` | 4 relaiskanalen met hoog vermogen |
| `HDL-MR0816.432` | 8 relaiskanalen met hoog vermogen |
| `HDL-MR0816C.232` | 8 relaiskanalen met hoog vermogen |
| `HDL-MR0816D.432` | 8 relaiskanalen met hoog vermogen |
| `HDL-MR1216.433` | 12 relaiskanalen met hoog vermogen |
| `HDL-MR1616.434` | 16 relaiskanalen met hoog vermogen |
| `HDL-MR1216D.433` | 12 relaiskanalen met hoog vermogen |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 relaiskanalen voor hoge stroom |
| `HDL-MD0206.432` | 2 dimkanalen |
| `HDL-MD0403.432` | 4 dimkanalen |
| `HDL-MD0602.432` | 6 dimkanalen |
| `HDL-MDT0203.433` | 2 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDT0203.532` | 2 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDT04015.433` | 4 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDT04015.532` | 4 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDT06015.433` | 6 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDT06015.533` | 6 fase-afsnijdingsdimkanalen (trailing edge) |
| `HDL-MDLED0605.432` | 6 dimkanalen en diagnostiek; instellingen per kanaal: ondergrens, bovengrens, maximaal dimniveau, dimcurve |
| `HDL-MRDA0610.432` | 6 dimkanalen voor voorschakelapparaatsturing |
| `HDL-MRDA0610.433` | 6 dimkanalen voor voorschakelapparaatsturing |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 dimkanalen (1-2) en 10 relaiskanalen (3-12) |
| `SB-DN-DALI64` | Tot 64 DALI-kanalen; instellingen per kanaal (standaard uitgeschakeld, schakel de kanalen in die u gebruikt): ondergrens, bovengrens, storingsniveau, inschakelniveau |
| `HDL-MS04.432` | 4 droge-contactkanalen |
| `HDL-MS24.232` | 24 droge-contactkanalen |
| `HDL-MSP02.4C` | Temperatuur, verlichtingssterkte, beweging; instellingen: PIR-gevoeligheid, temperatuur- en verlichtingssterktecompensatie, sensoren in-/uitschakelen, PIR-led, constante verlichting |
| `HDL-MSP07M.4C` | Temperatuur, verlichtingssterkte, luchtvochtigheid, beweging, twee contacten; instellingen: PIR-gevoeligheid, temperatuurcompensatie, sensoren en droge contacten in-/uitschakelen, leds, constante verlichting |
| `HDL-MS08M.4C` | Temperatuur, verlichtingssterkte, beweging |
| `HDL-MS12M.4C` | Temperatuur, verlichtingssterkte, luchtvochtigheid, beweging, twee contacten |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Temperatuur en paneelacties |
| `HDL-MPTL4.460` | Temperatuur en paneelacties |
| `HDL-MP4S/TILE.48` | Temperatuur, vier knopgebeurtenissen, paneelacties; instellingen: dezelfde als `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperatuur, twee knopgebeurtenissen, paneelacties; instellingen: helderheid / kleuren / RGB-modus van de indicator, achtergrondverlichting, eco-modus, druktijden, minimaal dimniveau, vergrendeling, activeren, nabijheid, temperatuur uitzenden / compensatie |
| `HDL-MP4B-A/TILE.48` | Temperatuur, vier knopgebeurtenissen, paneelacties; instellingen: dezelfde als `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperatuur, vier knopgebeurtenissen, paneelacties; instellingen: dezelfde als `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperatuur, twee knopgebeurtenissen, paneelacties |
| `HDL-MP4B.480` | Temperatuur, vier knopgebeurtenissen, paneelacties |
| `HDL-MPL8.431` | Temperatuur, acht knopgebeurtenissen, paneelacties |
| `HDL-M/PT4.1` | Temperatuur, vier knopgebeurtenissen, paneelacties |
| `HDL-MFH04.432` | 4 vloerverwarmingskanalen |
| `HDL-MFH06.432` | 6 vloerverwarmingskanalen |
| `HDL-M/HVAC8.1` | AC-klimaatentiteiten |
| `HDL-MPED4.431` | AC-klimaatentiteiten |
| `HDL-MW02.431` | 2 gordijn-/rolluikkanalen |
| `HDL-MWM45.431` | Gordijn-/rolluikentiteiten (configureerbare kanalen) |

Er zijn ook generieke profielen beschikbaar voor AC, gordijn, ventilator met variabele
snelheid, aan/uit-ventilator, universele schakelaar en paneel. Hun fysieke adres en een
eventueel configureerbaar aantal uitgangen geeft de gebruiker op; ze maken geen deel uit
van de installatie-inventaris.

Sommige modellen zijn toegevoegd via familietoewijzing of generieke protocolcompatibiliteit.
Bij het starten van de integratie logt Buspro voor die modellen expliciete opmerkingen over
de modelondersteuning (bijvoorbeeld per model gevalideerd tegenover via de familie
toegewezen gedrag), samen met de gedetecteerde fysieke adressen.

Voor verouderde YAML-apparaten vult de integratie ontbrekende profielen nu aan op basis van
de modelmetagegevens uit de catalogus. Onbekende modellen en niet-ondersteunde profielnamen
worden bij het opstarten als waarschuwing gemeld en vallen daarna terug op het generieke
`sensor_status`-gedrag, zodat de configuratie blijft werken.

## Hulpprogramma voor catalogusonderhoud

Voer het volgende uit om de catalogus van de integratie te vergelijken met de bijgehouden
officiële lijst met HDL-modellen:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

Het hulpprogramma leest `custom_components/buspro/catalog/official_models.json` en
toont:

- officiële modellen die ontbreken in `DEVICE_CATALOG`
- catalogusmodellen die niet in de officiële lijst staan
- virtuele generieke modellen die alleen in de integratie bestaan

Gebruik de strikte modus voor controles zoals in CI (exitcode ongelijk aan nul wanneer
officiële modellen in de catalogus ontbreken):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Gedrag van entiteiten

### Relais

Eén gedeelde coördinator vraagt de relaisstatus één keer per fysieke module op en
verdeelt het antwoord over alle ingeschakelde kanaalentiteiten. Uitgeschakelde kanalen
abonneren zich niet op de bus en bevragen deze ook niet.

### Panelen

Bekende knoppanelen maken één `event`-entiteit per fysieke knop, een `Action`-gebeurtenis
en een `Last action`-sensor. Knopgebeurtenisentiteiten in de UI staan voor ontvangen
telegrammen van fysieke Buspro-knoppen; ze simuleren geen druk op de hardwareknop.

Panelen met instellingen in de modeltabel krijgen ook configuratie-entiteiten
(getallen, schakelaars en keuzelijsten voor helderheid, kleuren, eco-modus, druktijden
enzovoort), één diagnostische sensor per knop met de naam en de doelen, en
één tekstentiteit per knopactie met de doellijst, bijvoorbeeld
`2.5:4, 2.5:5=50` (`subnet.device:channel`, optioneel `=level`). Als u de
tekst bewerkt, worden de doelen van het paneel herschreven, zoals op het tabblad Button
setting van HDL Buspro Setup Tool. De acties `buspro.set_panel_button_target` en
`buspro.clear_panel_button_target` wijzigen afzonderlijke doelen.

### Dimmers

Ondersteunde dimmers kunnen connectiviteit, maximale helderheid per kanaal,
lasttype en de door het protocol gemelde minimale helderheid tonen. `Not reported` betekent
dat het apparaat de sentinelwaarde van het protocol teruggaf in plaats van een bruikbare
waarde. Dimmers met instellingen in de modeltabel tonen die als getal- en keuzelijstentiteiten.
Ze worden bij het opstarten gelezen en na elke bevestigde schrijfactie opnieuw gelezen.

### Kleurlampen (RGB / RGBW)

Drie of vier kanalen van een dimmer die een gekleurde ledstrip aansturen, kunnen
worden gegroepeerd tot één `light` met een RGB- of RGBW-kleurkiezer. Vul de
kanalen in bij **Kleurgroepen (RGB / RGBW)** in de kanaalstap van de dimmer, in
de volgorde rood, groen, blauw (en wit), en scheid groepen met `;`, bijvoorbeeld
`1, 2, 3; 4, 5, 6`. Gegroepeerde kanalen hebben geen eigen lamp meer. Elke kleur
wordt als een normaal kanaalniveau verzonden, dus elke dimmer werkt. Zie
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI:** op een `SB-DN-DALI64` wordt een armatuur die per kleur een eigen
DALI-adres gebruikt (meerkanaals DT6-drivers) op dezelfde manier gegroepeerd,
met zijn DALI-kanalen. Armaturen die kleur of kleurtemperatuur op één adres
ontvangen (DALI-2 DT8, bijv. achter een HDL-MDL64-BP.53) worden niet
ondersteund: het Buspro-kleurcommando is niet openbaar gedocumenteerd. Heeft u
zo'n controller, open dan een issue **Unsupported device** met een
`buspro.telegram`-debuglog terwijl u in de HDL-software enkele kleuren en
kleurtemperaturen instelt.

### Multisensoren

Multisensoren met instellingen in de modeltabel tonen die als getal- en schakelaarentiteiten
(PIR-gevoeligheid, compensatie, sensoren in-/uitschakelen, leds, constante
verlichting).

### Logicacontroller

`HDL-MCLog.431` biedt alleen-lezen entiteiten voor connectiviteit, firmwareversie, laatst
gezien en logicagebeurtenissen. Sommige firmware beantwoordt de standaard firmwarequery
niet; in dat geval blijft de firmware-entiteit niet beschikbaar. Logicablokken zijn niet
schrijfbaar, omdat wijzigingen de programmering van de controller kunnen overschrijven.

## Services

Met meer dan één Buspro-gateway voegt u `gateway` toe aan de serviceaanroep:
de ID van de configuratie-invoer, de titel ervan, de host van de gateway of
`yaml`. Een aanroep die naar meerdere gateways kan gaan, wordt geweigerd en
verzendt niets. Paneelservices vinden de gateway van het paneel zelf als maar
één gateway het paneel heeft.

- `buspro.activate_scene` — voert een scène uit: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — stelt een universele schakelaar in: `address`,
  `switch_number`, `status` (`1` aan, `0` uit).
- `buspro.send_message` — verzendt een ruw telegram: `address`, `operate_code`
  (twee bytes), `payload` (lijst met bytes).
- `buspro.set_panel_button_target` — stelt één doel van een paneelknop in:
  `address`, `button`, `action` (`first`/`second`), `position` (vanaf 1;
  zonder deze waarde wordt het doel aan het einde toegevoegd), `target_address`, `channel`,
  `level` (standaard 100).
- `buspro.clear_panel_button_target` — verwijdert het doel op `position` (latere
  doelen schuiven op), of zonder `position` alle doelen van die actie.

`buspro.send_message` verzendt een ruwe protocolopdracht en mag alleen worden gebruikt met
een geverifieerde HDL-bewerkingscode en payload.

<a id="platform-yaml-configuration-legacy"></a>

## Platform-YAML-configuratie (verouderd)

Platformitems definiëren afzonderlijke entiteiten onder de Home Assistant-domeinen
(`light`, `switch`, `cover`, `fan`, `climate`, `sensor`, `binary_sensor`), terwijl
de gateway via de UI wordt beheerd.

**Opmerking**: Gebruik voor nieuwe apparaten **Configureren > Apparaat toevoegen** of
[apparaatgerichte YAML](DUAL_MODE_YAML.md). Die groeperen de entiteiten
onder hun apparaat en gebruiken de mogelijkheden van het model. Platformitems zijn
nuttig voor:
- Apparaten met niet-standaard of verouderde profielen
- Migratie vanaf oudere Buspro-integraties
- De opties voor [opdrachtbevestiging](#command-confirmation), die alleen
  platformitems hebben

### YAML-syntaxisvoorbeeld

Voeg dit toe aan uw `configuration.yaml`:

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

### Platformconfiguratie

`light`, `switch`, `cover` en `fan` gebruiken een `devices`-mapping met als sleutel
`subnet.device.channel` (bijvoorbeeld `"1.5.2"`). `climate`, `sensor` en
`binary_sensor` gebruiken een `devices`-lijst waarvan elk item een `address` heeft.

| Platform | Opties |
| --- | --- |
| `light`, `fan` | Platform: `running_time` (standaardovergang, seconden), `ack_retry_enabled` (standaard `true`). Apparaat: `name`, `running_time`, `dimmable` (standaard `true`), `ack_retry_enabled`. |
| `switch` | Apparaat: `name`. |
| `cover` | Apparaat: `name`, `invert` (openen en sluiten omwisselen). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` standaard, of `ac`), `floor_heating_device_type` (`dlp` of `module`), `channel` (1-6, modulekanaal), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` van het verwarmingsrelais, voor de status verwarmen/inactief), `min_temp`, `max_temp`, `precision` (`1`, `0.5` of `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (sensorprofiel, bijv. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (seconden, `0` = niet pollen). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, of `universal_switch`, `single_channel`, `dry_contact` met `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Alle apparaten accepteren ook `object_id` (slug van de entiteit-ID) en `unique_id`;
`light`, `switch`, `cover`, `fan` en `climate` accepteren de opties voor
[opdrachtbevestiging](#command-confirmation).

## Ontwikkeling

### De testsuites uitvoeren

De tests draaien zonder geïnstalleerde Home Assistant (ze gebruiken lichte stubs).
Elk bestand draait als afzonderlijk script, net als in CI; vanuit de hoofdmap van de repository:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` dekt de `pybuspro`-bibliotheek: het parsen van telegrammen,
instellingenprotocollen, opdrachtbevestiging en transport. `tests/buspro_integration/`
dekt de kant van Home Assistant: config flow, configuratie, platforms, services, de
apparaatcatalogus en YAML-normalisatie.
