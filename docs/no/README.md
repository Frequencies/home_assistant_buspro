# HDL Buspro for Home Assistant

[🇧🇾 Беларуская](../be/README.md) | [🇩🇪 Deutsch](../de/README.md) | [🇬🇧 English](../../README.md) | [🇪🇸 Español](../es/README.md) | [🇫🇷 Français](../fr/README.md) | [🇮🇹 Italiano](../it/README.md) | [🇳🇱 Nederlands](../nl/README.md) | 🇳🇴 Norsk | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# Med HDL Buspro-integrasjonen kan du styre HDL Buspro-systemet ditt fra Home Assistant.

## Installasjon

### HACS (anbefalt)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Åpne **HACS > Integrasjoner**.
2. Åpne menyen med tre prikker, og velg **Egendefinerte repositorier**.
3. Legg til `https://github.com/Frequencies/home_assistant_buspro` med
   kategorien **Integrasjon**.
4. Søk etter **HDL Buspro**, åpne den, og velg **Last ned**.
5. Start Home Assistant på nytt når HACS ber om det.

Senere versjoner kan deretter installeres fra **HACS > Integrasjoner**. Start
Home Assistant på nytt etter hver oppdatering av integrasjonen.

### Manuell installasjon

1. Last ned integrasjonens repository.
2. Kopier katalogen `custom_components/buspro` til
   `/config/custom_components/buspro` i Home Assistant.
3. Start Home Assistant på nytt.

## Første oppsett

### Gatewaykonfigurasjon
1. Åpne **Innstillinger > Enheter og tjenester > Legg til integrasjon** og velg
   **HDL Buspro**.
2. Skriv inn gatewayvert og UDP-porter. Port `6000` er vanlig standard.
3. Skriv inn en ledig Buspro-adresse for Home Assistant på formatet
   `subnet.device`. Standardverdien er `200.200`; den må ikke tilhøre en annen
   Buspro-enhet.

### Legge til enheter
Etter at gatewayoppsettet er fullført:

1. Åpne **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**.
2. Velg **Legg til enhet** for å legge til en fysisk Buspro-modul.
3. **Velg enhetstypen** (Rele, Dimmer, Gardin-/rulleskoddstyring,
   Gulvvarmemodul, Multisensor / panelsensor osv.).
4. **Skriv inn enhetsnavnet** (f.eks. "Stuelys"), **Buspro-adressen** på
   formatet `subnet.device` (f.eks. `1.5`) og den **nøyaktige modellen** som
   samsvarer med maskinvaren din.
5. **Gi hver kanal et navn** — la feltet stå tomt for å deaktivere en kanal.
6. Velg **Send inn**.

Home Assistant grupperer entiteter automatisk etter fysisk modul i enhetsregisteret.

**UI- og YAML-konfigurasjonseksempler for alle enhetstyper finner du i [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Redigere enheter

For å endre en eksisterende enhet, åpne **Konfigurer > Rediger enhet**. Du kan:
- Gi enheten nytt navn
- Gi enkeltkanaler nytt navn, aktivere eller deaktivere dem
- Endre modell (dette kan endre antallet kanaler)
- Fjerne enheten helt

Enheter som administreres i grensesnittet, kan redigeres fullt ut. Eldre YAML-enheter kan vise navnekontroller for registeret, men protokollkonfigurasjonen deres må fortsatt endres i YAML. Start Home Assistant på nytt etter endringer i YAML.

### Raskt eksempel: Legge til en 4-kanals relémodul

1. Modell: `HDL-MR0410.431` (4 relékanaler)
2. Buspro-adresse: `1.10`
3. Enhetsnavn: "Romreleer"
4. Kanalnavn: "Taklampe", "Vegglampe", "", "Vifte"
5. Velg **Send inn**

Home Assistant oppretter én bryter per kanal med navn: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` og `switch.hdl_buspro_relay_1_10_4`, med navnene
"Taklampe", "Vegglampe" og "Vifte". Kanal 3 har ikke noe navn, så den forblir
deaktivert. Entitets-ID-er kan endres i Home Assistant.

Komplette UI- og YAML-eksempler for alle enhetstyper finner du i **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Konfigurasjonsalternativer

Buspro-integrasjonen støtter både **oppsett i grensesnittet** og **YAML-konfigurasjon**:

### Oppsett i grensesnittet
Den enkleste måten å legge til enheter på — se **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** for trinnvise eksempler for alle enhetstyper.

### YAML-konfigurasjon
Enheter kan også føres opp under `buspro: devices:` i `configuration.yaml`,
i to formater som kan kombineres:
- **Enhetssentrert** — en enhet med `device_type` og `channels`; settes opp
  akkurat som en enhet lagt til i grensesnittet, med de samme entitets-ID-ene
- **Entitetssentrert** — en sensorenhet med en liste over `entities`
  (temperatur, belysningsstyrke, luftfuktighet, bevegelse, tørrkontakter)

De eldre plattformoppføringene (`light:` med `platform: buspro` …) er beskrevet
under [Plattform-YAML-konfigurasjon](#platform-yaml-configuration-legacy).

**Fullstendig YAML-dokumentasjon, eksempler og beste praksis finner du i [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (også tilgjengelig på [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](../de/DUAL_MODE_YAML.md) | [Español](../es/DUAL_MODE_YAML.md) | [Français](../fr/DUAL_MODE_YAML.md) | [Italiano](../it/DUAL_MODE_YAML.md) | [Nederlands](../nl/DUAL_MODE_YAML.md) | [Norsk](DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Kommandobekreftelse

Enheter definert som plattformoppføringer i YAML kan vente på at enheten
bekrefter hver kommando.

- **Uten bekreftelse** (standard): en kommando sendes én gang, og Home
  Assistant viser den nye tilstanden med en gang. Lys og vifter sender en
  kommando på nytt én gang hvis enheten ikke har svart innen 0,8 s
  (`ack_retry_enabled`).
- **Med bekreftelse:** handlingen venter til enheten svarer. En kommando
  regnes som bekreftet når enheten sender svaret sitt på den: kanalsvaret med
  suksess for lys, brytere og vifter, gardinsvaret for den styrte kanalen for
  gardiner, og kontrollsvaret for AC-paneler og gulvvarme. Kommer det ikke
  noe svar innen `confirmation_timeout`, sendes kommandoen på nytt, opptil
  `confirmation_retries` ganger til. Er den fortsatt ikke bekreftet, mislykkes
  handlingen med en feil i Home Assistant, og entiteten går tilbake til den
  siste tilstanden enheten rapporterte.

Bruk det der en tapt kommando betyr noe: viktige laster, oppvarming eller en
buss med forstyrrelser.

### Konfigurasjon

Tilgjengelig for plattform-YAML-oppføringene `light`, `switch`, `cover`, `fan`
og `climate` (enheter lagt til i grensesnittet eller som enhetssentrert YAML
har ikke disse alternativene):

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

**Parametere:**
- `enable_confirmation` (boolsk, standard: `false`) — Aktiver/deaktiver bekreftelse
- `confirmation_timeout` (flyttall, standard: `5.0`) — Sekunder å vente på hvert svar (0.1-60)
- `confirmation_retries` (heltall, standard: `3`) — Ekstra forsøk etter det første (0-10)

**Anbefalte innstillinger:**
- Rele/Bryter/Lys/Vifte: `timeout: 5.0`, `retries: 3`
- Rullegardin/Gardin: `timeout: 10.0`, `retries: 2` (mekanisk, tregere)
- Klima: `timeout: 5.0`, `retries: 3`

Komplette eksempler finner du i **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Inkompatible endringer i 2.2.0

Les denne delen før du oppgraderer fra 2.1.x.

> [!WARNING]
> Denne versjonen endrer eierskap til enheter, opprettelse av kanaler,
> betydningen av panelhendelser og den innebygde Python-konstruktøren. Fullfør
> sjekklisten for oppgradering før du fjerner eldre YAML.

1. **Installasjonsspesifikke enheter er ikke lenger innebygd i integrasjonen.**
   Enhetsadresser, navn, kanaltilordninger og antall enheter hører nå til
   alternativene for konfigurasjonsoppføringen eller Home Assistants
   enhetsregister. Enhetskatalogen inneholder bare maskinvareegenskaper.

2. **Relémoduler som administreres i grensesnittet, bruker sitt fysiske antall kanaler.**
   `HDL-MR1210.433` har alltid 12 kanalplasser, og
   `HDL-MR1610.433` har alltid 16. En eksisterende enhet kan ikke reduseres
   til færre enn modellens fysiske antall kanaler.

3. **Et tomt kanalnavn deaktiverer kanalen.**
   Deaktiverte kanaler instansieres ikke, oppretter ikke protokollobjekter og
   merkes som deaktivert av integrasjonen i entitetsregisteret. Når du skriver
   inn et navn, aktiveres kanalen igjen.

4. **Den nøyaktige modellen styrer hvilke entiteter som opprettes.**
   Et generisk `HDL panel` har ikke noe kjent antall knapper. Velg den fysiske
   modellen for å opprette knapphendelser. Når du endrer modell, lastes
   konfigurasjonsoppføringen inn på nytt.

5. **Home Assistant har sin egen Buspro-adresse.**
   Eksisterende konfigurasjonsoppføringer migreres til `200.200`. Denne
   adressen må være ledig på Buspro-nettverket og kan endres under
   **Konfigurer > Gateway-innstillinger**.

6. **Kilde-IP for pakker er ikke lenger hardkodet.**
   Integrasjonen utleder den fra ruten til den konfigurerte gatewayen. En
   Home Assistant-vert med flere nettverksgrensesnitt må rute gatewayen
   gjennom det tiltenkte LAN-grensesnittet.

7. **Panelhandlingshendelser dekodes nå.**
   Automasjoner som bruker de gamle rå handlingsverdiene, bør kontrolleres.
   Hendelser bruker `channel_on`, `channel_off`, `channel_level`, `scene`,
   `universal_switch_on` eller `universal_switch_off`, med attributter for mål
   og sammendrag der de kan finnes.

8. **Det innebygde Python-API-et er endret.**
   Brukere som bruker `pybuspro.Buspro` direkte, må angi `client_address`; se
   [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

Integrasjonen leser fortsatt eldre YAML-entiteter under migreringen. Ikke ha
samme fysiske kanal i både YAML og konfigurasjonen som administreres i
grensesnittet, fordi det kan gi dupliserte entiteter og dupliserte
protokollabonnementer.

## Sjekkliste for oppgradering

1. Start Home Assistant på nytt etter at du har erstattet den egendefinerte komponenten.
2. Åpne **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**.
3. Kontroller gatewayverten, portene og den ledige Buspro-adressen for Home Assistant.
4. Åpne hver fysiske enhet og velg nøyaktig modell.
5. Kontroller navnet på hver relékanal. Tomme kanaler forblir deaktivert med vilje.
6. Kontroller automasjoner som bruker panelhandlingshendelser.
7. Fjern eller kommenter ut migrerte YAML-entiteter først når erstatningene
   som administreres i grensesnittet, har beholdt de forventede entitets-ID-ene.

## Gatewayoppsett

Legg til **HDL Buspro** fra **Innstillinger > Enheter og tjenester** og konfigurer:

- **IP-adresse**: vertsnavn eller IPv4-adresse for HDL IP-gatewayen.
- **Portnummer**: primær UDP-port, vanligvis `6000`.
- **UDP sendeport / UDP mottaksport**: endre disse bare for en gateway som ikke følger standard.
- **Home Assistant sin Buspro-adresse**: en ubrukt `subnet.device`-identitet,
  for eksempel migreringsstandarden `200.200`.

UDP har ikke noe håndtrykk for tilkobling. Oppsettet kontrollerer
adresseoppslag, ruting og opprettelse av den lokale mottakssocketen uten å
anta at det finnes en enhet på en hardkodet Buspro-adresse.

## Enhetsadministrasjon

Åpne **Konfigurer** på integrasjonen og velg:

- **Gateway-innstillinger** for å oppdatere nettverksinnstillinger og klientidentitet.
- **Legg til enhet** for å velge enhetstype, modell, Buspro-adresse og navn på
  kanaler eller funksjoner.
- **Rediger enhet** for å gi kanaler nytt navn, aktivere eller deaktivere
  kanaler, fjerne en enhet som administreres i grensesnittet, eller rette
  modellen til en eksisterende enhet i registeret.

Fysiske adresser vises i Home Assistant som enhetens serienummer. Entiteter
som tilhører én fysisk modul, er knyttet til samme oppføring i enhetsregisteret.

## Støttede modeller

| Modell | Støtte i Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Metadata for gatewayenheten |
| `HDL-MCLog.431` | Tilkobling, fastvareforespørsel, sist sett, logikkhendelser |
| `HDL-MR0410.431` | 4 relékanaler |
| `HDL-MR0810.432` | 8 relékanaler |
| `HDL-MR1210.433` | 12 relékanaler |
| `HDL-MR1610.433` | 16 relékanaler |
| `HDL-MR0416.431` | 4 relékanaler med høy effekt |
| `HDL-MR0416C.431` | 4 relékanaler med høy effekt |
| `HDL-MR0416D.431` | 4 relékanaler med høy effekt |
| `HDL-MR0816.432` | 8 relékanaler med høy effekt |
| `HDL-MR0816C.232` | 8 relékanaler med høy effekt |
| `HDL-MR0816D.432` | 8 relékanaler med høy effekt |
| `HDL-MR1216.433` | 12 relékanaler med høy effekt |
| `HDL-MR1616.434` | 16 relékanaler med høy effekt |
| `HDL-MR1216D.433` | 12 relékanaler med høy effekt |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 relékanaler for høy strøm |
| `HDL-MD0206.432` | 2 dimmerkanaler |
| `HDL-MD0403.432` | 4 dimmerkanaler |
| `HDL-MD0602.432` | 6 dimmerkanaler |
| `HDL-MDT0203.433` | 2 dimmerkanaler med bakkantstyring |
| `HDL-MDT0203.532` | 2 dimmerkanaler med bakkantstyring |
| `HDL-MDT04015.433` | 4 dimmerkanaler med bakkantstyring |
| `HDL-MDT04015.532` | 4 dimmerkanaler med bakkantstyring |
| `HDL-MDT06015.433` | 6 dimmerkanaler med bakkantstyring |
| `HDL-MDT06015.533` | 6 dimmerkanaler med bakkantstyring |
| `HDL-MDLED0605.432` | 6 dimmerkanaler og diagnostikk; innstillinger per kanal: nedre grense, øvre grense, maks dimming, dimmekurve |
| `HDL-MRDA0610.432` | 6 dimmerkanaler for ballaststyring |
| `HDL-MRDA0610.433` | 6 dimmerkanaler for ballaststyring |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 dimmerkanaler (1-2) og 10 relékanaler (3-12) |
| `SB-DN-DALI64` | Opptil 64 DALI-kanaler; innstillinger per kanal (deaktivert som standard, aktiver de du bruker): nedre grense, øvre grense, feilnivå, nivå ved oppstart |
| `HDL-MS04.432` | 4 tørrkontaktkanaler |
| `HDL-MS24.232` | 24 tørrkontaktkanaler |
| `HDL-MSP02.4C` | Temperatur, belysningsstyrke, bevegelse; innstillinger: PIR-følsomhet, kompensasjon for temperatur og belysningsstyrke, aktivering av sensorer, PIR-LED, konstantlys |
| `HDL-MSP07M.4C` | Temperatur, belysningsstyrke, luftfuktighet, bevegelse, to kontakter; innstillinger: PIR-følsomhet, temperaturkompensasjon, aktivering av sensorer og tørrkontakter, LED-er, konstantlys |
| `HDL-MS08M.4C` | Temperatur, belysningsstyrke, bevegelse |
| `HDL-MS12M.4C` | Temperatur, belysningsstyrke, luftfuktighet, bevegelse, to kontakter |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Temperatur og panelhandlinger |
| `HDL-MPTL4.460` | Temperatur og panelhandlinger |
| `HDL-MP4S/TILE.48` | Temperatur, fire knapphendelser, panelhandlinger; innstillinger: samme som `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperatur, to knapphendelser, panelhandlinger; innstillinger: indikatorlysstyrke / farger / RGB-modus, bakgrunnsbelysning, øko-modus, trykktider, minste dimming, lås, oppvåkning, nærhet, temperaturkringkasting / -kompensasjon |
| `HDL-MP4B-A/TILE.48` | Temperatur, fire knapphendelser, panelhandlinger; innstillinger: samme som `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperatur, fire knapphendelser, panelhandlinger; innstillinger: samme som `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperatur, to knapphendelser, panelhandlinger |
| `HDL-MP4B.480` | Temperatur, fire knapphendelser, panelhandlinger |
| `HDL-MPL8.431` | Temperatur, åtte knapphendelser, panelhandlinger |
| `HDL-M/PT4.1` | Temperatur, fire knapphendelser, panelhandlinger |
| `HDL-MFH04.432` | 4 gulvvarmekanaler |
| `HDL-MFH06.432` | 6 gulvvarmekanaler |
| `HDL-M/HVAC8.1` | Klimaentiteter for AC |
| `HDL-MPED4.431` | Klimaentiteter for AC |
| `HDL-MW02.431` | 2 gardinkanaler |
| `HDL-MWM45.431` | Gardinentiteter (konfigurerbare kanaler) |

Generiske profiler for AC, gardin, vifte med variabel hastighet, av/på-vifte,
universalbryter og panel er også tilgjengelige. Den fysiske adressen og et
eventuelt konfigurerbart antall utganger angis av brukeren; de er ikke en del
av en innebygd installasjonsoversikt.

Noen modeller er lagt til via familietilordning eller generisk
protokollkompatibilitet. Når integrasjonen starter, logger Buspro tydelige
merknader om modellstøtte for disse modellene (for eksempel modellvalidert
eller familietilordnet oppførsel) sammen med oppdagede fysiske adresser.

For eldre YAML-enheter normaliserer integrasjonen nå manglende profiler ved
hjelp av modellmetadata fra katalogen. Ukjente modeller og profilstrenger som
ikke støttes, rapporteres som advarsler ved oppstart og faller deretter tilbake
til generisk `sensor_status`-oppførsel slik at oppsettet fortsatt fungerer.

## Hjelpeverktøy for katalogvedlikehold

For å sammenligne integrasjonens katalog med den vedlikeholdte offisielle
listen over HDL-modeller, kjør:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

Verktøyet leser `custom_components/buspro/catalog/official_models.json` og
skriver ut:

- offisielle modeller som mangler i `DEVICE_CATALOG`
- katalogmodeller som ikke finnes i den offisielle listen
- virtuelle generiske modeller som bare finnes i integrasjonen

Bruk streng modus for kontroller i CI-stil (avslutningskode ulik null når
offisielle modeller mangler i katalogen):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Oppførsel for entiteter

### Releer

Én felles koordinator spør etter relestatus én gang per fysisk modul og
fordeler svaret til alle aktiverte kanalentiteter. Deaktiverte kanaler
abonnerer ikke på bussen og sender ikke forespørsler på den.

### Paneler

Kjente knappepaneler oppretter én `event`-entitet per fysisk knapp, en
`Action`-hendelse og en `Last action`-sensor. Knapphendelsesentiteter i
grensesnittet representerer mottatte fysiske Buspro-knappetelegrammer; de
simulerer ikke et trykk på maskinvaren.

Paneler med innstillinger i modelltabellen får også konfigurasjonsentiteter
(tall, brytere og valg for lysstyrke, farger, øko-modus, trykktider og så
videre), én diagnostikksensor per knapp med navn og mål, og én tekstentitet
per knapphandling som inneholder mållisten, for eksempel
`2.5:4, 2.5:5=50` (`subnet.device:channel`, valgfritt `=level`). Når du
redigerer teksten, skrives panelets mål på nytt, slik som fanen Button setting
i HDL Buspro Setup Tool. Handlingene `buspro.set_panel_button_target` og
`buspro.clear_panel_button_target` endrer enkeltmål.

### Dimmere

Støttede dimmere kan vise tilkobling, maksimal lysstyrke per kanal, lasttype
og minste lysstyrke rapportert av protokollen. `Not reported` betyr at enheten
returnerte protokollens markørverdi i stedet for en brukbar verdi. Dimmere med
innstillinger i modelltabellen viser dem som tall- og valgentiteter, som leses
ved oppstart og leses på nytt etter hver bekreftet skriving.

### Fargelys (RGB / RGBW)

Tre eller fire kanaler på en dimmer som styrer en farget LED-stripe, kan
grupperes til ett enkelt `light` med RGB- eller RGBW-fargevelger. Skriv inn
kanalene i **Fargegrupper (RGB / RGBW)** i kanaltrinnet for dimmeren, i
rekkefølgen rød, grønn, blå (og hvit), og skill grupper med `;`, for eksempel
`1, 2, 3; 4, 5, 6`. Grupperte kanaler har ikke lenger sitt eget lys. Hver farge
sendes som et vanlig kanalnivå, så alle dimmere fungerer. Se
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI:** på en `SB-DN-DALI64` grupperes en armatur som bruker én DALI-adresse
per farge (flerkanals DT6-drivere) på samme måte, med sine DALI-kanaler.
Armaturer som får farge eller fargetemperatur på én enkelt adresse (DALI-2 DT8,
f.eks. bak en HDL-MDL64-BP.53) støttes ikke: Buspro-fargekommandoen er ikke
offentlig dokumentert. Har du en slik kontroller, åpne en sak
**Unsupported device** med en `buspro.telegram`-feilsøkingslogg mens du stiller
inn noen farger og fargetemperaturer fra HDL-programvaren.

### Multisensorer

Multisensorer med innstillinger i modelltabellen viser dem som tall- og
bryterentiteter (PIR-følsomhet, kompensasjon, aktivering av sensorer, LED-er,
konstantlys).

### Logikkontroller

`HDL-MCLog.431` viser skrivebeskyttede entiteter for tilkobling,
fastvareversjon, sist sett og logikkhendelser. Noe fastvare svarer ikke på den
vanlige fastvareforespørselen; da forblir fastvareentiteten utilgjengelig.
Logikkblokker kan ikke skrives, fordi endringer i dem kan overskrive
programmeringen av kontrolleren.

## Tjenester

Med mer enn én Buspro-gateway legger du til `gateway` i tjenestekallet: ID-en
til konfigurasjonsoppføringen, tittelen, gatewayens vert eller `yaml`. Et kall
som kan gå til flere gatewayer, avvises og sender ingenting. Paneltjenester
finner selv gatewayen til panelet når bare én har det.

- `buspro.activate_scene` — kjør en scene: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — sett en universalbryter: `address`,
  `switch_number`, `status` (`1` på, `0` av).
- `buspro.send_message` — send et rått telegram: `address`, `operate_code`
  (to byte), `payload` (liste med byte).
- `buspro.set_panel_button_target` — sett ett mål for en panelknapp:
  `address`, `button`, `action` (`first`/`second`), `position` (starter på 1;
  uten den legges målet til på slutten), `target_address`, `channel`,
  `level` (standard 100).
- `buspro.clear_panel_button_target` — fjern målet på `position` (senere mål
  flyttes opp), eller uten `position` alle mål for den handlingen.

`buspro.send_message` sender en rå protokollkommando og bør bare brukes med
en verifisert HDL-operasjonskode og nyttelast.

<a id="platform-yaml-configuration-legacy"></a>

## Plattform-YAML-konfigurasjon (eldre)

Plattformoppføringer definerer enkeltentiteter under Home Assistant-domenene
(`light`, `switch`, `cover`, `fan`, `climate`, `sensor`, `binary_sensor`) mens
gatewayen administreres i grensesnittet.

**Merk**: Nye enheter bør legges til med **Konfigurer > Legg til enhet** eller
[enhetssentrert YAML](DUAL_MODE_YAML.md), som grupperer entitetene under
enheten sin og bruker modellens funksjoner. Plattformoppføringer er nyttige
for:
- Enheter med ikke-standard eller eldre profiler
- Migrering fra eldre Buspro-integrasjoner
- Alternativene for [kommandobekreftelse](#command-confirmation), som bare
  plattformoppføringer har

### YAML-syntakseksempel

Legg til i `configuration.yaml`:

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

### Plattformkonfigurasjon

`light`, `switch`, `cover` og `fan` tar en `devices`-tilordning med
`subnet.device.channel` som nøkkel (for eksempel `"1.5.2"`). `climate`, `sensor`
og `binary_sensor` tar en `devices`-liste der hvert element har en `address`.

| Plattform | Alternativer |
| --- | --- |
| `light`, `fan` | Plattform: `running_time` (standard overgang, sekunder), `ack_retry_enabled` (standard `true`). Enhet: `name`, `running_time`, `dimmable` (standard `true`), `ack_retry_enabled`. |
| `switch` | Enhet: `name`. |
| `cover` | Enhet: `name`, `invert` (bytter om åpne og lukke). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` som standard, eller `ac`), `floor_heating_device_type` (`dlp` eller `module`), `channel` (1-6, modulkanal), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` for varmereleet, for tilstanden oppvarming/inaktiv), `min_temp`, `max_temp`, `precision` (`1`, `0.5` eller `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (sensorprofil, f.eks. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (sekunder, `0` = ingen avspørring). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, eller `universal_switch`, `single_channel`, `dry_contact` med `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Alle enheter godtar også `object_id` (slug for entitets-ID) og `unique_id`;
`light`, `switch`, `cover`, `fan` og `climate` godtar alternativene for
[kommandobekreftelse](#command-confirmation).

## Utvikling

### Kjøre testpakkene

Testene kjører uten at Home Assistant er installert (de bruker enkle stubber).
Hver fil kjøres som sitt eget skript, slik CI gjør; fra roten av repositoryet:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` dekker `pybuspro`-biblioteket: tolking av telegrammer,
innstillingsprotokoller, kommandobekreftelse og transport. `tests/buspro_integration/`
dekker Home Assistant-siden: konfigurasjonsflyt, oppsett, plattformer, tjenester,
enhetskatalogen og YAML-normalisering.
