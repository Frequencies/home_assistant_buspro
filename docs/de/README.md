# HDL Buspro für Home Assistant

[🇧🇾 Беларуская](../be/README.md) | 🇩🇪 Deutsch | [🇬🇧 English](../../README.md) | [🇪🇸 Español](../es/README.md) | [🇫🇷 Français](../fr/README.md) | [🇮🇹 Italiano](../it/README.md) | [🇳🇱 Nederlands](../nl/README.md) | [🇳🇴 Norsk](../no/README.md) | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# Mit der HDL-Buspro-Integration steuern Sie Ihr HDL-Buspro-System aus Home Assistant.

## Installation

### HACS (empfohlen)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. **HACS > Integrationen** öffnen.
2. Das Drei-Punkte-Menü öffnen und **Benutzerdefinierte Repositories** wählen.
3. `https://github.com/Frequencies/home_assistant_buspro` mit der Kategorie
   **Integration** hinzufügen.
4. Nach **HDL Buspro** suchen, den Eintrag öffnen und **Herunterladen** wählen.
5. Home Assistant neu starten, wenn HACS dazu auffordert.

Weitere Versionen können danach über **HACS > Integrationen** installiert
werden. Home Assistant nach jedem Integrationsupdate neu starten.

### Manuelle Installation

1. Das Repository der Integration herunterladen.
2. Dessen Verzeichnis `custom_components/buspro` nach
   `/config/custom_components/buspro` in Home Assistant kopieren.
3. Home Assistant neu starten.

## Ersteinrichtung

### Gateway-Konfiguration
1. **Einstellungen > Geräte & Dienste > Integration hinzufügen** öffnen und
   **HDL Buspro** auswählen.
2. Gateway-Host und UDP-Ports eingeben. Port `6000` ist der übliche Standard.
3. Eine freie Home-Assistant-Buspro-Adresse im Format `subnet.device` eingeben.
   Der Standard ist `200.200`; die Adresse darf keinem anderen Buspro-Gerät gehören.

### Geräte hinzufügen
Nach der Gateway-Konfiguration:

1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen.
2. **Gerät hinzufügen** wählen, um ein physisches Buspro-Modul hinzuzufügen.
3. **Den Gerätetyp auswählen** (Relais, Dimmer, Jalousie-/Rollladensteuerung,
   Fußbodenheizungsmodul, Multisensor / Panelsensor usw.).
4. **Den Gerätenamen** (z. B. "Wohnzimmerlicht"), die **Buspro-Adresse** im
   Format `subnet.device` (z. B. `1.5`) und das **genaue Modell** eingeben, das
   zu Ihrer Hardware passt.
5. **Jeden Kanal benennen** — leer lassen, um einen Kanal zu deaktivieren.
6. **Absenden** wählen.

Home Assistant gruppiert die Entitäten im Geräteregister automatisch nach physischem Modul.

**UI- und YAML-Konfigurationsbeispiele für alle Gerätetypen finden Sie in [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Geräte bearbeiten

Zum Ändern eines bestehenden Geräts **Konfigurieren > Gerät bearbeiten** öffnen. Sie können:
- Das Gerät umbenennen
- Einzelne Kanäle umbenennen, aktivieren oder deaktivieren
- Das Modell ändern (das kann die Kanalanzahl verändern)
- Das Gerät vollständig entfernen

UI-verwaltete Geräte lassen sich vollständig bearbeiten. Ältere YAML-Geräte können Namenseinstellungen im Register anbieten, ihre Protokollkonfiguration muss aber weiterhin in YAML geändert werden. Home Assistant nach YAML-Änderungen neu starten.

### Kurzbeispiel: 4-Kanal-Relaismodul hinzufügen

1. Modell: `HDL-MR0410.431` (4 Relaiskanäle)
2. Buspro-Adresse: `1.10`
3. Gerätename: "Raumrelais"
4. Kanalnamen: "Deckenleuchte", "Wandlampe", "", "Ventilator"
5. **Absenden** wählen

Home Assistant erstellt einen Schalter pro benanntem Kanal: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` und `switch.hdl_buspro_relay_1_10_4`, mit den Namen
"Deckenleuchte", "Wandlampe" und "Ventilator". Kanal 3 hat keinen Namen und bleibt
daher deaktiviert. Entitäts-IDs können in Home Assistant umbenannt werden.

Vollständige UI- und YAML-Beispiele für alle Gerätetypen finden Sie unter **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Konfigurationsoptionen

Die Buspro-Integration unterstützt sowohl **UI-basierte Einrichtung** als auch **YAML-Konfiguration**:

### UI-Einrichtung
Der einfachste Weg, Geräte hinzuzufügen — siehe **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** für Schritt-für-Schritt-Beispiele aller Gerätetypen.

### YAML-Konfiguration
Geräte können auch unter `buspro: devices:` in `configuration.yaml` aufgeführt
werden, in zwei Formaten, die sich mischen lassen:
- **Gerätezentriert** — ein Gerät mit seinem `device_type` und seinen `channels`;
  eingerichtet genau wie ein in der UI hinzugefügtes Gerät, mit denselben
  Entitäts-IDs
- **Entitätszentriert** — ein Sensorgerät mit einer Liste von `entities`
  (Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung, Trockenkontakte)

Die älteren Plattform-Einträge (`light:` mit `platform: buspro` …) werden unter
[Plattform-YAML-Konfiguration](#platform-yaml-configuration-legacy) beschrieben.

**Vollständige YAML-Dokumentation, Beispiele und Best Practices finden Sie in [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (auch verfügbar auf [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](DUAL_MODE_YAML.md) | [Español](../es/DUAL_MODE_YAML.md) | [Français](../fr/DUAL_MODE_YAML.md) | [Italiano](../it/DUAL_MODE_YAML.md) | [Nederlands](../nl/DUAL_MODE_YAML.md) | [Norsk](../no/DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Befehlsbestätigung

Als Plattform-YAML-Einträge definierte Geräte können warten, bis das Gerät
jeden Befehl bestätigt.

- **Ohne Bestätigung** (Standard): Ein Befehl wird einmal gesendet, und Home
  Assistant zeigt den neuen Zustand sofort an. Lichter und Ventilatoren senden
  einen Befehl einmal erneut, wenn das Gerät nicht innerhalb von 0,8 s
  geantwortet hat (`ack_retry_enabled`).
- **Mit Bestätigung:** Die Aktion wartet, bis das Gerät antwortet. Ein Befehl
  gilt als bestätigt, wenn das Gerät seine Antwort darauf sendet: bei Lichtern,
  Schaltern und Ventilatoren die Kanalantwort mit Erfolg, bei Jalousien die
  Vorhangantwort für den angesteuerten Kanal, bei Klimapanels und
  Fußbodenheizung die Steuerantwort. Kommt innerhalb von `confirmation_timeout`
  keine Antwort, wird der Befehl erneut gesendet, bis zu `confirmation_retries`
  weitere Male. Ist er dann immer noch nicht bestätigt, schlägt die Aktion mit
  einem Fehler in Home Assistant fehl, und die Entität kehrt zum letzten vom
  Gerät gemeldeten Zustand zurück.

Verwenden Sie die Bestätigung dort, wo ein verlorener Befehl wichtig ist:
wichtige Lasten, Heizung oder ein Bus mit Störungen.

### Konfiguration

Verfügbar für Plattform-YAML-Einträge vom Typ `light`, `switch`, `cover`, `fan`
und `climate` (in der UI oder als gerätezentriertes YAML hinzugefügte Geräte
haben diese Optionen nicht):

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

**Parameter:**
- `enable_confirmation` (boolean, Standard: `false`) — Bestätigung aktivieren/deaktivieren
- `confirmation_timeout` (float, Standard: `5.0`) — Wartezeit in Sekunden für jede Antwort (0.1-60)
- `confirmation_retries` (integer, Standard: `3`) — Zusätzliche Versuche nach dem ersten (0-10)

**Empfohlene Einstellungen:**
- Relais/Schalter/Licht/Ventilator: `timeout: 5.0`, `retries: 3`
- Jalousie/Vorhang: `timeout: 10.0`, `retries: 2` (mechanisch, langsamer)
- Klima: `timeout: 5.0`, `retries: 3`

Vollständige Beispiele finden Sie unter **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Wichtige Änderungen in 2.2.0

Lesen Sie diesen Abschnitt vor dem Upgrade von 2.1.x.

> [!WARNING]
> Diese Version ändert die Zuständigkeit für Geräte, die Erzeugung von Kanälen,
> die Bedeutung von Panel-Ereignissen und den Konstruktor der eingebetteten
> Python-Bibliothek. Arbeiten Sie die Upgrade-Checkliste ab, bevor Sie
> Legacy-YAML entfernen.

1. **Installationsspezifische Geräte sind nicht mehr in die Integration eingebaut.**
   Geräteadressen, Namen, Kanalzuordnungen und Geräteanzahl gehören jetzt zu
   den Optionen des Konfigurationseintrags oder zum Geräteregister von Home
   Assistant. Der Gerätekatalog enthält nur noch Hardware-Fähigkeiten.

2. **UI-verwaltete Relaismodule verwenden ihre physische Kanalanzahl.**
   `HDL-MR1210.433` stellt immer 12 Kanalplätze bereit und
   `HDL-MR1610.433` immer 16. Ein bestehendes Gerät kann nicht unter die
   physische Kanalanzahl seines Modells reduziert werden.

3. **Ein leerer Kanalname deaktiviert den Kanal.**
   Deaktivierte Kanäle werden nicht instanziiert, erzeugen keine
   Protokollobjekte und werden von der Integration im Entitätsregister als
   deaktiviert markiert. Die Eingabe eines Namens aktiviert den Kanal wieder.

4. **Das genaue Modell bestimmt die erzeugten Entitäten.**
   Ein generisches `HDL panel` hat keine bekannte Tastenanzahl. Wählen Sie das
   physische Modell, um Tastenereignisse zu erzeugen. Eine Modelländerung lädt
   den Konfigurationseintrag neu.

5. **Home Assistant hat eine eigene Buspro-Adresse.**
   Bestehende Konfigurationseinträge werden auf `200.200` migriert. Diese
   Adresse muss im Buspro-Netzwerk frei sein und kann unter
   **Konfigurieren > Gateway-Einstellungen** geändert werden.

6. **Die Quell-IP der Pakete ist nicht mehr fest codiert.**
   Die Integration leitet sie aus der Route zum konfigurierten Gateway ab. Ein
   Home-Assistant-Host mit mehreren Netzwerkschnittstellen muss das Gateway
   über die vorgesehene LAN-Schnittstelle routen.

7. **Panel-Aktionsereignisse werden jetzt dekodiert.**
   Automatisierungen, die alte rohe Aktionswerte verwenden, sollten geprüft
   werden. Ereignisse verwenden `channel_on`, `channel_off`, `channel_level`,
   `scene`, `universal_switch_on` oder `universal_switch_off`, mit Ziel- und
   Zusammenfassungsattributen, soweit diese ermittelt werden können.

8. **Die eingebettete Python-API hat sich geändert.**
   Wer `pybuspro.Buspro` direkt verwendet, muss `client_address` angeben; siehe
   [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

Die Integration liest während der Migration weiterhin Legacy-YAML-Entitäten.
Konfigurieren Sie denselben physischen Kanal nicht gleichzeitig in YAML und
über die UI. Andernfalls können doppelte Entitäten und doppelte
Protokollabonnements entstehen.

## Upgrade-Checkliste

1. Home Assistant nach dem Ersetzen der Komponente neu starten.
2. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen.
3. Gateway-Host, Ports und die freie Buspro-Adresse von Home Assistant prüfen.
4. Jedes physische Gerät öffnen und sein genaues Modell auswählen.
5. Jeden Relaiskanalnamen prüfen. Leere Kanäle bleiben absichtlich deaktiviert.
6. Automatisierungen prüfen, die Panel-Aktionsereignisse verwenden.
7. Migrierte YAML-Entitäten erst entfernen oder auskommentieren, wenn ihre
   UI-verwalteten Ersatzentitäten die erwarteten Entitäts-IDs behalten haben.

## Gateway-Einrichtung

Fügen Sie **HDL Buspro** über **Einstellungen > Geräte & Dienste** hinzu und konfigurieren Sie:

- **Host**: Hostname oder IPv4-Adresse des HDL-IP-Gateways.
- **Port**: primärer UDP-Port, normalerweise `6000`.
- **UDP-Sende-/Empfangsports**: nur für ein nicht standardmäßiges Gateway ändern.
- **Buspro-Adresse von Home Assistant**: eine freie `subnet.device`-Identität,
  z. B. der Migrationsstandard `200.200`.

UDP hat keinen Verbindungs-Handshake. Die Einrichtung prüft Adressauflösung,
Routing und das Anlegen des lokalen Empfangssockets, ohne anzunehmen, dass
unter einer fest codierten Buspro-Adresse ein Gerät vorhanden ist.

## Geräteverwaltung

Öffnen Sie **Konfigurieren** in der Integration und wählen Sie:

- **Gateway-Einstellungen**, um Netzwerkeinstellungen und Client-Identität zu aktualisieren.
- **Gerät hinzufügen**, um Gerätetyp, Modell, Buspro-Adresse und Kanal- oder
  Funktionsnamen auszuwählen.
- **Gerät bearbeiten**, um Kanäle umzubenennen, Kanäle zu aktivieren oder zu
  deaktivieren, ein UI-verwaltetes Gerät zu entfernen oder das Modell eines
  vorhandenen Registergeräts zu korrigieren.

Physische Adressen werden in Home Assistant als Seriennummer des Geräts angezeigt.
Entitäten eines physischen Moduls gehören zum selben Eintrag im
Geräteregister.

## Unterstützte Modelle

| Modell | Unterstützung in Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Metadaten des Gateway-Geräts |
| `HDL-MCLog.431` | Konnektivität, Firmware-Abfrage, zuletzt gesehen, Logikereignisse |
| `HDL-MR0410.431` | 4 Relaiskanäle |
| `HDL-MR0810.432` | 8 Relaiskanäle |
| `HDL-MR1210.433` | 12 Relaiskanäle |
| `HDL-MR1610.433` | 16 Relaiskanäle |
| `HDL-MR0416.431` | 4 Hochleistungs-Relaiskanäle |
| `HDL-MR0416C.431` | 4 Hochleistungs-Relaiskanäle |
| `HDL-MR0416D.431` | 4 Hochleistungs-Relaiskanäle |
| `HDL-MR0816.432` | 8 Hochleistungs-Relaiskanäle |
| `HDL-MR0816C.232` | 8 Hochleistungs-Relaiskanäle |
| `HDL-MR0816D.432` | 8 Hochleistungs-Relaiskanäle |
| `HDL-MR1216.433` | 12 Hochleistungs-Relaiskanäle |
| `HDL-MR1616.434` | 16 Hochleistungs-Relaiskanäle |
| `HDL-MR1216D.433` | 12 Hochleistungs-Relaiskanäle |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 Hochstrom-Relaiskanäle |
| `HDL-MD0206.432` | 2 Dimmkanäle |
| `HDL-MD0403.432` | 4 Dimmkanäle |
| `HDL-MD0602.432` | 6 Dimmkanäle |
| `HDL-MDT0203.433` | 2 Phasenabschnitt-Dimmkanäle |
| `HDL-MDT0203.532` | 2 Phasenabschnitt-Dimmkanäle |
| `HDL-MDT04015.433` | 4 Phasenabschnitt-Dimmkanäle |
| `HDL-MDT04015.532` | 4 Phasenabschnitt-Dimmkanäle |
| `HDL-MDT06015.433` | 6 Phasenabschnitt-Dimmkanäle |
| `HDL-MDT06015.533` | 6 Phasenabschnitt-Dimmkanäle |
| `HDL-MDLED0605.432` | 6 Dimmkanäle und Diagnose; Einstellungen pro Kanal: untere Grenze, obere Grenze, maximale Dimmung, Dimmkurve |
| `HDL-MRDA0610.432` | 6 Dimmkanäle zur Vorschaltgerätesteuerung |
| `HDL-MRDA0610.433` | 6 Dimmkanäle zur Vorschaltgerätesteuerung |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 Dimmkanäle (1-2) und 10 Relaiskanäle (3-12) |
| `SB-DN-DALI64` | Bis zu 64 DALI-Kanäle; Einstellungen pro Kanal (standardmäßig deaktiviert, die benötigten aktivieren): untere Grenze, obere Grenze, Fehlerpegel, Einschaltpegel |
| `HDL-MS04.432` | 4 Trockenkontaktkanäle |
| `HDL-MS24.232` | 24 Trockenkontaktkanäle |
| `HDL-MSP02.4C` | Temperatur, Beleuchtungsstärke, Bewegung; Einstellungen: PIR-Empfindlichkeit, Temperatur- und Beleuchtungsstärkekompensation, Sensorfreigaben, PIR-LED, Konstantlichtregelung |
| `HDL-MSP07M.4C` | Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung, zwei Kontakte; Einstellungen: PIR-Empfindlichkeit, Temperaturkompensation, Sensor- und Trockenkontaktfreigaben, LEDs, Konstantlichtregelung |
| `HDL-MS08M.4C` | Temperatur, Beleuchtungsstärke, Bewegung |
| `HDL-MS12M.4C` | Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung, zwei Kontakte |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Temperatur und Panel-Aktionen |
| `HDL-MPTL4.460` | Temperatur und Panel-Aktionen |
| `HDL-MP4S/TILE.48` | Temperatur, vier Tastenereignisse, Panel-Aktionen; Einstellungen: wie bei `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperatur, zwei Tastenereignisse, Panel-Aktionen; Einstellungen: Helligkeit / Farben / RGB-Modus der Anzeige, Hintergrundbeleuchtung, Eco-Modus, Druckzeiten, minimale Dimmung, Sperre, Aufwecken, Annäherung, Temperaturübertragung / -kompensation |
| `HDL-MP4B-A/TILE.48` | Temperatur, vier Tastenereignisse, Panel-Aktionen; Einstellungen: wie bei `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperatur, vier Tastenereignisse, Panel-Aktionen; Einstellungen: wie bei `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperatur, zwei Tastenereignisse, Panel-Aktionen |
| `HDL-MP4B.480` | Temperatur, vier Tastenereignisse, Panel-Aktionen |
| `HDL-MPL8.431` | Temperatur, acht Tastenereignisse, Panel-Aktionen |
| `HDL-M/PT4.1` | Temperatur, vier Tastenereignisse, Panel-Aktionen |
| `HDL-MFH04.432` | 4 Fußbodenheizungskanäle |
| `HDL-MFH06.432` | 6 Fußbodenheizungskanäle |
| `HDL-M/HVAC8.1` | Klimaanlagen-Entitäten |
| `HDL-MPED4.431` | Klimaanlagen-Entitäten |
| `HDL-MW02.431` | 2 Vorhang-/Jalousiekanäle |
| `HDL-MWM45.431` | Vorhang-/Jalousie-Entitäten (konfigurierbare Kanäle) |

Generische Profile für Klimaanlage, Vorhang, drehzahlgeregelten Ventilator,
Ein/Aus-Ventilator, Universalschalter und Panel sind ebenfalls verfügbar. Ihre
physische Adresse und eine eventuell konfigurierbare Ausgangsanzahl gibt der
Benutzer an; sie gehören nicht zum Installationsbestand.

Einige Modelle werden über eine Familienzuordnung oder generische
Protokollkompatibilität hinzugefügt. Beim Start der Integration protokolliert
Buspro für diese Modelle ausdrückliche Hinweise zur Modellunterstützung (zum
Beispiel modellvalidiertes oder per Familie zugeordnetes Verhalten) zusammen
mit den erkannten physischen Adressen.

Für Legacy-YAML-Geräte ergänzt die Integration fehlende Profile jetzt anhand
der Modelldaten aus dem Katalog. Unbekannte Modelle und nicht unterstützte
Profilangaben werden beim Start als Warnungen gemeldet und fallen dann auf das
generische Verhalten `sensor_status` zurück, damit die Einrichtung
funktionsfähig bleibt.

## Hilfsprogramm zur Katalogpflege

Um den Katalog der Integration mit der gepflegten offiziellen HDL-Modellliste
zu vergleichen, führen Sie aus:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

Das Hilfsprogramm liest `custom_components/buspro/catalog/official_models.json` und
gibt aus:

- offizielle Modelle, die in `DEVICE_CATALOG` fehlen
- Katalogmodelle, die nicht in der offiziellen Liste stehen
- virtuelle generische Modelle, die nur in der Integration existieren

Verwenden Sie den strikten Modus für Prüfungen im CI-Stil (Exit-Code ungleich
null, wenn offizielle Modelle im Katalog fehlen):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Verhalten der Entitäten

### Relais

Ein gemeinsamer Koordinator fragt den Relaisstatus einmal pro physischem Modul
ab und verteilt die Antwort an alle aktivierten Kanalentitäten. Deaktivierte
Kanäle abonnieren den Bus nicht und fragen ihn nicht ab.

### Panels

Bekannte Tasterpanels erstellen pro physischer Taste eine `event`-Entität, ein
`Action`-Ereignis und einen `Last action`-Sensor. Die Tastenereignis-Entitäten
der UI stellen empfangene physische Buspro-Tastentelegramme dar; sie simulieren
keinen Tastendruck an der Hardware.

Panels mit Einstellungen in der Modelltabelle erhalten außerdem
Konfigurationsentitäten (Zahlen, Schalter und Auswahlen für Helligkeit, Farben,
Eco-Modus, Druckzeiten usw.), pro Taste einen Diagnosesensor mit ihrem Namen
und ihren Zielen und pro Tastenaktion eine Textentität mit ihrer Zielliste, zum
Beispiel `2.5:4, 2.5:5=50` (`subnet.device:channel`, optional `=level`). Das
Bearbeiten des Textes schreibt die Ziele des Panels neu, wie der Reiter Button
setting im HDL Buspro Setup Tool. Die Aktionen
`buspro.set_panel_button_target` und `buspro.clear_panel_button_target` ändern
einzelne Ziele.

### Dimmer

Unterstützte Dimmer können Konnektivität, maximale Helligkeit pro Kanal,
Lasttyp und die vom Protokoll gemeldete minimale Helligkeit bereitstellen.
`Not reported` bedeutet, dass das Gerät den Sentinel-Wert des Protokolls statt
eines verwertbaren Wertes zurückgegeben hat. Dimmer mit Einstellungen in der
Modelltabelle stellen diese als Zahlen- und Auswahlentitäten bereit. Sie werden
beim Start gelesen und nach jedem bestätigten Schreibvorgang erneut gelesen.

### Farblichter (RGB / RGBW)

Drei oder vier Kanäle eines Dimmers, die einen farbigen LED-Streifen ansteuern,
lassen sich zu einem einzigen `light` mit RGB- oder RGBW-Farbwähler
zusammenfassen. Tragen Sie die Kanäle im Kanalschritt des Dimmers unter
**Farbgruppen (RGB / RGBW)** in der Reihenfolge Rot, Grün, Blau (und Weiß) ein
und trennen Sie Gruppen mit `;`, zum Beispiel `1, 2, 3; 4, 5, 6`. Gruppierte
Kanäle haben kein eigenes Licht mehr. Jede Farbe wird als normaler Kanalpegel
gesendet, daher funktioniert jeder Dimmer. Siehe
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI:** Am `SB-DN-DALI64` wird eine Leuchte, die je Farbe eine eigene
DALI-Adresse nutzt (mehrkanalige DT6-Treiber), auf dieselbe Weise mit ihren
DALI-Kanälen gruppiert. Leuchten, die Farbe oder Farbtemperatur über eine
einzige Adresse erhalten (DALI-2 DT8, z. B. an einem HDL-MDL64-BP.53), werden
nicht unterstützt: Der Buspro-Farbbefehl ist nicht öffentlich dokumentiert.
Wenn Sie einen solchen Controller haben, eröffnen Sie ein Issue
**Unsupported device** mit einem `buspro.telegram`-Debug-Log, während Sie in
der HDL-Software einige Farben und Farbtemperaturen einstellen.

### Multisensoren

Multisensoren mit Einstellungen in der Modelltabelle stellen diese als Zahlen-
und Schalterentitäten bereit (PIR-Empfindlichkeit, Kompensation,
Sensorfreigaben, LEDs, Konstantlichtregelung).

### Logik-Controller

`HDL-MCLog.431` stellt schreibgeschützte Entitäten für Konnektivität,
Firmware-Version, zuletzt gesehen und Logikereignisse bereit. Manche Firmware
antwortet nicht auf die Standard-Firmware-Abfrage; in diesem Fall bleibt die
Firmware-Entität nicht verfügbar. Logikblöcke sind nicht beschreibbar, weil
ihre Änderung die Programmierung des Controllers überschreiben kann.

## Dienste

Bei mehr als einem Buspro-Gateway fügen Sie dem Dienstaufruf `gateway` hinzu:
die ID des Konfigurationseintrags, seinen Titel, den Host des Gateways oder
`yaml`. Ein Aufruf, der an mehrere Gateways gehen könnte, wird abgelehnt und
sendet nichts. Panel-Dienste finden das Gateway des Panels selbst, wenn nur
eines es hat.

- `buspro.activate_scene` — eine Szene ausführen: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — einen Universalschalter setzen: `address`,
  `switch_number`, `status` (`1` ein, `0` aus).
- `buspro.send_message` — ein rohes Telegramm senden: `address`, `operate_code`
  (zwei Bytes), `payload` (Liste von Bytes).
- `buspro.set_panel_button_target` — ein Ziel einer Panel-Taste setzen:
  `address`, `button`, `action` (`first`/`second`), `position` (ab 1 gezählt;
  ohne Angabe wird das Ziel am Ende angehängt), `target_address`, `channel`,
  `level` (Standard 100).
- `buspro.clear_panel_button_target` — entfernt das Ziel an `position` (spätere
  Ziele rücken nach oben) oder ohne `position` alle Ziele dieser Aktion.

`buspro.send_message` sendet einen rohen Protokollbefehl und sollte nur mit
einem geprüften HDL-Operationscode und Payload verwendet werden.

<a id="platform-yaml-configuration-legacy"></a>

## Plattform-YAML-Konfiguration (Legacy)

Plattform-Einträge definieren einzelne Entitäten unter den Home-Assistant-Domänen
(`light`, `switch`, `cover`, `fan`, `climate`, `sensor`, `binary_sensor`),
während das Gateway in der UI verwaltet wird.

**Hinweis**: Neue Geräte sollten **Konfigurieren > Gerät hinzufügen** oder
[gerätezentriertes YAML](DUAL_MODE_YAML.md) verwenden, die die Entitäten unter
ihrem Gerät gruppieren und die Funktionen des Modells nutzen. Plattform-Einträge
sind nützlich für:
- Geräte mit nicht standardmäßigen oder älteren Profilen
- Migration von älteren Buspro-Integrationen
- Die Optionen der [Befehlsbestätigung](#command-confirmation), die nur
  Plattform-Einträge haben

### YAML-Syntaxbeispiel

Fügen Sie Folgendes zu Ihrer `configuration.yaml` hinzu:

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

### Plattformkonfiguration

`light`, `switch`, `cover` und `fan` erwarten eine `devices`-Zuordnung mit
Schlüsseln im Format `subnet.device.channel` (zum Beispiel `"1.5.2"`).
`climate`, `sensor` und `binary_sensor` erwarten eine `devices`-Liste, deren
Einträge eine `address` haben.

| Plattform | Optionen |
| --- | --- |
| `light`, `fan` | Plattform: `running_time` (Standard-Übergangszeit, Sekunden), `ack_retry_enabled` (Standard `true`). Gerät: `name`, `running_time`, `dimmable` (Standard `true`), `ack_retry_enabled`. |
| `switch` | Gerät: `name`. |
| `cover` | Gerät: `name`, `invert` (Öffnen und Schließen vertauschen). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` als Standard oder `ac`), `floor_heating_device_type` (`dlp` oder `module`), `channel` (1-6, Modulkanal), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` des Heizungsrelais, für den Zustand Heizen/Leerlauf), `min_temp`, `max_temp`, `precision` (`1`, `0.5` oder `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (Sensorprofil, z. B. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (Sekunden, `0` = keine Abfrage). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2` oder `universal_switch`, `single_channel`, `dry_contact` mit `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Alle Geräte akzeptieren außerdem `object_id` (Slug der Entitäts-ID) und
`unique_id`; `light`, `switch`, `cover`, `fan` und `climate` akzeptieren die
Optionen der [Befehlsbestätigung](#command-confirmation).

## Entwicklung

### Test-Suites ausführen

Die Tests laufen ohne installiertes Home Assistant (sie verwenden schlanke Stubs).
Jede Datei läuft als eigenes Skript, wie in der CI; aus dem Stammverzeichnis
des Repositorys:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` deckt die Bibliothek `pybuspro` ab: Telegramm-Parsing,
Einstellungsprotokolle, Befehlsbestätigung und Transport. `tests/buspro_integration/`
deckt die Home-Assistant-Seite ab: Config Flow, Einrichtung, Plattformen, Dienste,
den Gerätekatalog und die YAML-Normalisierung.
