# HDL Buspro per Home Assistant

[🇧🇾 Беларуская](../be/README.md) | [🇩🇪 Deutsch](../de/README.md) | [🇬🇧 English](../../README.md) | [🇪🇸 Español](../es/README.md) | [🇫🇷 Français](../fr/README.md) | 🇮🇹 Italiano | [🇳🇱 Nederlands](../nl/README.md) | [🇳🇴 Norsk](../no/README.md) | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# L'integrazione HDL Buspro consente di controllare il sistema HDL Buspro da Home Assistant.

## Installazione

### HACS (consigliato)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Aprire **HACS > Integrazioni**.
2. Aprire il menu con i tre punti e selezionare **Repository personalizzati**.
3. Aggiungere `https://github.com/Frequencies/home_assistant_buspro` con la
   categoria **Integrazione**.
4. Cercare **HDL Buspro**, aprirlo e selezionare **Scarica**.
5. Riavviare Home Assistant quando richiesto da HACS.

Le versioni future potranno essere installate da **HACS > Integrazioni**.
Riavviare Home Assistant dopo ogni aggiornamento dell'integrazione.

### Installazione manuale

1. Scaricare il repository dell'integrazione.
2. Copiare la directory `custom_components/buspro` in
   `/config/custom_components/buspro` di Home Assistant.
3. Riavviare Home Assistant.

## Prima configurazione

### Configurazione del gateway
1. Aprire **Impostazioni > Dispositivi e servizi > Aggiungi integrazione** e
   selezionare **HDL Buspro**.
2. Inserire l'host del gateway e le porte UDP. La porta predefinita normale è `6000`.
3. Inserire un indirizzo Buspro libero per Home Assistant nel formato
   `subnet.device`. L'impostazione predefinita è `200.200`; non deve
   appartenere a nessun altro dispositivo Buspro.

### Aggiungere dispositivi
Dopo aver completato la configurazione del gateway:

1. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**.
2. Scegliere **Aggiungi dispositivo** per aggiungere un modulo fisico Buspro.
3. **Selezionare il tipo di dispositivo** (Relè, Dimmer, Controllore tende / copertura,
   Modulo riscaldamento a pavimento, Multisensore / sensore di pannello, ecc.).
4. **Inserire il nome del dispositivo** (ad es. "Luci del soggiorno"), l'**indirizzo
   Buspro** nel formato `subnet.device` (ad es. `1.5`) e il **modello esatto**
   corrispondente al proprio hardware.
5. **Assegnare un nome a ogni canale**: lasciare vuoto per disabilitare un canale.
6. Selezionare **Invia**.

Home Assistant raggruppa automaticamente le entità per modulo fisico nel Registro dispositivi.

**Per esempi di configurazione UI e YAML di tutti i tipi di dispositivi, consultare [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Modificare dispositivi

Per modificare un dispositivo esistente, aprire **Configura > Modifica dispositivo**. È possibile:
- Rinominare il dispositivo
- Rinominare, abilitare o disabilitare i singoli canali
- Cambiare il modello (questo può cambiare il numero di canali)
- Rimuovere completamente il dispositivo

I dispositivi gestiti dall'interfaccia supportano la modifica completa. I dispositivi YAML legacy possono esporre i controlli di denominazione del registro, ma la loro configurazione del protocollo deve comunque essere modificata in YAML. Riavviare Home Assistant dopo aver modificato il file YAML.

### Esempio rapido: aggiungere un modulo relè a 4 canali

1. Modello: `HDL-MR0410.431` (4 canali relè)
2. Indirizzo Buspro: `1.10`
3. Nome del dispositivo: "Relè della stanza"
4. Nomi dei canali: "Luce del soffitto", "Lampada da parete", "", "Ventilatore"
5. Selezionare **Invia**

Home Assistant crea un interruttore per ogni canale con nome: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` e `switch.hdl_buspro_relay_1_10_4`, con i nomi
"Luce del soffitto", "Lampada da parete" e "Ventilatore". Il canale 3 non ha nome,
quindi resta disabilitato. Gli ID entità possono essere rinominati in Home Assistant.

Per esempi completi di UI e YAML per tutti i tipi di dispositivi, consultare **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Opzioni di configurazione

L'integrazione buspro supporta sia la **configurazione tramite interfaccia** sia la **configurazione YAML**:

### Configurazione tramite interfaccia
Il modo più semplice per aggiungere dispositivi: consultare **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** per esempi passo passo di tutti i tipi di dispositivi.

### Configurazione YAML
I dispositivi possono essere elencati anche sotto `buspro: devices:` in `configuration.yaml`,
in due formati che si possono combinare:
- **Basato sui dispositivi**: un dispositivo con il suo `device_type` e i suoi `channels`;
  viene configurato esattamente come un dispositivo aggiunto tramite interfaccia, con gli
  stessi ID entità
- **Basato sulle entità**: un dispositivo sensore con un elenco di `entities`
  (temperatura, illuminamento, umidità, movimento, contatti puliti)

Le voci di piattaforma più vecchie (`light:` con `platform: buspro` …) sono descritte
in [Configurazione YAML di piattaforma](#platform-yaml-configuration-legacy).

**Per la documentazione YAML completa, esempi e buone pratiche, consultare [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (disponibile anche in [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](../de/DUAL_MODE_YAML.md) | [Español](../es/DUAL_MODE_YAML.md) | [Français](../fr/DUAL_MODE_YAML.md) | [Italiano](DUAL_MODE_YAML.md) | [Nederlands](../nl/DUAL_MODE_YAML.md) | [Norsk](../no/DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Conferma dei comandi

I dispositivi definiti come voci YAML di piattaforma possono attendere che il
dispositivo confermi ogni comando.

- **Senza conferma** (predefinito): un comando viene inviato una volta e Home
  Assistant mostra subito il nuovo stato. Luci e ventilatori inviano di nuovo
  un comando una volta se il dispositivo non ha risposto entro 0,8 s
  (`ack_retry_enabled`).
- **Con conferma:** l'azione attende la risposta del dispositivo. Un comando
  è considerato confermato quando il dispositivo invia la relativa risposta:
  la risposta del canale con esito positivo per luci, interruttori e
  ventilatori, la risposta della tenda per il canale comandato per le
  coperture, e la risposta di controllo per i pannelli AC e il riscaldamento
  a pavimento. Se non arriva una risposta entro `confirmation_timeout`, il
  comando viene inviato di nuovo, fino a `confirmation_retries` volte in più.
  Se non è ancora confermato, l'azione fallisce con un errore in Home
  Assistant e l'entità torna all'ultimo stato segnalato dal dispositivo.

Usarla dove la perdita di un comando è importante: carichi importanti,
riscaldamento o un bus con interferenze.

### Configurazione

Disponibile per le voci YAML di piattaforma `light`, `switch`, `cover`, `fan` e
`climate` (i dispositivi aggiunti tramite interfaccia o come YAML basato sui
dispositivi non hanno queste opzioni):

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

**Parametri:**
- `enable_confirmation` (boolean, predefinito: `false`) — Abilita/disabilita la conferma
- `confirmation_timeout` (float, predefinito: `5.0`) — Secondi di attesa per ogni risposta (0.1-60)
- `confirmation_retries` (integer, predefinito: `3`) — Tentativi aggiuntivi dopo il primo (0-10)

**Impostazioni consigliate:**
- Relè/Interruttore/Luce/Ventilatore: `timeout: 5.0`, `retries: 3`
- Copertura/Tenda: `timeout: 10.0`, `retries: 2` (meccanica, più lenta)
- Clima: `timeout: 5.0`, `retries: 3`

Per esempi completi, consultare **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Modifiche incompatibili nella versione 2.2.0

Leggere questa sezione prima di aggiornare dalla versione 2.1.x.

> [!WARNING]
> Questa versione cambia la gestione dei dispositivi, la creazione dei canali,
> la semantica degli eventi dei pannelli e il costruttore Python incorporato.
> Completare la checklist di aggiornamento prima di rimuovere lo YAML legacy.

1. **I dispositivi specifici dell'installazione non sono più incorporati nell'integrazione.**
   Indirizzi, nomi, assegnazioni dei canali e numero dei dispositivi ora
   appartengono alle opzioni della voce di configurazione o al Registro
   dispositivi di Home Assistant. Il catalogo dei dispositivi contiene solo le
   capacità hardware.

2. **I moduli relè gestiti dall'interfaccia usano il loro numero fisico di canali.**
   `HDL-MR1210.433` espone sempre 12 posizioni di canale e
   `HDL-MR1610.433` ne espone sempre 16. Un dispositivo esistente non può
   essere ridotto al di sotto del numero fisico di canali del suo modello.

3. **Un nome di canale vuoto disabilita il canale.**
   I canali disabilitati non vengono istanziati, non creano oggetti di
   protocollo e vengono contrassegnati come disabilitati dall'integrazione nel
   Registro entità. Inserendo un nome il canale viene di nuovo abilitato.

4. **Il modello esatto determina le entità generate.**
   Un `HDL panel` generico non ha un numero di pulsanti noto. Selezionare il
   modello fisico per creare gli eventi dei pulsanti. Cambiare il modello
   ricarica la voce di configurazione.

5. **Home Assistant ha un proprio indirizzo Buspro.**
   Le voci di configurazione esistenti vengono migrate a `200.200`. Questo
   indirizzo deve essere libero nella rete Buspro e può essere cambiato in
   **Configura > Impostazioni gateway**.

6. **L'IP di origine dei pacchetti non è più fisso nel codice.**
   L'integrazione lo ricava dal percorso verso il gateway configurato. Un host
   Home Assistant con più interfacce deve instradare il gateway attraverso
   l'interfaccia LAN prevista.

7. **Le azioni dei pannelli ora vengono decodificate.**
   Controllare le automazioni che usano i vecchi valori grezzi delle azioni.
   Gli eventi usano `channel_on`, `channel_off`, `channel_level`, `scene`,
   `universal_switch_on` o `universal_switch_off`, con attributi di
   destinazione e di riepilogo quando possono essere risolti.

8. **L'API Python incorporata è cambiata.**
   Chi usa direttamente `pybuspro.Buspro` deve fornire `client_address`; vedere
   [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

L'integrazione legge ancora le entità YAML legacy durante la migrazione. Non
mantenere lo stesso canale fisico sia in YAML sia nella configurazione gestita
dall'interfaccia, perché si possono creare entità duplicate e sottoscrizioni al
protocollo duplicate.

## Checklist di aggiornamento

1. Riavviare Home Assistant dopo aver sostituito il componente personalizzato.
2. Aprire **Impostazioni > Dispositivi e servizi > HDL Buspro > Configura**.
3. Controllare l'host del gateway, le porte e l'indirizzo Buspro libero di Home Assistant.
4. Aprire ogni dispositivo fisico e selezionare il suo modello esatto.
5. Controllare il nome di ogni canale relè. I canali vuoti restano disabilitati di proposito.
6. Verificare le automazioni che usano gli eventi delle azioni dei pannelli.
7. Rimuovere o commentare le entità YAML migrate solo dopo che le sostituzioni
   gestite dall'interfaccia hanno mantenuto gli ID entità previsti.

## Configurazione del gateway

Aggiungere **HDL Buspro** da **Impostazioni > Dispositivi e servizi** e configurare:

- **Indirizzo IP host**: nome host o indirizzo IPv4 del gateway IP HDL.
- **Numero di porta**: porta UDP principale, normalmente `6000`.
- **Porta UDP di invio/ricezione**: modificarle solo per un gateway non standard.
- **Indirizzo Buspro di Home Assistant**: un'identità `subnet.device` libera,
  come il valore predefinito di migrazione `200.200`.

UDP non prevede un handshake di connessione. La configurazione verifica la
risoluzione dell'indirizzo, l'instradamento e la creazione del socket di
ricezione locale, senza presumere che esista un dispositivo a un indirizzo
Buspro fisso nel codice.

## Gestione dei dispositivi

Aprire **Configura** sull'integrazione e scegliere:

- **Impostazioni gateway** per aggiornare le impostazioni di rete e l'identità del client.
- **Aggiungi dispositivo** per selezionare tipo di dispositivo, modello, indirizzo Buspro e
  nomi dei canali o delle capacità.
- **Modifica dispositivo** per rinominare i canali, abilitare o disabilitare i canali, rimuovere un
  dispositivo gestito dall'interfaccia o correggere il modello di un dispositivo esistente nel registro.

Gli indirizzi fisici vengono mostrati in Home Assistant come numero di serie del
dispositivo. Le entità che appartengono a un modulo fisico sono collegate alla
stessa voce del Registro dispositivi.

## Modelli supportati

| Modello | Supporto in Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Metadati del dispositivo gateway |
| `HDL-MCLog.431` | Connettività, interrogazione firmware, ultimo contatto, eventi logici |
| `HDL-MR0410.431` | 4 canali relè |
| `HDL-MR0810.432` | 8 canali relè |
| `HDL-MR1210.433` | 12 canali relè |
| `HDL-MR1610.433` | 16 canali relè |
| `HDL-MR0416.431` | 4 canali relè ad alta potenza |
| `HDL-MR0416C.431` | 4 canali relè ad alta potenza |
| `HDL-MR0416D.431` | 4 canali relè ad alta potenza |
| `HDL-MR0816.432` | 8 canali relè ad alta potenza |
| `HDL-MR0816C.232` | 8 canali relè ad alta potenza |
| `HDL-MR0816D.432` | 8 canali relè ad alta potenza |
| `HDL-MR1216.433` | 12 canali relè ad alta potenza |
| `HDL-MR1616.434` | 16 canali relè ad alta potenza |
| `HDL-MR1216D.433` | 12 canali relè ad alta potenza |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 canali relè ad alta corrente |
| `HDL-MD0206.432` | 2 canali dimmer |
| `HDL-MD0403.432` | 4 canali dimmer |
| `HDL-MD0602.432` | 6 canali dimmer |
| `HDL-MDT0203.433` | 2 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDT0203.532` | 2 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDT04015.433` | 4 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDT04015.532` | 4 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDT06015.433` | 6 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDT06015.533` | 6 canali dimmer a taglio di fase discendente (trailing edge) |
| `HDL-MDLED0605.432` | 6 canali dimmer e diagnostica; impostazioni per canale: limite inferiore, limite superiore, regolazione massima, curva di regolazione |
| `HDL-MRDA0610.432` | 6 canali dimmer con controllo dei reattori (ballast) |
| `HDL-MRDA0610.433` | 6 canali dimmer con controllo dei reattori (ballast) |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 canali dimmer (1-2) e 10 canali relè (3-12) |
| `SB-DN-DALI64` | Fino a 64 canali DALI; impostazioni per canale (disabilitate per impostazione predefinita, abilitare quelle in uso): limite inferiore, limite superiore, livello in caso di guasto, livello all'accensione |
| `HDL-MS04.432` | 4 canali contatto pulito |
| `HDL-MS24.232` | 24 canali contatto pulito |
| `HDL-MSP02.4C` | Temperatura, illuminamento, movimento; impostazioni: sensibilità PIR, compensazione di temperatura e illuminamento, abilitazione sensori, LED PIR, illuminazione costante |
| `HDL-MSP07M.4C` | Temperatura, illuminamento, umidità, movimento, due contatti; impostazioni: sensibilità PIR, compensazione della temperatura, abilitazione sensori e contatti puliti, LED, illuminazione costante |
| `HDL-MS08M.4C` | Temperatura, illuminamento, movimento |
| `HDL-MS12M.4C` | Temperatura, illuminamento, umidità, movimento, due contatti |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Temperatura e azioni del pannello |
| `HDL-MPTL4.460` | Temperatura e azioni del pannello |
| `HDL-MP4S/TILE.48` | Temperatura, eventi di quattro pulsanti, azioni del pannello; impostazioni: come `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperatura, eventi di due pulsanti, azioni del pannello; impostazioni: luminosità / colori / modalità RGB degli indicatori, retroilluminazione, modalità eco, tempi di pressione, regolazione minima, blocco, risveglio, prossimità, invio / compensazione della temperatura |
| `HDL-MP4B-A/TILE.48` | Temperatura, eventi di quattro pulsanti, azioni del pannello; impostazioni: come `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperatura, eventi di quattro pulsanti, azioni del pannello; impostazioni: come `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperatura, eventi di due pulsanti, azioni del pannello |
| `HDL-MP4B.480` | Temperatura, eventi di quattro pulsanti, azioni del pannello |
| `HDL-MPL8.431` | Temperatura, eventi di otto pulsanti, azioni del pannello |
| `HDL-M/PT4.1` | Temperatura, eventi di quattro pulsanti, azioni del pannello |
| `HDL-MFH04.432` | 4 canali di riscaldamento a pavimento |
| `HDL-MFH06.432` | 6 canali di riscaldamento a pavimento |
| `HDL-M/HVAC8.1` | Entità clima per condizionatori (AC) |
| `HDL-MPED4.431` | Entità clima per condizionatori (AC) |
| `HDL-MW02.431` | 2 canali tenda / copertura |
| `HDL-MWM45.431` | Entità tenda / copertura (canali configurabili) |

Sono disponibili anche profili generici per AC, tende, ventilatori a velocità
variabile, ventilatori on/off, interruttori universali e pannelli. Il loro
indirizzo fisico e l'eventuale numero di uscite configurabile sono forniti
dall'utente; non fanno parte dell'inventario dell'installazione.

Alcuni modelli vengono aggiunti tramite mappatura di famiglia o compatibilità
generica del protocollo. All'avvio dell'integrazione, Buspro registra nel log
note esplicite sul supporto di questi modelli (ad esempio, comportamento
validato per il modello oppure mappato per famiglia) insieme agli indirizzi
fisici rilevati.

Per i dispositivi YAML legacy, l'integrazione ora completa i profili mancanti
usando i metadati dei modelli del catalogo. I modelli sconosciuti e le stringhe
di profilo non supportate vengono segnalati come avvisi all'avvio; si passa
poi al comportamento generico `sensor_status`, così la configurazione resta
funzionante.

## Strumento di manutenzione del catalogo

Per confrontare il catalogo dell'integrazione con l'elenco ufficiale aggiornato
dei modelli HDL, eseguire:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

Lo strumento legge `custom_components/buspro/catalog/official_models.json` e
stampa:

- i modelli ufficiali mancanti in `DEVICE_CATALOG`
- i modelli del catalogo non presenti nell'elenco ufficiale
- i modelli generici virtuali, presenti solo nell'integrazione

Usare la modalità rigorosa per controlli in stile CI (codice di uscita diverso
da zero quando nel catalogo mancano modelli ufficiali):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Comportamento delle entità

### Relè

Un unico coordinatore condiviso interroga lo stato dei relè una volta per
modulo fisico e distribuisce la risposta a tutte le entità dei canali
abilitati. I canali disabilitati non si iscrivono al bus e non lo interrogano.

### Pannelli

I pannelli a pulsanti noti creano un'entità `event` per ogni pulsante fisico,
un evento `Action` e un sensore `Last action`. Le entità evento dei pulsanti
nell'interfaccia rappresentano i telegrammi Buspro ricevuti dai pulsanti
fisici; non simulano una pressione hardware.

I pannelli con impostazioni nella tabella dei modelli ricevono anche entità di
configurazione (numeri, interruttori e selettori per luminosità, colori,
modalità eco, tempi di pressione e così via), un sensore diagnostico per
pulsante con il suo nome e le sue destinazioni, e un'entità di testo per ogni
azione del pulsante con l'elenco delle sue destinazioni, ad esempio
`2.5:4, 2.5:5=50` (`subnet.device:channel`, `=level` facoltativo). Modificando
il testo si riscrivono le destinazioni del pannello, come nella scheda delle
impostazioni dei pulsanti (Button setting) di HDL Buspro Setup Tool. Le azioni
`buspro.set_panel_button_target` e `buspro.clear_panel_button_target`
modificano singole destinazioni.

### Dimmer

I dimmer supportati possono esporre connettività, luminosità massima per
canale, tipo di carico e luminosità minima segnalata dal protocollo.
`Not reported` significa che il dispositivo ha restituito il valore sentinella
del protocollo invece di un valore utilizzabile. I dimmer con impostazioni
nella tabella dei modelli le espongono come entità numero e selettore, lette
all'avvio e rilette dopo ogni scrittura confermata.

### Luci a colori (RGB / RGBW)

Tre o quattro canali di un dimmer che pilotano una striscia LED a colori possono
essere raggruppati in un'unica entità `light` con selettore di colore RGB o
RGBW. Inserisci i canali in **Gruppi colore (RGB / RGBW)** nel passaggio dei
canali del dimmer, nell'ordine rosso, verde, blu (e bianco), separando i gruppi
con `;`, ad esempio `1, 2, 3; 4, 5, 6`. I canali raggruppati non hanno più una
luce propria. Ogni colore viene inviato come un normale livello di canale,
quindi funziona con qualsiasi dimmer. Vedi
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI:** su un `SB-DN-DALI64`, un apparecchio che usa un indirizzo DALI per
colore (driver DT6 multicanale) si raggruppa allo stesso modo, con i suoi canali
DALI. Gli apparecchi che ricevono il colore o la temperatura di colore su un
unico indirizzo (DALI-2 DT8, ad es. dietro un HDL-MDL64-BP.53) non sono
supportati: il comando colore Buspro non è documentato pubblicamente. Se hai un
controller di questo tipo, apri una issue **Unsupported device** con un log di
debug `buspro.telegram` mentre imposti alcuni colori e temperature di colore dal
software HDL.

### Multisensori

I multisensori con impostazioni nella tabella dei modelli le espongono come
entità numero e interruttore (sensibilità PIR, compensazione, abilitazione
sensori, LED, illuminazione costante).

### Controller logico

`HDL-MCLog.431` espone in sola lettura le entità di connettività, versione del
firmware, ultimo contatto ed eventi logici. Alcuni firmware non rispondono
all'interrogazione standard del firmware; in questo caso l'entità del firmware
resta non disponibile. I blocchi logici non sono scrivibili, perché modificarli
può sovrascrivere la programmazione del controller.

## Servizi

Con più di un gateway Buspro, aggiungi `gateway` alla chiamata del servizio:
l'ID della voce di configurazione, il suo titolo, l'host del gateway o `yaml`.
Una chiamata che potrebbe andare a più gateway viene rifiutata e non invia
nulla. I servizi dei pannelli trovano da soli il gateway del pannello quando
solo uno lo ha.

- `buspro.activate_scene` — esegue uno scenario: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch` — imposta un interruttore universale: `address`,
  `switch_number`, `status` (`1` acceso, `0` spento).
- `buspro.send_message` — invia un telegramma grezzo: `address`, `operate_code`
  (due byte), `payload` (elenco di byte).
- `buspro.set_panel_button_target` — imposta una destinazione di un pulsante del pannello:
  `address`, `button`, `action` (`first`/`second`), `position` (a partire da 1;
  se omesso, la destinazione viene aggiunta in fondo), `target_address`, `channel`,
  `level` (predefinito 100).
- `buspro.clear_panel_button_target` — rimuove la destinazione in `position` (le
  destinazioni successive salgono di una posizione) oppure, senza `position`,
  tutte le destinazioni di quell'azione.

`buspro.send_message` invia un comando di protocollo grezzo e deve essere usato
solo con un codice operativo HDL e un payload verificati.

<a id="platform-yaml-configuration-legacy"></a>

## Configurazione YAML di piattaforma (legacy)

Le voci di piattaforma definiscono singole entità sotto i domini di Home Assistant
(`light`, `switch`, `cover`, `fan`, `climate`, `sensor`, `binary_sensor`), mentre
il gateway è gestito nell'interfaccia.

**Nota**: per i nuovi dispositivi usare **Configura > Aggiungi dispositivo** o lo
[YAML basato sui dispositivi](DUAL_MODE_YAML.md), che raggruppano le entità
sotto il loro dispositivo e usano le capacità del modello. Le voci di piattaforma
sono utili per:
- Dispositivi con profili non standard o legacy
- Migrazione da integrazioni Buspro precedenti
- Le opzioni di [conferma dei comandi](#command-confirmation), disponibili solo
  per le voci di piattaforma

### Esempio di sintassi YAML

Aggiungere al proprio `configuration.yaml`:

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

### Configurazione della piattaforma

`light`, `switch`, `cover` e `fan` accettano una mappatura `devices` con chiavi
nel formato `subnet.device.channel` (ad esempio `"1.5.2"`). `climate`, `sensor` e
`binary_sensor` accettano un elenco `devices` i cui elementi hanno un `address`.

| Piattaforma | Opzioni |
| --- | --- |
| `light`, `fan` | Piattaforma: `running_time` (transizione predefinita, secondi), `ack_retry_enabled` (predefinito `true`). Dispositivo: `name`, `running_time`, `dimmable` (predefinito `true`), `ack_retry_enabled`. |
| `switch` | Dispositivo: `name`. |
| `cover` | Dispositivo: `name`, `invert` (scambia apertura e chiusura). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` predefinito, oppure `ac`), `floor_heating_device_type` (`dlp` o `module`), `channel` (1-6, canale del modulo), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` del relè di riscaldamento, per lo stato riscaldamento/inattivo), `min_temp`, `max_temp`, `precision` (`1`, `0.5` o `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (profilo del sensore, ad es. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (secondi, `0` = nessuna interrogazione periodica). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, oppure `universal_switch`, `single_channel`, `dry_contact` con `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Tutti i dispositivi accettano anche `object_id` (slug dell'ID entità) e `unique_id`;
`light`, `switch`, `cover`, `fan` e `climate` accettano le opzioni di
[conferma dei comandi](#command-confirmation).

## Sviluppo

### Eseguire le suite di test

I test vengono eseguiti senza Home Assistant installato (usano stub leggeri).
Ogni file viene eseguito come script a sé, come avviene nella CI; dalla
directory principale del repository:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` copre la libreria `pybuspro`: analisi dei telegrammi,
protocolli delle impostazioni, conferma dei comandi e trasporto. `tests/buspro_integration/`
copre la parte Home Assistant: flusso di configurazione, setup, piattaforme,
servizi, catalogo dei dispositivi e normalizzazione YAML.
