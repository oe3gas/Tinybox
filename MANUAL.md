# TinyBox – Handbuch

Betrieb von TinyBox, TBClient, kisshub, brocastd und den Hilfsprogrammen: welche Teile es gibt,
wie sie zusammenhängen, wie man sie konfiguriert, bedient und wie man die Funkstrecke misst.

Weitere Unterlagen: `README.md` (Überblick, Schnellstart), `INSTALL.md` (Windows-Release,
Konfigurationsdialog, Steuerkonsole), `brocast/README.md` (brocastd im Detail: Frames, Listener,
Bilder, Wetter, Dictionary), `logging_manual.md` (Log-Dateien lesen), `tbclient/FEATURES.txt`
(was der TBClient kann), `feederpi/README.md` (Feeder-Pi), `PRODUCTION.md` (Linux mit systemd),
`docs/kiss-mode-konzept.md` (KISS-Mode, VARA, Messungen), `docs/client-change-requests.md`
(alle Änderungen), `PLANUNG.md` (Entscheidungen).

Stand: 16.11.2026 (Release 1.0.0 und folgende Build-Versionen)

---

## 1. Die Teile

| Programm | Aufgabe | Start | Konfiguration |
|---|---|---|---|
| **TinyBox** | die Mailbox (BBS): Post, Bulletins, Chat-Boards, Spiele, Forwarding, Eingangsordner, Sysop-Konsole und Web-GUI (Kapitel 6) | `tinybox.bat` | `tinybox.conf` |
| **TBClient** (`tbclient`) | Programm für Benutzer: Chat, Post, Spiele, Client zu Client, Monitor, APRS, Terminal – im Browser | `tbclient.bat` | `tbclient.conf` |
| **kisshub** | besitzt den KISS-TNC (PK-232, TM-D710, DR-635, TNC7multi, TH-D74/75, TNC2, Direwolf-KISS, VARA FM/HF, modem73) und teilt ihn per KISS-TCP; misst die Verbindungsqualität | `kisshub.bat -p <profil>` bzw. `python -m kisshub -c <datei> -p <profil>` | `kisshub.conf` (eine Datei für alle TNCs) |
| **Direwolf** | Soundkarten-Modem (AFSK 1200/9600) mit eigenem AX.25 (AGW) oder als reiner KISS-TNC; das Release bringt den Fork `direwolf-tinybox.exe` mit (Verbindungsstatistik) | `direwolf.exe` | `direwolf.conf` (eigener Ordner, z. B. `C:\direwolf`) |
| **VARA FM/HF** | Soundkarten-Modem von EA5HVK, hier als KISS-TNC (Port 8100) | `VARAFM.exe` | im Programm (Settings → VARA Setup) |
| **brocastd** | brocast-**Station** (sendet die Bulletins der TinyBox als Seiten, UI-Frames) **oder** **Listener** (empfängt Seiten, zeigt sie im Browser) – 1.3, `brocast/README.md` | `brocast\brocastd.bat` | `brocast\brocastd.conf` |
| **Steuerkonsole** (`tbstart`) | startet, überwacht und stoppt alle Programme einer Station in einem Fenster, Update per `git pull` (`INSTALL.md`) | `TinyBox-Start.bat` bzw. `python -m tbstart` | `tbstart.conf` |
| **dxfeed** | DX-Cluster → DX-Zusammenfassung und „DX jetzt“ als Bulletins (1.3) | `dxfeed.bat`, Aufgabenplanung | `dxfeed.conf` |
| **GeoSphere-Skripte** | Wetter, Warnungen, Prognose von GeoSphere Austria als Bulletins (1.3) | Aufgabenplanung (`geosphere_aufgaben_einrichten.bat`) | Variablen in der .bat, Aufrufparameter |
| **Feeder-Pi** | optional: dxfeed und GeoSphere auf einem Raspberry Pi; `pi_abholung.py` holt die Bulletins zur TinyBox (`feederpi/README.md`) | systemd am Pi, Aufgabenplanung am TinyBox-Rechner | `pi_abholung_einrichten.bat` |
| **fwdsim** | Testpartner für das Forwarding (`fwdsim/README.md`) | `fwdsim.bat` | `fwdsim.conf` |
| **tbtest** | Testbed: 1–30 simulierte User über einen simulierten 1200-Bd-Funkkanal gegen eine eigene Test-TinyBox (`tbtest/README.md`) | `tbtest.bat` | `tbtest.conf` im Testbed-Verzeichnis |

Jedes Programm läuft für sich allein; gemeinsam nutzen alle nur die Bibliothek `prcore`, die
immer mitkommt. Auf jedem Rechner, der einen KISS-TNC nutzt, läuft ein eigener kisshub.

Die `*.conf` gehören nie ins Repo; im Repo liegen nur die `*.conf.example`.

### 1.1 Zwei Betriebsarten

```
AGW:   TinyBox / Client ──AGW 8000──► Direwolf (macht AX.25 selbst) ──► Funkgerät

KISS:  TinyBox / Client ──KISS 8101──► kisshub ──► TNC ──► Funkgerät
       (machen AX.25 selbst)                       ├─ PK-232 / TM-D710 (seriell)
                                                   ├─ Direwolf (KISS-TCP 8001)
                                                   └─ VARA FM  (KISS-TCP 8100, Tunnel)
```

| | AGW | KISS |
|---|---|---|
| Wer macht AX.25 (T1, T2, Fenster, Wiederholungen)? | Direwolf (`direwolf.conf`) | TinyBox / Client selbst |
| Wo stehen Funkrate, TXDELAY? | `direwolf.conf` | kisshub (Profil, `kisshub.conf`, bei VARA gemessen) |
| Verbindungsqualität | nur mit Direwolf-Fork (`Q`) | eingebaut, dazu kisshub-Auswertung (CR67) |
| Mehrere Programme am selben TNC | ja (AGW-Clients) | ja (alle über den kisshub) |

### 1.2 Ports (alle nur 127.0.0.1, außer Web-GUIs)

| Port | wer lauscht | wofür |
|---|---|---|
| 8000 | Direwolf | AGW (`AGWPORT`) |
| 8001 | Direwolf | KISS-TCP (`KISSPORT`) |
| 8100 | VARA FM | KISS-Interface |
| 8300 / 8301 | VARA FM | Befehls-/Datenport (kisshub liest 8300 nur mit) |
| 8101 | kisshub | KISS-TCP für TinyBox, Client, brocastd |
| 8102 | kisshub | Status (`GET /status`, JSON) – immer kisshub-Port + 1 |
| 6300 | TinyBox | Telnet-Testport |
| 10093 (UDP) | TinyBox | AXUDP-Port (`[axudp]`, PLANUNG 25) |
| 8080 | TinyBox | Sysop-Web-GUI |
| 7744 | Client | Web-GUI des Clients |
| 8090 | brocastd (Station) | Ingest – die TinyBox liefert ihre Bulletins; nur 127.0.0.1 |
| 7733 | brocastd | Web-GUI (Listener-Oberfläche, Sendung der Station) |
| 10094 (UDP) | TBClient | eigener AXUDP-Port (`[tinybox] axudp_port`, 3.8) |
| 8011 | modem73 | KISS-TCP (3.5a) |

### 1.3 Woher die Inhalte kommen: Eingangsordner, TinyBox, brocast

```
GeoSphere-Skripte ──┐
dxfeed ─────────────┼──► eingang\ ──► TinyBox ──► Bulletins (Mailbox, TBClient, Forwarding)
pi_abholung.py ─────┘    (*.txt)        │
(vom Feeder-Pi)                         └──► Ingest :8090 ──► brocastd Station ──► Funk (UI-Frames)
                                                                                     │
                                         Browser :7733 ◄── brocastd Listener ◄───────┘
```

**Der Eingangsordner** (`[inbox]` in `tinybox.conf`, Standard `eingang` neben der
`tinybox.conf`) ist die Schnittstelle für Skripte. Nur die **TinyBox** liest ihn – alle
`poll_sec` Sekunden (Standard 10). Sie nimmt nur `*.txt`, die älter als 2 s sind (Skripte
schreiben erst `.tmp` und benennen dann um), macht daraus ein Bulletin und schiebt die Datei
nach `eingang\erledigt\`; Abgelehntes landet in `eingang\fehler\` mit einer `.err`-Datei, die
den Grund nennt. Läuft die TinyBox nicht, bleiben die Dateien liegen und werden beim nächsten
Start verarbeitet. Aufbau einer Datei:

```
To: WX                        Pflicht: Rubrik (Bulletin-Ziel)
Subject: Wetter 19:00         Pflicht: Betreff (höchstens 60 Zeichen)
From: OE3ABC                  optional, Standard: Sysop-Rufzeichen
Replace: geosphere-wetter     optional: gleichnamiges Bulletin ersetzen (gleiche Nummer)
Valid: 6h                     optional: 90m / 6h / 2d, danach gelöscht
Brocast: {"typ":"wx", ...}    optional: die brocast-Seite zu diesem Bulletin

Text ...
```

Skripte schreiben nur in `ALL` und angenommene Rubriken: Steht in der `tinybox.conf` ein
Abschnitt `[rubrics]`, müssen dort auch `WX`, `WARN`, `DX` usw. angenommen sein. Kommt per
`Replace:` derselbe Inhalt noch einmal, verlängert die TinyBox nur die Gültigkeit.

**Die Lieferanten** (nicht im Windows-Release-Paket, nur im Git-Repo):

| Lieferant | einrichten | liefert |
|---|---|---|
| GeoSphere-Skripte (`geosphere_station.py`, `geosphere_warnungen.py`, `geosphere_prognose.py`) | `geosphere_aufgaben_einrichten.bat` – Windows-Aufgabenplanung, ohne Fenster; Region und Locator oben in der .bat bzw. im Skript | Wetter stündlich, Warnungen alle 15 min (nur bei Änderung), Prognose je Locator alle 3 h – an `WX` bzw. `WARN`, mit brocast-Seite |
| dxfeed | `dxfeed.conf` (Rufzeichen bei `[cluster] login`); Sammler im Dauerbetrieb über die Steuerkonsole (`tbstart.conf`: `dxfeed = yes`) oder `dxfeed_dauerbetrieb.bat`; dazu `dxfeed_aufgabe_einrichten.bat` | an `DX`: Zusammenfassung der letzten 24 h alle 3 h, „DX jetzt“, „Bänder jetzt“, „Neu auf dem Band“ alle 10 min – Details in 6.6 |
| Feeder-Pi | `feederpi/README.md`, am TinyBox-Rechner `pi_abholung_einrichten.bat` | dieselben Bulletins, geholt alle 5 min per SSH; die Aufgaben am TinyBox-Rechner dann abschalten, sonst kommt alles doppelt |
| eigene Skripte | Datei wie oben in den Eingangsordner legen | beliebig |

Die Skripte schreiben standardmäßig in `eingang` neben sich selbst (`--tinybox [ORDNER]`);
dxfeed nimmt den Ordner aus `[inbox] dir` der `tinybox.conf`. Unter Linux mit systemd ist es
`/run/tinybox/eingang` (`PRODUCTION.md`) – `[inbox] dir` und die Skripte müssen auf denselben
Ordner zeigen.

**Von der TinyBox zu brocast.** Mit `[brocast] publish = yes` meldet die TinyBox jedes neue,
geänderte oder gelöschte Bulletin an brocastd (`ingest_url`, Standard
`http://127.0.0.1:8090/api/v1`, `token` wie `[station] token` in der `brocastd.conf`).
Trägt das Bulletin die Kopfzeile `Brocast:`, geht statt des Textes diese Seite über Funk (meist
1–3 Frames statt des ganzen Textes). `destinations` schränkt die Rubriken ein, `air_days` die
Sendedauer; Bulletins an `alert_destinations` (Standard `WARN`) werden Warnseiten – aber nur,
wenn sie vom Sysop oder aus dem Eingangsordner kommen. TBNEWS geht nie über brocast.

**Station oder Listener.** brocastd läuft auf einem Rechner in genau einer Rolle
(`[brocastd] mode`):

- **Listener** – empfängt Seiten und zeigt sie im Browser (http://127.0.0.1:7733/). Braucht nur
  den Funkzugang (Direwolf oder kisshub), keine TinyBox. So richtet ihn der
  Konfigurationsdialog ein (`INSTALL.md`).
- **Station** – sendet. Ihre Seiten bekommt sie ausschließlich über die Ingest-Schnittstelle,
  und die nimmt nur Verbindungen von `127.0.0.1` an (`ingest_host` muss 127.0.0.1 oder
  localhost sein). Eine Station gibt es deshalb **nur zusammen mit einer TinyBox am selben
  Rechner**; ohne TinyBox kämen nur einzelne Seiten von Hand (`py -3 -m brocast bild … --senden`,
  `brocast/README.md`). Station und TinyBox teilen sich den Funkzugang (Direwolf über AGW oder
  den kisshub).

Eine Station einrichten (am Rechner der TinyBox):

1. `brocast\brocastd.conf`: `[brocastd] mode = station`, `callsign` = eigenes Rufzeichen mit
   einer SSID, die nicht die der Mailbox ist (z. B. `OE3ABC-5`; ohne gültiges Rufzeichen startet
   brocastd nicht). Wer will, setzt in `[station]` einen `token`.
2. `tinybox.conf`: `[brocast] publish = yes`, `ingest_url` wie oben, derselbe `token`.
   Welche Rubriken über Funk gehen: `destinations`.
3. brocastd und TinyBox neu starten (Steuerkonsole: `R`). Die Seite „Sendung“ der brocastd-Web-GUI
   zeigt, was gesendet wird; jeder gesendete Frame steht in `brocast\logs\Sendeprotokoll_<JJJJ-MM>.txt`.

---

## 2. Konfiguration

> **Stand:** Der Aufbau aus CR70 ist umgesetzt (kisshub 2026.10.18.7, tbclient 2026.10.18.3,
> TinyBox, brocastd, dxfeed, fwdsim; `PLANUNG.md` 17.2). Die `*.conf.example` folgen ihm.
> Alte Schlüssel werden weiter gelesen – die Tabelle in 2.8 zeigt alt → neu.

### 2.1 Grundregel: jeder Wert hat genau einen Besitzer

| Wert | Besitzer | alle anderen |
|---|---|---|
| Funkrate, TXDELAY, Persistence, SlotTime | **AGW:** `direwolf.conf` – **KISS:** kisshub | lesen ihn von dort |
| AX.25-Werte (paclen, Fenster, T1, T2 …) | **AGW:** `direwolf.conf` (PACLEN, MAXFRAME, EMAXFRAME, FRACK, RETRY) – **KISS:** Profil des kisshub | `[ax25]` nur zum Überschreiben |
| kisshub-Adresse | `kisshub.conf [server] port` | nur `[kiss] port`; Host immer 127.0.0.1, Status = Port + 1 |
| Direwolf-Ports | `direwolf.conf` (AGWPORT, KISSPORT) | `[agw] direwolf_conf` zeigt auf die Datei |
| Station, Mailbox-Call, Inbox-Ordner | `tinybox.conf` | dxfeed, fwdsim lesen `tinybox.conf` mit |

**`direwolf_conf`** darf ein **Ordner** (`C:\direwolf` → dort `direwolf.conf`) oder eine
**Datei** sein. Gelesen werden: `AGWPORT`, `KISSPORT`, `MODEM`, `TXDELAY`, `PERSIST`,
`SLOTTIME`, `PACLEN`, `MAXFRAME`, `EMAXFRAME`, `FRACK`, `RETRY` (die letzten beiden nur zur
Anzeige). Steht Direwolf auf einem anderen PC oder fehlt der Eintrag, gelten die Standardwerte
bzw. `[ax25]`.

Jedes Programm zeigt beim Start, **woher** jeder Funkwert kommt (`kisshub`, `gemessen`,
`direwolf.conf`, `conf`).

### 2.2 `tinybox.conf` (Funk- und Verbindungsteil)

```ini
[radio]
interface = agw                ; agw | kiss

[agw]                          ; nur bei interface = agw
direwolf_conf = C:\direwolf    ; Ordner oder Datei; daraus: AGWPORT, PACLEN, EMAXFRAME/MAXFRAME
; host    = 127.0.0.1          ; Standard; nur wenn Direwolf auf einem anderen PC läuft
; port    = 8000               ; Standard: AGWPORT aus direwolf.conf, sonst 8000
channel   = 0                  ; Direwolf-Kanal (CHANNEL n in direwolf.conf)
reconnect_sec = 5
; Verbindungsqualität (nur mit Direwolf-Fork, AGW 'Q')
quality_poll_sec      = 30     ; 0 = aus
quality_window_frames = 50
quality_window_min    = 30
quality_min_frames    = 20     ; darunter vorläufig: jede Wiederholung kostet einen Balken
quality_steps         = 5, 10, 20, 35, 50

[kiss]                         ; nur bei interface = kiss
port = 8101                    ; kisshub; Status automatisch auf port + 1, Host immer 127.0.0.1

[ax25]                         ; OPTIONAL – nur eintragen, um etwas zu überschreiben
; paclen       =               ; agw: Standard PACLEN aus direwolf.conf (sonst 256)
;                              ; kiss: Standard aus dem kisshub-Profil
; maxframe     =               ; agw: = max_outstanding, Standard EMAXFRAME/MAXFRAME
; maxframe_ext =               ; nur kiss (Modulo 128)
; version      = 2.2           ; nur kiss: 2.2 (SABME/SREJ/XID, fällt selbst auf 2.0 zurück) | 2.0
; srej         = yes           ; nur kiss
; v20_digis    = OE3XYZ-5      ; nur kiss: Digis, die nur v2.0 können (z. B. TM-D700) –
;                              ; Verbindungen über sie mit SABM/Modulo 8, alle anderen Digis = v2.2
; v20_digi_paclen = 128        ; nur kiss: längster I-Frame über einen solchen Digi
;                              ; (TM-D700: 256 nein, 128 ja)
; n2 / t1_min_sec / t1_max_sec / t2_sec / t3_sec   ; nur kiss, Standard aus dem kisshub-Profil
```

Alle übrigen Abschnitte (`[station]`, `[mailbox]`, `[telnet]`, `[web]`, `[logging]`, `[chat]`,
`[rubrics]`, `[forward]` …) bleiben wie in `tinybox.conf.example`.

### 2.3 `tbclient.conf`

```ini
[station]
mycall  = OE3ABC
locator = JN88bn

[tinybox]
call         = OE3ABC-1        ; die eigene TinyBox (Mailbox)
ui           = auto            ; auto | yes | no – Chat-Ereignisse als UI-Frames
auto_connect = no
max_channels = 5               ; gleichzeitige Verbindungen, 1 … 10 (eingehende mitgezählt)
telnet_host  = 127.0.0.1       ; nur für interface = telnet
telnet_port  = 6300

[radio]
interface = kiss               ; agw | kiss | telnet

[agw]                          ; nur bei interface = agw
direwolf_conf = C:\direwolf    ; daraus AGWPORT, MODEM + TXDELAY (Zeitschätzung für Bilder)
channel   = 0
; port    = 8000               ; Standard: AGWPORT aus direwolf.conf

[kiss]                         ; nur bei interface = kiss
port = 8101

[ax25]                         ; OPTIONAL, wie bei der TinyBox (nur kiss),
; v20_digis = OE3XYZ-5         ; auch v20_digi_paclen – gilt für Connects über Digis (3.6)

[images]
target_bytes  = 4096
; bytes_per_sec =              ; Standard: aus der Funkrate geschätzt (kisshub bzw. direwolf.conf)
```

`[web]`, `[sync]`, `[storage]` wie in `tbclient.conf.example`.

### 2.4 `kisshub.conf` – der einzige Ort für TNC und Modem

**Ein Abschnitt je TNC** (seit kisshub 2026.11.05): Jeder TNC hat in der `kisshub.conf` seinen
eigenen Abschnitt, und darin stehen **alle** seine Werte – Anschluss, Weck- und Init-Dialog,
Funkwerte, AX.25-Empfehlung. Im Programm stehen keine Gerätewerte mehr. Der Abschnittsname ist
der Profilname:

```
kisshub.bat -p pk232        kisshub.bat -p tm-d710        kisshub.bat -p tm-d710-9k6
kisshub.bat -p vara-fm      kisshub.bat -p direwolf       kisshub.bat -l   (Liste)
```

Regeln:
- `-p <name>` wählt den Abschnitt `[<name>]`; ohne `-p` gilt `[kisshub] profile`.
- **Globale Abschnitte** sind nur `[kisshub]`, `[server]`, `[log]`, `[console]`, `[update]`.
  Jeder andere Abschnitt ist ein TNC und braucht `type = tnc | vara | direwolf | modem73`.
- **`type`** bestimmt den Programmteil dahinter: `tnc` (KISS-TNC seriell oder TCP, mit oder ohne
  Terminal-Dialog), `vara` (Tunnel im KISS-Typ 2, 3.5), `direwolf` (Werte aus `direwolf.conf`),
  `modem73` (kisshub startet modem73, 3.5a).
- **Eigene Namen** sind erlaubt: `[pk232-hf]`, `[tm-d710-oe3tec]` … `base = <anderer Abschnitt>`
  übernimmt zuerst alle Schlüssel des anderen Abschnitts; darunter steht nur, was abweicht.
- **Fehlt ein Pflichtwert**, startet kisshub nicht und nennt alle fehlenden Schlüssel auf
  einmal. Ein unbekannter Schlüssel (Tippfehler) ist ebenfalls ein Fehler.
- `{profile}` in Dateinamen (`[log] file`, `links_file`) wird zum Profilnamen – jedes Gerät hat
  sein eigenes Log.
- **Alte conf** (mit `[tnc]`, `[kiss]`, `[ax25]`, `[vara]` oder `[x.profil]`): kisshub startet
  nicht und verweist auf `kisshub.conf.example` – umstellen wie unten.
- `kisshub -h` (oder `-?`) zeigt die Hilfe, `kisshub -l` die TNC-Abschnitte der conf.

**Vorlage:** `kisshub.conf.example` enthält alle bekannten TNCs vollständig (`pk232`, `tm-d710`,
`tm-d710-9k6`, `tnc7multi`, `tnc7multi-9k6`, `th-d74`, `th-d75`, `tnc2-kiss`, `generic`,
`vara-fm`, `vara-hf`, `direwolf`, `modem73`), mit den Werten und der Testgeschichte als
Kommentar. Am einfachsten die benötigten Abschnitte übernehmen und `device` anpassen.

**Beispiel** (Ausschnitt, PK-232 an COM6):

```ini
[kisshub]
profile = pk232                ; Standard ohne -p

[server]
port = 8101                    ; Status automatisch auf 8102, Host immer 127.0.0.1

[log]
file       = kisshub-{profile}.log
links_file = kisshub-links-{profile}.jsonl

[pk232]
type          = tnc
display       = PK-232
transport     = serial
device        = COM6
serial_baud   = 9600           ; TBAUD des PK-232
reconnect_sec = 10
prompt        = cmd:
step_timeout  = 3
wake          =
    *                      ! cmd: AEA PK-232 Copyright  @2
    <CR>                   @1.5
    ^C<CR>                 @2
    <C0><FF><C0><00><00>   !-  @2
init          =
    EXPERT ON
    VHF ON
    HBAUD 1200
    ...
    KISS ON                !-  @1
    HOST ON                !-  @1.5
exit_kiss     = yes            ; Strg+C: TNC verlässt KISS (Terminal/pk232py findet cmd:)
exit          =
    KISS OFF
settle_sec    = 1
send_params   = yes
air_baud      = 1200
txdelay_ms    = 600
persist       = 63
slottime_ms   = 100
max_lead_ms   = 1500
paclen        = 256
maxframe      = 4
maxframe_ext  = 7
t1_min_sec    = 3
t1_max_sec    = 30
t2_sec        = 1.5

[pk232-langsam]                ; eigene Variante: alles vom pk232, nur TXDELAY anders
base          = pk232
txdelay_ms    = 800
```

**Schreibweise der Dialog-Schritte** (`wake`, `init`, `exit` – je Zeile ein Schritt, eingerückt):

```
<senden> [! <antwort> <antwort> ...] [@<sekunden>]
```

- `<CR>`, `<LF>` und `<xx>` (zwei Hex-Ziffern) sind Bytes, `^C` ist Strg+C, `^Q` ist XON.
- `init`- und `exit`-Zeilen bekommen am Ende ein CR, `wake`-Zeilen nicht.
- Ohne `!` wartet der Schritt auf `prompt` (z. B. `cmd:`). `! cmd: AEA` gilt als beantwortet,
  wenn eines dieser Wörter kommt. `!-` wartet nur und erwartet nichts (die Zeile, die in KISS
  schaltet).
- Ohne `@` gilt `step_timeout`.
- `wake`: die Schritte werden der Reihe nach probiert, bis einer eine Antwort bekommt.
  `init`: jede Zeile muss ihre Antwort bekommen; `?bad`, `?EXPERT command` usw. brechen ab.

**Alle Schlüssel eines TNC-Abschnitts:**

| Schlüssel | Pflicht | Bedeutung |
|---|---|---|
| `type` | immer | `tnc` \| `vara` \| `direwolf` \| `modem73` |
| `base` | – | Abschnitt, dessen Schlüssel zuerst gelten |
| `display`, `notes`, `hint`, `start_note` | – | Texte für Startblock, Status, Fehlermeldung; `start_note` kennt `{air_baud}` und `{switch}` |
| `transport` | immer | `serial` \| `tcp` (vara, direwolf, modem73: tcp) |
| `device`, `serial_baud` | bei serial | z. B. `COM6` / `9600`, Raspberry Pi `/dev/ttyUSB0` |
| `dtr`, `rts`, `rtscts` | – | Leitungen (Standard yes / yes / no) |
| `host`, `port` | `port` bei tcp | Host Standard 127.0.0.1 |
| `reconnect_sec` | immer | Wartezeit bis zum nächsten Versuch |
| `prompt`, `step_timeout` | bei Dialog | Eingabeaufforderung des TNC, Standard-Wartezeit je Schritt |
| `wake`, `init`, `exit` | – | Dialog-Schritte (siehe oben) |
| `exit_kiss` | bei tnc | beim Beenden C0 FF C0 senden, dann die `exit`-Zeilen |
| `settle_sec` | immer | Pause nach dem Init, bevor der erste KISS-Rahmen geht |
| `send_params` | bei tnc | TXDELAY, persist, slottime als KISS-Befehle senden; bei vara/direwolf/modem73 nur `no` |
| `persist`, `slottime_ms` | bei send_params = yes | KISS P (0–255) und SlotTime |
| `smack` | – | KISS mit CRC-16 (3.3a), nicht bei VARA |
| `hbaud` | – | Funkraten, die der TNC per `HBAUD n` kann; `air_baud` ersetzt dann die HBAUD-Zeile im Init |
| `switch_positions` | – | Funkrate → Schalterstellung **am Gerät**, z. B. `1200:1k2 9600:9k6` (nur Anzeige und Hinweis) |
| `air_baud`, `txdelay_ms`, `max_lead_ms` | bei tnc, vara, direwolf | Funkwerte (bei modem73 aus dem Modus) |
| `paclen`, `maxframe`, `maxframe_ext`, `t1_min_sec`, `t1_max_sec`, `t2_sec` | bei tnc, vara, direwolf | AX.25-Empfehlung an TinyBox und Client; `n2`, `t3_sec` wahlweise |
| `vara_tunnel`, `vara_bundle_ms`, `vara_bundle_max` | `vara_tunnel` bei vara | Tunnel (3.5) |
| `vara_monitor`, `vara_host`, `vara_cmd_port`, `vara_sn_window_ms` | – | VARA-Befehlsport mitlesen (Kapitel 4) |
| `direwolf_conf` | bei direwolf | Ordner oder Datei; was **dort** steht, gewinnt (3.4) |
| `callsign`, `exe`, `modulation` … | bei modem73 | die modem73-Werte (3.5a) |

**Globale Abschnitte:**

| Abschnitt | Schlüssel | Bedeutung |
|---|---|---|
| `[kisshub]` | `profile` | Standard-TNC ohne `-p` |
| `[kisshub]` | `v20_calls` | Stationen, die nur AX.25 v2.0 können: TinyBox und Client rufen sie gleich mit SABM statt SABME (3.6) |
| `[server]` | `port` | KISS-TCP für TinyBox, Client, brocastd (Standard 8101) |
| `[log]` | `level`, `file`, `trace`, `status_every_sec`, `links_file` | Logging, Links-Datei (Kapitel 4) |
| `[console]` | `color` | Farben im Fenster |
| `[update]` | `check` | einmal am Tag nach einer neuen Version fragen |

**Die Werte der mitgelieferten TNCs** (`kisshub.conf.example`):

| Abschnitt | Weg | air_baud | txdelay_ms | send_params | max_lead_ms | AX.25-Empfehlung |
|---|---|---|---|---|---|---|
| `pk232` | seriell, Init-Dialog | 1200 | 300 | yes | 1500 | 1200-Bd-Werte |
| `tm-d710` / `tm-d710-9k6` | seriell, Init-Dialog (`HBAUD <air_baud>`, `KISS ON`, `RESTART`) | 1200 / 9600 | 300 | yes | 1500 | 1200- / 9600-Bd-Werte |
| `tnc7multi` / `tnc7multi-9k6` | seriell/USB, schon in KISS (Drehschalter 1k2/9k6), SMACK | 1200 / 9600 | 150 | yes (P 64, SlotTime 50) | 1500 | 1200- / 9600-Bd-Werte |
| `th-d74`, `th-d75`, `tnc2-kiss`, `generic` | seriell, schon in KISS (kein Dialog) | 1200 | 300 | yes | 1500 | 1200-Bd-Werte |
| `direwolf` | tcp, KISSPORT | MODEM, sonst 1200 | TXDELAY, sonst 300 | no | 1500 | PACLEN/MAXFRAME/EMAXFRAME, sonst 1200-Bd-Werte |
| `vara-fm`, `vara-hf` | tcp 8100, Tunnel | 350 | 2700 | **no** | 12000 | 256 B, Fenster 4, T1 18–90 s, T2 0,3 s |
| `modem73` | tcp 8011, startet modem73 (3.5a) | aus dem Modus (fest je Rahmen) | Vorlauf + Rahmenzeit | **no** | Burst | aus dem Modus: QAM16 1/2 short 223 B, Fenster 4, T1 10–60 s, T2 0,5 s |

*1200-Bd-Werte:* paclen 256, Fenster 4 (Modulo 8) / 7 (Modulo 128), T1 3–30 s, T2 1,5 s.
*9600-Bd-Werte* (Startwerte, am Funk noch zu prüfen): paclen 256, Fenster 7 / 7, T1 1,5–15 s, T2 0,5 s.
Früher wählte kisshub die 9600-Bd-Werte selbst, sobald `air_baud = 9600` gesetzt war. Jetzt
stehen sie ausdrücklich im Abschnitt – dafür gibt es `tm-d710-9k6` und `tnc7multi-9k6`.
Die VARA-Werte sind am 18.10.2026 gemessen (Konzept 8d). `th-d74`, `th-d75` und `tnc2-kiss`
sind noch nicht am Gerät getestet.

**Umstellung einer alten conf** (vor kisshub 2026.11.05):

| alt | neu |
|---|---|
| `[tnc] profile` | `[kisshub] profile` |
| `[tnc.<profil>] device / serial_baud / rtscts …` | im Abschnitt `[<profil>]` |
| `[kiss.<profil>] air_baud / txdelay_ms …` | im Abschnitt `[<profil>]` |
| `[kiss]`, `[ax25]` (für alle Profile) | in jedem TNC-Abschnitt, der sie braucht |
| `[tnc] exit_kiss_on_stop` | `exit_kiss` |
| `[tnc] init_lines = A \| B \| KISS ON` | `init =` mit einer Zeile je Schritt |
| `[tnc] direwolf_conf` | `direwolf_conf` im Abschnitt `[direwolf]` |
| `[vara] monitor / host / cmd_port / sn_window_ms` | `vara_monitor / vara_host / vara_cmd_port / vara_sn_window_ms` im Abschnitt `[vara-fm]` |
| `[modem73]` (ohne `type`) | Abschnitt `[modem73]` mit `type = modem73` und den Anschlusswerten |

**So kommen die Werte bei TinyBox und Client an:** Beide fragen den kisshub-Status
(`http://127.0.0.1:<port + 1>/status`, Block `radio`) alle 30 s ab und übernehmen Funkrate,
TXDELAY und die AX.25-Empfehlung für jede **neue** Verbindung. Im Log steht dann
`radio values from kisshub (profile vara-fm): air_baud 350, txdelay 2700 ms, …`. Was in der
eigenen `[ax25]` steht (oder als alter Schlüssel in `[kiss]`), bleibt und gewinnt.

### 2.5 `brocastd.conf`

```ini
[radio]
interface = agw                ; agw | kiss

[agw]
direwolf_conf = C:\direwolf    ; AGWPORT, MODEM, TXDELAY
channel = 0

[kiss]
port = 8101                    ; kisshub (oder Direwolf-KISSPORT direkt, z. B. 8001)

[station]
; baud / txdelay_ms            ; entfallen: aus direwolf.conf bzw. kisshub
airtime_percent = 15           ; Rest wie in brocastd.conf.example
```

Die Systemrubrik **TBNEWS** (Client-News) geht nie über brocast – auch nicht, wenn sie in
`[brocast] destinations` der TinyBox steht (entschieden 20.10.2026, `PLANUNG.md` 19). Was
brocastd sendet und wie Listener, Bilder, Wetterseite und Dictionary funktionieren, steht in
`brocast/README.md`.

### 2.6 `dxfeed.conf`

```ini
[tinybox]
conf = tinybox.conf            ; daraus der Inbox-Ordner ([inbox] dir)

[digest]
; inbox =                      ; nur noch zum Überschreiben
```

`[cluster]`, `[data]`, Rest von `[digest]`, `[log]` wie in `dxfeed.conf.example`.

### 2.7 `fwdsim.conf`

```ini
[tinybox]
conf = tinybox.conf            ; daraus mailbox_call, haddress, Telnet-Port, DB-Pfad
forward_host = 127.0.0.1       ; Testdaten bleiben hier
forward_port = 0
forward_password =
telnet_user  = OE3ABC

[agw]
direwolf_conf = C:\direwolf    ; paclen, max_outstanding, Port
channel = 0
via     =
```

`[fwdsim]`, `[hop]`, `[remote]` wie in `fwdsim.conf.example`.

### 2.8 Alt → neu

Alte Schlüssel werden weiter gelesen. Steht einer noch in der Datei, gilt er als bewusste
Überschreibung; beim Start erscheint ein Hinweis (z. B. `[kiss] air_baud = 1200 überschreibt
den kisshub-Wert 350 – kann entfernt werden`).

| alt | neu |
|---|---|
| tinybox `[direwolf] agw_host / agw_port / agw_radio_port` | `[agw] host / port / channel` |
| tinybox `[direwolf] paclen / max_outstanding` | aus `direwolf.conf`, sonst `[ax25] paclen / maxframe` |
| tinybox `[direwolf] quality_*` | `[agw] quality_*` |
| tinybox / tbclient `[kiss] air_baud / txdelay_ms` | kisshub (TNC-Abschnitt der `kisshub.conf`) |
| tinybox / tbclient `[kiss] host / status_port / channel` | fest 127.0.0.1 / `port + 1` / 0 |
| tbclient `[tinybox] link` | `[radio] interface` |
| tbclient `[direwolf] agw_host / agw_port / radio_port` | `[agw] host / port / channel` |
| kisshub `[server] listen / status_port` | fest 127.0.0.1 / `port + 1` |
| kisshub: je TNC eine eigene conf | eine `kisshub.conf`, ein Abschnitt je TNC, Start mit `-p <name>` (2.4) |
| brocastd `[direwolf] interface / agw_port / kiss_port / channel` | `[radio] interface`, `[agw]`, `[kiss]` |
| brocastd `[station] baud / txdelay_ms` | aus `direwolf.conf` bzw. kisshub |
| tbclient `[images] bytes_per_sec` | geschätzt aus der Funkrate (70 %), danach gemessen |
| fwdsim `[agw] radio_port / port / paclen / max_outstanding` | `[agw] channel`, Rest aus `direwolf.conf` |
| dxfeed `[digest] inbox` | aus `tinybox.conf` |
| fwdsim `[tinybox] call / haddress / ax25_call / telnet_* / db` | aus `tinybox.conf` |

### 2.9 `[update]` – Hinweis auf einen neuen Release (alle vier Programme)

Einmal am Tag fragt jedes Programm bei GitHub nach dem neuesten Release von
`oe3gas/Tinybox` und vergleicht ihn mit der eigenen Release-Version (`prcore/release.py`,
`RELEASE`). Es ist nur ein Hinweis: heruntergeladen oder installiert wird nichts, das Update
bleibt `git pull` (Abschnitt „Laufend“ in `GIT-ANLEITUNG.md`). Ohne Internet passiert nichts,
auch keine Fehlermeldung.

```ini
[update]
check    = yes   # alle vier Programme; no = nie fragen
announce = yes   # nur tinybox.conf: EIN Bulletin pro neuem Release in TBNEWS
```

| Programm | Hinweis |
|---|---|
| TinyBox | Warnzeile im Log, `STATUS` an der Konsole, Link unter der Version in der Sysop-Web-GUI; mit `announce = yes` ein Bulletin in TBNEWS |
| TBClient | Banner in der Web-GUI (wegklickbar) und Zeile im Konsolenfenster |
| brocastd | Warnzeile im Log, Zeile „TinyBox-Release“ auf der Statusseite des Listeners |
| kisshub | Warnzeile im Log |

**Das Bulletin** (TinyBox): genau eines pro Release, auch nach Neustarts oder wenn der Sysop
es löscht (gemerkt in `data/release.json`). Ein neuerer Release ersetzt das Bulletin des
älteren. TBNEWS geht nie über Forwarding und nie über brocast – keine Kopien im Netz, keine
Dauerbeschallung. Mit `announce = no` gibt es nur den Hinweis; Konsolenbefehle:

- `UPDATE` – jetzt bei GitHub nachfragen (statt auf den Tagestakt zu warten)
- `UPDATE NEWS` – das Bulletin zum neuen Release jetzt senden

---

## 3. Betriebsrezepte

### 3.1 Packet 1200 Bd über Direwolf (AGW) – der Standardbetrieb

1. Direwolf starten (Fenster zeigt „Ready to accept AGW client application … on port 8000“).
2. `tinybox.conf`: `[radio] interface = agw`, `[agw] direwolf_conf = C:\direwolf`.
3. `tbclient.conf` (Rechner des TBClients): `[radio] interface = agw`, `[agw] direwolf_conf` auf dessen Direwolf.
4. TinyBox, dann Client starten.

AX.25-Einstellungen (PACLEN, MAXFRAME, EMAXFRAME, FRACK, RETRY, TXDELAY) stehen hier nur in
der `direwolf.conf`.

### 3.2 KISS mit Hardware-TNC: PK-232

1. `kisshub.conf`: Abschnitt `[pk232]` aus `kisshub.conf.example`, dort `device = COM6` (2.4).
2. `kisshub.bat -p pk232` → „TNC answers …“, die Init-Zeilen, „TNC in KISS mode – ready“.
3. TinyBox/Client: `[radio] interface = kiss`, `[kiss] port = 8101`.
4. Ende mit Strg+C im kisshub-Fenster: der PK-232 verlässt KISS (`KISS OFF`, pk232py findet
   ihn wieder).

Der Init-Dialog (am Gerät geprüft, 14./17.10.2026): `EXPERT ON` zuerst (sonst `?EXPERT
command`), `VHF ON`, `HBAUD 1200`, `AWLEN 8`, `PARITY 0`, …, `KISS ON`, `HOST ON`. Der kisshub
weckt den PK-232 aus jedem Zustand (Autobaud, Converse, XOFF, Host Mode, KISS). Beides steht
als `wake` und `init` im Abschnitt `[pk232]` und lässt sich dort ändern.

### 3.3 KISS mit Hardware-TNC: Kenwood TM-D710

1. Am Funkgerät die **TNC-Taste** drücken, bis **PACKET** im Display steht. Im APRS-Modus
   antwortet der TNC nicht. Datenband (A/B) im Menü des Funkgeräts prüfen.
2. `kisshub.conf`: Abschnitte `[tm-d710]` und `[tm-d710-9k6]` aus `kisshub.conf.example`,
   dort `device = COM7`, `serial_baud = 9600` (2.4). `serial_baud` ist nur die Verbindung
   PC ↔ Funkgerät, nicht die Funkrate.
   **Funkrate** 1200 Bd: `-p tm-d710`; 9600 Bd: `-p tm-d710-9k6` (`base = tm-d710`,
   `air_baud = 9600` und die 9600-Bd-AX.25-Werte). Was in `hbaud` nicht steht (`1200 9600`),
   lehnt der kisshub beim Start ab. Bei 9600 auch die Gegenstation auf 9600
   und ein für 9600 geeignetes Datenband (meist 70 cm) wählen; `txdelay_ms` ggf. kürzer.
3. `kisshub.bat -p tm-d710`. Der kisshub schickt `HBAUD <air_baud>`, `KISS ON`, `RESTART`
   (mit 1200 Bd am Gerät geprüft; 9600 noch nicht am Funk getestet) und
   wartet 2 s, bis der TNC in KISS hochgefahren ist. Mit `air_baud` stimmen auch die
   Sendezeit-Schätzung, die Statusabfrage (TinyBox, Client, brocastd) und die AX.25-Empfehlung.
4. TinyBox/Client: `[radio] interface = kiss`, `[kiss] port = 8101`.
5. Ende mit Strg+C: `C0 FF C0` und `KISS OFF` – ein Terminal findet wieder `cmd:`.

Antwortet der TNC nicht, nennt die Fehlermeldung im Log die TNC-Taste. Für den ersten Lauf
`[log] level = DEBUG`: dann steht jedes Byte des Dialogs im Log.

**Flusssteuerung:** Beim TM-D710 ist **RTS/CTS** eingeschaltet (`rtscts = yes` im Abschnitt
`[tm-d710]`). Ist der kleine TNC-Puffer des Funkgeräts voll, nimmt es CTS weg und
der kisshub wartet, bis CTS wieder kommt – das Funkgerät bremst selbst. Das Kabel muss RTS
und CTS durchführen. Der kisshub verlässt sich dabei nicht allein auf den Treiber: Er schreibt
in 32-Byte-Stücken, schiebt jedes Stück ganz aus der Schnittstelle und prüft CTS vor dem
nächsten. So läuft höchstens ein Stück (plus der FIFO des USB-Adapters) über, wenn Treiber
oder Adapter CTS nicht rechtzeitig beachten. Ausschalten mit `rtscts = no` im Abschnitt.
`max_lead_ms` bleibt zusätzlich aktiv (Vorrang für Quittungen).

Ob das Funkgerät überhaupt bremst, zeigt der **CTS-Monitor**: Er fragt CTS alle 2 ms ab, mit
`[log] level = DEBUG` steht jeder Wechsel im Log (`CTS low …` / `CTS high again after … ms`),
die Statuszeile zeigt `CTS low 3x (0.4 s, max 210 ms), writer waits 1 (0.1 s)`. Bleibt `CTS low`
bei einer langen Übertragung auf `0x`, bremst das Gerät nicht über CTS (so der TM-D700 im
KISS-Modus, 26.10.2026). Steht CTS länger als 5 s auf tief, kommt eine Warnung. Unter Linux
meldet der Start zusätzlich, ob der Treiber die Flusssteuerung wirklich eingeschaltet hat
(`driver flow control (termios CRTSCTS) on`). Bricht ein Schreibvorgang ab (Adapter gezogen),
öffnet der kisshub die Schnittstelle neu, statt still nichts mehr zu senden.

**Stand:** Profil und Dialog mit simuliertem TNC getestet, der Init mit 1200 Bd am Gerät;
ein ausführlicher Funktest (9600 Bd, lange Übertragungen) steht aus (Konzept K9).
Gehen trotz RTS/CTS lange Frames verloren, `[ax25.tm-d710] paclen = 128` versuchen.

Als **KISS-TNC** sendet der D710 nur, was TinyBox oder Client liefern – AX.25 v2.2 geht daher
durch ihn. Die v2.0-Grenze betrifft den D710 nur als **Digipeater** (3.6).

### 3.3a KISS mit Hardware-TNC: TNC7multi (IfD)

Alle Werte aus dem Handbuch V1.04 (Firmware TOS 1.04).

1. **Drehschalter** auf **1k2** (KISS, 1200 Bd AFSK) oder **9k6** (KISS, 9600 Bd FSK). Mehr ist
   nicht zu tun: Der TNC ist ab dem Einschalten in KISS, es gibt keinen Init-Dialog. Stellung
   **1** ist ab Werk Flexnet, **Conf** das Einstellmenü – beides geht mit dem kisshub nicht.
   Jedes Drehen startet den TNC neu.
2. **Anschluss:** am besten **USB** (FTDI-Treiber, virtueller COM-Port, Standard **115200 Bd**,
   Strom kommt über USB). Alternativ RS232 mit **Nullmodemkabel** (Standard **38400 Bd**).
   `kisshub.conf`: Abschnitte `[tnc7multi]` / `[tnc7multi-9k6]` aus `kisshub.conf.example`,
   dort `device = COM8`, bei RS232 `serial_baud = 38400`.
   Die Datenrate muss zu der im TNC eingestellten passen (Conf-Befehle `u` / `v`).
3. **Funkrate:** `-p tnc7multi-9k6` (`air_baud = 9600`) nur, wenn der Schalter auf 9k6 steht – der
   kisshub kann die Rate nicht einstellen, nur Sendezeit-Schätzung und AX.25-Empfehlung folgen.
   Andere Raten (4k8 bis 115k2) nur mit dem Zusatzmodem und einer im Conf-Modus angelegten
   KISS-Schalterstellung (`f1`, `r`, `s`); der Start zeigt dann einen Hinweis.
4. `kisshub.bat -p tnc7multi`. Der kisshub schickt nur die KISS-Parameter – im Abschnitt
   stehen die Werte des TNC: **TXDELAY 150 ms, Persistence 64, SlotTime 50 ms**, Duplex aus. TXtail und
   SetHardware braucht der TNC nicht.
5. **SMACK** (KISS mit CRC-16): Der kisshub sendet Datenframes mit Prüfsumme, der TNC schaltet
   daraufhin selbst auf SMACK und sendet ebenfalls mit Prüfsumme. Frames mit falscher
   Prüfsumme verwirft der kisshub (Warnung im Log, Zähler `crc_errors` in Status und
   Statuszeile: `SMACK on (CRC ok 120, bad 0)`). Zurück zu reinem KISS geht nur mit einem
   Neustart des TNC (Schalter drehen oder Strom aus) – CRC-Frames liest der kisshub daher
   immer, auch mit `smack = no`.
6. Ende mit Strg+C: nichts wird an den TNC geschickt, er bleibt in KISS.

**Nur im Conf-Modus einstellbar** (Schalter auf Conf, Terminal 9600 Bd 8N1, z. B. PuTTY): vor
allem die **Modulationsspannung** (`n`, 10…220 = 100…2200 mVss, Standard 1000 mVss) – laut
Handbuch „unbedingt notwendig für einen einwandfreien Betrieb“. Beispiel für die 1k2-Stellung
mit 400 mVss: `@1200`, `n40`, `!1200`. Dazu RX-Mute-Delay (`m`, bei echten Datentransceivern
0) und PTT-Watchdog (`g`, Standard 20 s). Das Handbuch empfiehlt, auch für 1200 Bd den
9k6-Eingang des Funkgeräts zu benutzen.

**Stand:** Profil, SMACK und Konfiguration mit simuliertem TNC getestet (kisshub 2026.10.29),
Funktest steht aus.

### 3.4 KISS mit Direwolf als Modem (für Messungen und den Vergleich mit VARA)

Gleicher AX.25-Automat wie bei VARA, nur das Modem ist anders – dafür gedacht, Modems zu
vergleichen.

1. Direwolf läuft, KISSPORT 8001 offen. **VARA geschlossen** (gleiche Soundkarte!).
2. `kisshub.conf`: Abschnitt `[direwolf]` mit `direwolf_conf = C:\direwolf`; Start
   `kisshub.bat -p direwolf`. Port (KISSPORT), Funkrate (MODEM), TXDELAY, PACLEN und Fenster
   kommen aus der `direwolf.conf` – was dort steht, **gewinnt**. Die Werte im Abschnitt gelten
   nur für das, was die `direwolf.conf` nicht setzt. Die Startzeilen zeigen, woher jeder Wert
   kommt.
3. TinyBox/Client auf `interface = kiss`, Port 8101.

### 3.5 KISS mit VARA FM

**VARA einrichten** (beide Stationen): Settings → VARA Setup → **KISS interface** anhaken, KISS-Port
**8100**; Soundkarte und PTT einstellen; FM System NARROW (Mikrofon/Lautsprecher) bzw. WIDE
(9600er-Datenport). VARA neu starten, `netstat -an | findstr 8100` muss LISTENING zeigen.

**Wichtig zu VARA am KISS-Port** (gemessen 17./18.10.2026):
- VARA nimmt als normalen KISS-Frame (Typ 0) **nur UI-Frames**; SABM/SABME und alles für
  Verbindungen lehnt es mit „Wrong KISS frame“ ab. Der kisshub tunnelt diese Frames deshalb in
  VARAs Typ 2 („Generic Data“). **Beide Stationen brauchen den kisshub** mit Profil `vara-fm`.
- **Keine KISS-Parameter an VARA** (KISS-Kommando 1/2 = VARA-Rahmentyp 1/2 – würde gesendet).
  Das Profil verhindert es; `send_params = yes` wird abgewiesen.
- VARA FM und Direwolf **nie gleichzeitig** an derselben Soundkarte.

**kisshub** (beide Stationen): Start `kisshub.bat -p vara-fm`. Der Abschnitt `[vara-fm]` aus
`kisshub.conf.example` bringt alles mit (transport tcp, Port 8100, air_baud 350, txdelay
2700 ms, max_lead 12000 ms, AX.25-Empfehlung). Darin bei Bedarf ändern:

```ini
[vara-fm]
...
vara_monitor = yes             ; beim ersten Mal jemand ans Funkgerät (PTT-Hänger möglich)
host         = 192.168.1.20    ; nur wenn VARA auf einem anderen PC läuft
vara_tunnel  = connected       ; all = auch UI-Frames durch den Tunnel
```

Erwartet beim Start: `vara-fm`, `radio: air_baud 350 (kisshub.conf [vara-fm]), txdelay 2700 ms …`,
„VARA tunnel connected …“, „VARA monitor: listening …“. Das Log heißt `kisshub-vara-fm.log`.

**TinyBox / Client:** nur `[radio] interface = kiss` und `[kiss] port = 8101` – **kein**
`[ax25]` nötig. Die Werte (paclen 256, Fenster 4/4, T1 18–90 s, T2 0,3 s, Funkrate,
TXDELAY) kommen vom kisshub; im Log erscheint `radio values from kisshub …`. Stehen noch
alte Einträge (`[kiss] air_baud`, `[ax25] t1_min_sec` …) in der conf, gelten sie weiter und
der Start meldet `config hint: …` – entfernen, damit der kisshub bestimmt.

**Pegel:** Im VARA-Fenster S/N und Konstellation beobachten. Vier enge Punktwolken, S/N
25–30 dB auf kurzer Strecke. Ein deutlich niedrigerer Wert in einer Richtung heißt meist:
TX-Pegel des sendenden Geräts zu niedrig (zeigt sich auch als Frameverlust).

**Was zu erwarten ist** (18.10.2026, kurze Strecke, VHF): VARA FM Narrow über KISS ist
verlustfrei, aber rund halb so schnell wie Direwolf 1200 Bd (22 gegen 40 B/s): VARA sendet
KISS-Verkehr mit ~300–500 bit/s und 2–4 s Aufwand je Burst.

### 3.5a KISS mit modem73 (OFDM, PLANUNG 15)

modem73 (RFnexus, Public Domain) ist ein OFDM-Soundkarten-Modem mit 2400 Hz Bandbreite und
transparentem KISS-TCP: SABM, I, RR gehen unverändert durch – kein Tunnel wie bei VARA. Der
kisshub **startet modem73 selbst** aus dem Abschnitt `[modem73]` (`type = modem73`) der
`kisshub.conf` und beendet
es mit Strg+C wieder.

**Vorher:**
- `modem73.exe` bauen bzw. holen: `tools/modem73/README.md`. Pfad in `exe` im Abschnitt `[modem73]`.
- **Direwolf beenden** – modem73 braucht die Soundkarte für sich.
- **Beide Stationen** brauchen modem73 + kisshub; 1200-Bd-Stationen und Digis hören es nicht.
  Eigene Frequenz verwenden.
- Soundkartennamen: `modem73.exe --list-audio`.

**kisshub.conf** (beide PCs, je mit eigenem Rufzeichen und Geräten):

```ini
[modem73]
type          = modem73
transport     = tcp
host          = 127.0.0.1
port          = 8011
reconnect_sec = 10
settle_sec    = 0.2
send_params   = no
callsign      = OE3ABC          ; ohne SSID - steht in jedem OFDM-Rahmen
exe           = C:\modem73\modem73.exe
modulation    = QAM16
code_rate     = 1/2
frame         = short           ; 254 B je Rahmen in 0,96 s
input_device  = <Name aus --list-audio>
output_device = <Name aus --list-audio>
tx_level      = 60
ptt           = com
com_port      = COM5            ; der Port, der bisher bei Direwolf die PTT schaltet
com_line      = rts
tx_delay_ms   = 300
csma_band     = vhf
csma_burst    = 4
```

Start: `kisshub.bat -p modem73`. Die Startzeilen zeigen modem73 mit Modus, Nutzlast und
Rahmenzeit, die festen Sendezeiten und die AX.25-Empfehlung; danach die Startzeilen von
modem73 selbst (Soundkarte, PTT, Port 8011) und `modem73 ready on 127.0.0.1:8011`. Endet
modem73 von selbst, startet der kisshub es nach `reconnect_sec` neu. Log: `kisshub-modem73.log`.

**Was der kisshub aus dem Modus ableitet** – nichts davon von Hand eintragen:
- Jeder Rahmen kostet seine volle Zeit, egal wie lang er ist (ein RR so viel wie ein I-Frame).
  Sendezeit je Rahmen = Vorlauf (PTT-Verzögerung + TX-Delay, mit Vorlaufton mindestens
  800 ms) + Rahmenzeit; weitere Rahmen derselben Tastung + Rahmenzeit + 200 ms.
- **PACLEN** = Nutzlast − 31 Byte AX.25-Kopf (QAM16 1/2 short: 223). Ein längerer Frame würde
  von modem73 abgeschnitten; der kisshub verwirft ihn mit Warnung (`oversize` im Status).
- Fenster = `csma_burst`, T1 ab 10 s (QAM16 1/2 short), T2 0,5 s.
- `air_baud` / `txdelay_ms` im Abschnitt werden abgewiesen; `paclen` darf PACLEN nur verkleinern.

**TinyBox / Client:** wie immer bei KISS nur `[radio] interface = kiss`, `[kiss] port = 8101`,
`[ax25] version = 2.2` – die Werte kommen vom kisshub.

**Modi** (Nutzlast je Rahmen / Rahmenzeit, aus modem73 2.4.8 berechnet):

| Modus | Nutzlast | Zeit | Hinweis |
|---|---|---|---|
| QPSK 1/2 short | 126 B | 0,96 s | robust, PACLEN 95 |
| QAM16 1/2 short | 254 B | 0,96 s | Standard für FM, PACLEN 223 |
| QAM16 3/4 short | 382 B | 0,96 s | gutes Signal; PACLEN bleibt 256 (Grenze der Stationen) |
| QPSK 1/2 normal | 510 B | 2,60 s | modem73-Standard – für AX.25 ungünstig (RR 2,6 s) |

`lead_tone = no` spart je Tastung rund 0,5 s, andere modem73-Stationen erkennen den belegten
Kanal dann aber erst am Signal selbst.

### 3.6 Connect über Digipeater (Client, CR71)

Im Client ins Connect-Feld die klassische TNC-Syntax: `OE3ABC-1 V OE3XYZ-5` (mehrere Digis mit
Komma oder Leerzeichen, höchstens 8). Unter dem Feld zeigt eine Vorschau den Pfad. Die Liste der
letzten Ziele merkt sich den ganzen Pfad. Via ist nur Digipeating – einen Node connectet man
selbst und verbindet dort mit `C` weiter.

**v2.0-Digis** (nur bei `interface = kiss`): Ältere Hardware-Digis (z. B. ein TM-D700 als Digi)
kennen nur AX.25 v2.0. Über sie scheitern SABME/Modulo 128 und 256-Byte-Frames. Deshalb in
`tinybox.conf` **und** `tbclient.conf`:

```ini
[ax25]
v20_digis       = OE3XYZ-5     ; Verbindungen über diese Digis: SABM, Modulo 8
v20_digi_paclen = 128          ; längster I-Frame über sie
```

Alle anderen Digis gelten als v2.2 (aktuelle Digis laufen meist über Software-TNC), wie bei
Direwolf (`V20`). Bei AGW entscheidet Direwolf selbst.

**v2.0-Stationen** (über kisshub): Gegenstationen, die selbst nur v2.0 können, beantworten SABME
mit DM oder gar nicht – erst nach den SABME-Versuchen folgt SABM. Stehen sie in der `kisshub.conf`,
ruft man sie sofort mit SABM:

```ini
[kisshub]
v20_calls = OE3XTC-6 OE3XTV    ; CALL-* = alle SSIDs, CALL allein = SSID 0
```

TinyBox und Client holen die Liste mit der kisshub-Statusabfrage (wie die Funkwerte, CR70) –
in ihren eigenen conf-Dateien ist nichts einzutragen. Die Startzeilen von kisshub zeigen sie
unter „v2.0 stations“. Wer ohne Eintrag einmal mit v2.0 geantwortet hat, wird bis zum Neustart
ohnehin gleich mit SABM gerufen.

---

### 3.7 Benutzerprofil: Name, Locator, Home-BBS (CR73)

Die TinyBox kennt zu jedem Rufzeichen (alle SSIDs zusammen) Name, Locator und Home-BBS.
Alle Benutzer sehen diese Angaben.

- **Terminal:** Nach dem Login fragt die TinyBox nach den fehlenden Angaben. Enter
  überspringt eine Frage, `/AB` alle. Ist das Profil unvollständig, fragt sie höchstens
  alle 30 Tage wieder. Ändern mit `MYName name`, `MYLoc JN88EP`, `MYHomebbs OE3XYZ` (`-` löscht ein Feld;
  Großbuchstaben = Mindestabkürzung, also `MYN`, `MYL`, `MYH`, CR134), ansehen mit `MYN` (eigenes)
  oder `I call`. Version: `VERsion` (`VER`). Im Chat zeigt `/W` Name und Locator.
  Abschalten der Fragen: `[mailbox] ask_profile = no` in `tinybox.conf`.
- **Client:** Fehlen Name oder Locator, erscheint über dem Chat ein Balken
  „Introduce yourself“ – *Fill in* öffnet das Formular, *Later* fragt in einer Woche wieder.
  Jederzeit unter Settings > *My profile*. Vorschlag für den Locator ist `[station] locator`
  aus `tbclient.conf`. Das Profil geht nur über Funk, wenn es sich geändert hat; eine
  Änderung im Terminal kommt beim nächsten Connect in den Client (die neuere gilt).
- **Sysop-Web-GUI:** Stationen (JLOG) zeigen Name, Locator und Home-BBS.

### 3.7a Client-Login mit Schlüssel (CR93)

Den Client-Modus an der Heimat-BBS gibt es nur nach einem Login mit dem **Schlüssel des
Benutzers** (Ed25519, Signatur – nichts wird verschlüsselt, der Inhalt bleibt lesbar).
Terminal-Benutzer ohne Client sind Gäste (3.7b).

- **Der Schlüssel** entsteht beim ersten Start des Clients: `data/tbclient/identity.key`. **Jedes
  Gerät hat seinen eigenen:** ein zweiter PC – etwa zu Hause statt am
  Box-PC – meldet sich mit seinem Schlüssel an und wartet auf die Freigabe wie ein neuer; die
  anderen Geräte laufen weiter. Höchstens 5 Schlüssel je Rufzeichen. Der Client schickt dabei
  ein **Gerätekennzeichen** (`dev=`, z. B. `3F9A21C0`): ein Hash des Rechnernamens mit dem
  geheimen Schlüssel – der Name selbst geht nie über Funk und lässt sich auch nicht durch
  Probieren herausfinden. Der Client zeigt es im Startblock („Your key … device …“) und in den
  Settings; der Sysop sieht es in `USER` und unter „User management“. Geht ein Gerät verloren: nur
  dessen Schlüssel widerrufen. Den
  **Fingerabdruck** (z. B. `7F3A-91C2-44E0`) zeigt der Client im Startblock („Your key“).
- **Erster Login:** die TinyBox schickt eine Zufallszahl, der Client antwortet mit Signatur und
  öffentlichem Schlüssel. Ein neuer Schlüssel wartet auf den Sysop; der Client zeigt
  in der Mitte eine Willkommens-Karte (CR133): warum die Bestätigung nötig ist, den Code für den
  Sysop, ein Formular für Name/Locator/Home-BBS und den Knopf ins Terminal. Der Sysop bekommt eine
  persönliche Nachricht. Nach der Bestätigung: kurzer Hinweis „… has confirmed your client“.
- **Web-GUI „User management“** (früher „Keys“): vier Karten in zwei Spalten – **Users** (jede Station mit
  Name, Locator, Heimat-BBS, erstem/letztem Connect und Zahl der Connects aus dem JLOG, Ban/Purge; darunter ihre Schlüssel mit Release/Revoke/Delete und
  „✓ LoTW“) und **Banned stations**, darunter **Trusted TinyBoxen** und **LoTW**. **Neue Schlüssel** stehen
  oben in „Users“, gelb markiert („waits for you“, Knopf **Release**); die Seitenleiste zeigt ihre Zahl.
  Ein Klick auf ein Rufzeichen im **JLOG** oder im **Connection log** (Dashboard) öffnet „User management“
  mit diesem Rufzeichen im Suchfeld.
- **User-Log:** jeder Login eines Benutzers wird festgehalten – auch abgewiesene. Ein Klick auf die
  Zeile in „Users“ zeigt unter den Schlüsseln die Tabelle **Logins** (die letzten 200, neueste oben;
  Knopf **CSV** = alle). Ereignisse: `login`, `client login` (mit Schlüssel bzw. Zertifikat),
  `key waiting`, `client login failed` (falsche Signatur, widerrufener Schlüssel, Zertifikat nicht
  angenommen, zu viele Schlüssel), `refused` (gesperrt, belegt, schon über einen anderen Weg
  verbunden) und `logout` (Art des Endes, Dauer). Fehlschläge und Abweisungen sind gelb. Auf der
  Konsole: `USER LOG call [n]`. Das User-Log bleibt wie das Connection log dauerhaft – auch bei
  **Purge**; die Sysop-Konsole selbst wird nicht eingetragen.
- **Freigabe (Sysop-Konsole oder Web-GUI „User management“):** den Fingerabdruck mit dem Benutzer vergleichen – am Telefon, im
  QSO, auf Papier, **nicht** über dieselbe Verbindung –, dann:

  | Befehl | |
  |---|---|
  | `USER` | alle Schlüssel: wartend zuerst, mit Fingerabdruck und Gerät |
  | `USER OK call [fp]` | einen Schlüssel freigeben – der nächste Login dieses Geräts ist im Client-Modus |
  | `USER REVOKE call [fp]` | einen widerrufen (Gerät verloren); die anderen Geräte bleiben |
  | `USER DEL call [fp]` | einen vergessen – sein nächster Login wartet wieder |
  | `USER SHOW call` | alle Schlüssel von call |
  | `USER LOG call [n]` | User-Log: die letzten n (20) Logins von call, auch abgewiesene |

  `fp` = die ersten Zeichen des Fingerabdrucks (z. B. `0C57`); nur nötig, wenn mehrere Schlüssel
  passen – die Box sagt dann, welche es gibt. In der Web-GUI hat jeder Schlüssel eigene Knöpfe.

- **Abgewiesen** wird ein Login mit falscher Signatur, mit einem widerrufenen Schlüssel
  (`revoked`) und ein sechstes Gerät (`too_many_keys`). Eine abgehörte Antwort nützt
  nichts: sie gilt nur für diese Zufallszahl, diese Box und dieses Rufzeichen.
- **An einer anderen TinyBox (Stufe 3):** Nach dem Login an der Heimat-BBS holt der Client einmal
  ein **Zertifikat** (`//CERT?`, 180 Tage gültig, nach 120 Tagen erneuert): die Heimat-BBS bestätigt
  mit ihrem eigenen Schlüssel (`data/box.key`) „dieser Schlüssel gehört OE3ABC“. An einer anderen
  TinyBox schickt der Client das Zertifikat beim Login mit (≈ 165 Byte). Hat deren Sysop der
  Heimat-BBS vertraut, ist der User sofort im Client-Modus (Status `cert` in `USER`); sonst wartet
  der Schlüssel dort wie ein neuer auf `USER OK`. Was der Sysop dort entscheidet, gilt vor dem
  Zertifikat: `USER REVOKE` sperrt auch mit gültigem Zertifikat. Ein an der Heimat-BBS
  widerrufener Schlüssel gilt woanders bis zum Ablauf seines Zertifikats.
- **Einer anderen TinyBox vertrauen** (Sysop-Konsole oder Web-GUI „User management“, Karte „Trusted
  TinyBoxen“): `TRUST` zeigt Mailbox-Ruf, öffentlichen Schlüssel und Fingerabdruck **dieser** Box –
  das gibt man dem anderen Sysop. Der trägt es bei sich ein und vergleicht den Fingerabdruck mit
  dir (Telefon, QSO), umgekehrt genauso:

  | Befehl | |
  |---|---|
  | `TRUST` | Schlüssel dieser Box, vertraute Boxen |
  | `TRUST ADD box key` | den Zertifikaten von `box` (z. B. `OE5XYZ-1`) vertrauen |
  | `TRUST DEL box` | nicht mehr |
- **LoTW (CR113):** Schlüssel, die der User mit seinem LoTW-Zertifikat bestätigt hat, bekommen in `USER` den
  Vermerk „LoTW bis …“, die Box stellt dafür ein Zertifikat mit Stufe `lotw` aus. Dafür braucht die Box die
  ARRL-Zertifikate und das Paket `cryptography`:

  | Befehl | Wirkung |
  |---|---|
  | `LOTW` | vertraute ARRL-Zertifikate, Stand von `lotw_release` |
  | `LOTW ADD datei [passwort]` | die CA-Zertifikate einer `.p12` von TQSL (oder `.pem`/`.der`/`.cer`) vertrauen – Fingerprint mit der eigenen TQSL-Installation vergleichen |
  | `LOTW DEL fingerprint` | nicht mehr |

  `[client] lotw_release = yes` lässt einen neuen LoTW-bestätigten Schlüssel ohne `USER OK` gelten (Vorgabe `no`).
- **Station sperren und entfernen (CR115)** – Konsole, signiert aus dem Client, Web-GUI „User management“:

  | Befehl | Wirkung |
  |---|---|
  | `BAN` | gesperrte Stationen |
  | `BAN call [Grund]` | sperren (alle SSIDs): kein Connect mehr, laufende Sitzungen enden; Daten bleiben |
  | `UNBAN call` | darf wieder |
  | `PURGE call [Grund]` | zeigt, was gelöscht würde; `PURGE call CONFIRM [Grund]` löscht Schlüssel, Profil, Logins, Chatzeilen und Board-Dateien und sperrt. Post, Bulletins und Verbindungsprotokoll bleiben |
- **Signierte Befehle (Stufe 2):** AX.25 prüft keine Absender – jemand könnte einen Frame in eine
  laufende Verbindung einschleusen. Deshalb unterschreibt der Client nach dem Login jeden
  kritischen Befehl einzeln: Post und Bulletins senden (samt Betreff und Text), Post löschen, das
  Profil speichern. Jede Unterschrift gilt nur für diesen Login und nur einmal (laufende Nummer).
  Lesen, Chat und Abgleich ohne Löschen sind nicht signiert. Fehlt die Unterschrift oder stimmt sie
  nicht, weist die Box ab (`sig_missing`, `sig_bad`, `sig_replay`) und schreibt eine Warnung ins Log.
- Im Client-Modus nimmt die Box die **Terminal-Befehle zum Schreiben und Löschen** (`S`, `SP`,
  `SB`, `K`, `KM`, `E`, `MYName`, `MYHomebbs`, `MYLoc`) nicht an: „Not in client mode …“ – das macht der Client,
  signiert. In einer normalen Terminal-Verbindung gilt 3.7b.

- **Client zu Client (CR99):** zwei TBClients prüfen beim Connect gegenseitig ihre Schlüssel
  (je eine Zufallszahl, signiert). Die Karte des anderen zeigt:

  | Anzeige | Bedeutung |
  |---|---|
  | ✓ verified by OE3XYZ-1 | Zertifikat seiner Heimat-BBS – einer Box, der deine Heimat-BBS vertraut (oder sie selbst) |
  | ✓ known key | derselbe Schlüssel wie bei früheren Verbindungen |
  | first contact – key stored | erstes Mal; der Schlüssel wird gemerkt (wie bei SSH) |
  | ⚠ another key than before | ein neues Gerät des anderen – oder jemand verwendet sein Rufzeichen. Fingerabdruck im QSO vergleichen, dann „Accept new key“ |
  | older TBClient | der andere kann das noch nicht: nur Chat |

  Verlauf abgleichen oder löschen, eigene Bilder und Dateien an den anderen gibt es nur bei ✓ oder
  „first contact“. Die vertrauten Boxen holt der Client einmal am Tag von der Heimat-BBS
  (`//TRUST?`).

- **Im TBClient-Chat (Client zu Client) wie im Chatboard (CR107):** 💥 Shoutout, 🏷️ Sticker,
  eine Blase antippen → ↩ Kommentar mit Zitat oder eine Reaktion; Links, `Monospace`, großes
  Einzel-Emoji. Der Alarm (Settings > Mention alert) meldet jede neue Zeile des anderen, wenn das
  Fenster nicht vorne ist. Über Funk: `~^m12 Text` (Kommentar auf die eigene Zeile 12 des
  Schreibers), `~^y7` (auf seine empfangene Zeile 7), `~*m12 :+1` (Reaktion).

- **Dateien im Chatboard (CR86):** 📎 im Board öffnet die Dateiauswahl (bis 64 KB, gepackt höchstens
  `[chat] file_max`, Standard 16 KB auf Funk). Die Datei geht einmal zur TinyBox; im Chat steht eine
  Datei-Blase, die anderen tippen sie an und holen sie von der TinyBox. Programme und Skripte
  (`.exe`, `.bat`, `.ps1`, `.js`, ZIP mit Programmen …) gehen nicht. Der Sysop schaltet Dateien je
  Board ab (`nofile` in `[chat_boards]`) und sieht sie mit `FILES` an der Konsole
  (`FILES DEL <hash>` löscht).

- **Im Chatboard (CR107):** rechts unter den Teilnehmern eine **Karte** (aus den Locatoren der
  Profile), an der eigenen Zeile ein **✓**, sobald die TinyBox sie hat, und am Teilnehmer der Knopf
  **⇄** – eine Direktverbindung zu ihm in einem freien Kanal mit allem, was nur zwischen zwei
  Stationen geht (Ping, Speedtest, Heard there, Schach, QSL). Ist ein TBClient-Partner nicht
  (mehr) verbunden, wird die getippte Zeile zu einer **Mail** an ihn über die eigene TinyBox.

### 3.7b Rollen und Rechte (CR92, PLANUNG 29.7)

Das Rufzeichen einer Terminal-Verbindung ist nicht bewiesen – wer einen Sender hat, kann jedes
Rufzeichen verwenden. Deshalb unterscheidet die TinyBox:

| Recht | Sysop | User (Login mit Schlüssel) | Gast (Terminal) |
|---|---|---|---|
| Post und Bulletins lesen | ✓ | ✓ | ✓ |
| Persönliche Post schreiben | ✓ | ✓ | nur Text (keine Emoji); an eine andere BBS erst nach Freigabe |
| Bulletins schreiben | ✓ | ✓ | ✗ – „Bulletins only with the TinyBox client …“ |
| Bulletins löschen | ✓ | nur eigene | ✗ |
| Warnungen in brocast (`WARN`) | ✓ (Konsole, Web-GUI, Inbox, MQTT) | ✗ | ✗ |

- **Post eines Gastes an eine andere BBS** (`SP call @ BBS`) wird gespeichert und **gehalten**; der
  Gast liest „Mail to another BBS waits until the sysop … releases it“. Der Sysop sieht sie in
  `FWQ` bzw. der Web-GUI (Status H, Notiz „guest mail“) und gibt sie mit `REL n` frei.
- Ein Bulletin an `WARN` von einem User bleibt ein normales Bulletin in der Mailbox; zur
  Warnseite in brocast wird nur, was der Sysop selbst eingibt.
- **Rufzeichen-Prüfung beim Connect** (Funk, AXUDP, Telnet): Präfix mit Buchstabe, Ziffer(n),
  Suffix aus Buchstaben (`OE3GAS`, `4X1AB`, `2E0ABC`). Rubriknamen wie `70CM`, `10M`, `QO100` und
  erfundene Wörter werden abgewiesen. Ein Rufzeichen gleich einer Rubrik bekommt nie Rechte an
  deren Bulletins.
- **Sysop über Funk gibt es nicht per Rufzeichen:** eine Terminal-Verbindung über Funk mit dem
  Sysop-Rufzeichen ist ein Gast (`sysop_via_radio` wird ignoriert). Jede solche Terminal-Sitzung
  steht als Warnung im Log, der Sysop bekommt höchstens alle 6 h eine Nachricht – war er es nicht,
  verwendet jemand sein Rufzeichen. Der eigene Client über Funk löst das nicht aus.
- **Sysop über Funk mit dem Client (CR94):** Sysop-Arbeit geht an der Konsole, in der Web-GUI und
  per Telnet am PC der Box – und über Funk nur mit dem Client: meldet sich der Sysop mit **seinem
  hier freigegebenen Schlüssel** an, zeigt der Client in den Settings die Karte **Sysop console**.
  Jeder Befehl geht einzeln signiert; eingeschleuste oder wiederholte Frames weist die Box ab.

  | über Funk erlaubt | nicht über Funk |
  |---|---|
  | `H`, `INFO`, `WHO`, `STATUS`, `DISC`, `BEACON`, `FWD`, `FWQ`, `HOLD`, `REL`, `SHUTDOWN`, `RESTART`, `RELOAD`, `USER`, `TRUST`, `KILL`, `MOVE`, `COPY`, `FILES`, `BAN`, `UNBAN`, `PURGE`, `GAMES` | `WEB` (Login-Link), `MON`, `LOG`, `UPDATE`, `LOTW`, Mailbox-Befehle als Sysop |

  Jeder Befehl steht als Warnung im Log der Box. Wer nur ein Zertifikat einer anderen Box hat
  (Stufe 3), bekommt die Sysop-Konsole nie.
- **Im Client als Sysop:** Schnellknöpfe in der Sysop-Konsole (Status, Who, Keys, Forward queue,
  Trust, Help). Im Leser einer Nachricht der Knopf **Sysop ▾**: *Delete for everybody* (in der
  TinyBox löschen), bei Bulletins *Move* / *Copy* in eine andere Rubrik. Danach gleicht der Client
  ab. Ein Bulletin, das der Sysop im Client schreibt, gilt als vom Sysop (an `WARN` → Warnseite).
- **Bulletins verschieben und kopieren (CR21):** Konsole `MOVE n[,n] RUBRIK`, `COPY n[,n] RUBRIK`,
  `KILL n[,n]`; Sysop-Web-GUI: Knopf „Move / copy“ im Leser. Verschieben behält Text, Absender,
  Datum und BID, das Bulletin bekommt eine **neue Nummer** (so sehen es alle Clients); Kopieren
  bekommt eine eigene BID und vorne „(copied from ALL #12)“. Ziel nur eine angenommene Rubrik;
  wirkt nur lokal, nichts wird erneut weitergeleitet.
- Forward-Partner bleiben wie bisher (eigene Anmeldung im Forwarding).

### 3.8 AXUDP: Client und TinyBox am selben PC (PLANUNG 25)

Ein Funkgerät, TinyBox und Client am selben PC: Die TinyBox bekommt neben dem Funk einen
AXUDP-Port. Der Client erreicht die eigene Box darüber, alle anderen Stationen über Funk.

```ini
[axudp]                        ; tinybox.conf
enabled = yes
listen  = 127.0.0.1
port    = 10093
peers   = OE3ABC 127.0.0.1:10094   ; Rufzeichen des Clients und sein UDP-Port
```

- Über AXUDP läuft das eigene AX.25 der TinyBox (auch wenn der Funk über Direwolf/AGW
  geht): Fenster 32, PACLEN 256, T1 3 s – keine Sendezeit. Login, Chat, Mail-Sync, Bilder
  und Kompression wie über Funk; UI-Frames (Chat-Ereignisse, Bake) nur über Funk.
- Angenommen wird nur, was von der IP einer Gegenstelle **und** mit deren Rufzeichen kommt;
  alles andere wird still verworfen. Vorerst nur Loopback. Sysop-Rechte nur für das
  Sysop-Rufzeichen von Loopback (wie Telnet).
- Dieselbe Station nur einmal: über Funk **oder** AXUDP.
- `STATUS` (Konsole) zeigt eine Zeile `AXUDP:` mit Gegenstellen, Verbindungen, Zählern und
  verworfenen Paketen. Log-Komponente `axudp` (`[logging] debug = axudp`).
- **Client** (ab 2026.10.26.2): in `tbclient.conf`

  ```ini
  [tinybox]
  call       = OE3ABC-1
  axudp      = 127.0.0.1:10093   ; die TinyBox ([axudp] port)
  axudp_port = 10094             ; eigener UDP-Port = Eintrag in den peers der TinyBox
  ```

  Ein Connect zur Heim-TinyBox (ohne Digi) läuft dann über AXUDP, jeder andere über Funk
  (`[radio] interface = agw` an denselben Direwolf oder `kiss`). Über AXUDP: voller
  Client-Modus mit Bildern und Kompression, Mail-Sync ohne Funkpausen, Chat ohne UI-Frames;
  der Kanal-Chip zeigt „AXUDP“, das Logbuch `via axudp`. Mit Digi-Pfad geht auch die
  Heim-TinyBox über Funk. Mit `interface = telnet` ist `axudp` nicht erlaubt.
- **Langsamer Weg** (z. B. der simulierte 1200-Bd-Kanal des Testbeds, PLANUNG 27.2): die
  AX.25-Werte über AXUDP lassen sich einstellen, mit `air_baud` rechnet das AX.25 mit
  Sendezeit (Halbduplex, T1 erst nach dem eigenen Senden, gehörte Frames halten T1 an,
  T2 1,5 s). Ohne diese Einträge bleibt alles wie oben.

  ```ini
  [axudp]                          ; tinybox.conf
  paclen = 256
  maxframe_ext = 4
  t1_sec = 6
  air_baud = 1200
  txdelay_ms = 300

  [tinybox]                        ; tbclient.conf (ab 2026.10.29)
  axudp_paclen = 256
  axudp_maxframe = 4
  axudp_t1_sec = 6
  axudp_air_baud = 1200
  axudp_txdelay_ms = 300
  ```

### 3.9 APRS-Nachrichten und APRS On The Air (Client, CR148)

Der Client sendet und empfängt APRS-Nachrichten wie ein APRS-Funkgerät: mit Nummer, Bestätigung
(ack) und Wiederholung nach 30, 60 und 120 s. Nachrichten an das eigene Rufzeichen (auch über ein
iGate aus dem Internet) bestätigt er von selbst und zeigt sie unter *Station › APRS › Messages*.
Der Reiter *APRS OTA* zeigt nur das Gespräch mit dem OTA-Bot; „Reply“ öffnet dort das Gespräch mit
dem Host unter *Messages*.

**APRS On The Air** (https://aprsota.org/): Ein Spiel mit Aktivierern („Host“) und Jägern
(„Chase“). Ein Bot namens `OTA` im APRS-Internet vermittelt; alles geht als APRS-Nachricht an ihn.

1. **Ping** – testet den Weg. „heard on RF … via iGate …“: Ein Digi und ein sendendes iGate sind
   in Reichweite, die Antworten des Bots erreichen den Client.
2. **Refresh ops (CQ)** – listet die Hosts, die gerade on the air sind.
3. **Chase** (in der Liste oder mit Rufzeichen) – schickt `CHASE <call> <Gruß>`. Fordert der Bot
   die Position an, sendet der Client **einmal** eine Positionsbake. „Now chasing …“ zeigt den
   Link zum Op; das QSL des Hosts kommt als „DE … QSL …“. Mehrere Jagden laufen gleichzeitig,
   jede mit eigenem Stand; Hosts mit QSL stehen unter „Worked“. Das QSL schickt jeder Host von
   Hand – bis dahin heißt es warten.
4. **Host** – eigenen Op starten (Beschreibung, z. B. POTA-Referenz); danach **Chasers**,
   **QSL**, **Stay +30 min**, **Done**. Weitere Befehle (TIME, PLAN …) im Textfeld.

```ini
[aprs]                         ; tbclient.conf
messages = yes                 ; Nachrichten empfangen, bestätigen, senden
path     = WIDE2-1             ; Pfad für Nachrichten und Positionsbake (Feststation)
; lat = 48.5641 / lon = 16.0789  ; Position; sonst die Mitte des Locators
; symbol = /-                  ; APRS-Symbol (Haus)
```

- **Positionsbake nur auf Anforderung:** nach dem eigenen Host oder Chase, wenn der Bot innerhalb
  von 5 Minuten danach fragt, oder mit „Send position now“. Nie im Takt.
- **Gefälschte Nachrichten:** Eine Nachricht „von OTA“ kann jeder ins APRS-IS schreiben. Sie löst
  nie von sich aus eine Aussendung aus; Links zeigt der Client nur zu aprsota.org.
- **Befehlsgrenzen des Bots** sind eingebaut (z. B. CQ einmal in 3 Minuten).
- **Gerätekennung:** Der Client sendet mit dem Ziel `APZTBC` (Bereich für Experimentelles).
- QSOs über den Bot zählen laut aprsota.org voraussichtlich nicht für POTA oder SOTA (Digipeater).
- **Nach einem Neustart** ist der Stand wieder da (`data/tbclient/ota.json`): Verlauf, Jagden,
  „Worked“. Unbestätigte Nachrichten jünger als 5 Minuten gehen weiter, ältere stehen als
  „no ack (restart)“ im Verlauf. Die automatische Bake ist nach einem Neustart nie scharf.
- **Reply** (bei „Worked“ und bei Nachrichten anderer Stationen): eine direkte APRS-Nachricht an
  das Rufzeichen, z. B. ein Gruß nach dem QSL. Unter dem Feld steht, was gesendet wurde; ob
  sie ankommt, zeigt das Ack (acked ✓✓). APRS kennt nur ASCII: Umlaute schreibt der Client um
  (für → fuer, ß → ss), höchstens 67 Zeichen.
- **Chase again** bei gearbeiteten Hosts: im selben Op bringt ein zweites QSO keine neuen Punkte.

**Callbook (CR150):** Vorname und QTH neben den Rufzeichen (OTA, Kopfzeile des Kanals) und im
ADIF-Export (`NAME`, `QTH`, `GRIDSQUARE`):

```ini
[callbook]                     ; tbclient.conf
service = hamqth               ; hamqth (kostenlos) | qrz (XML-Abo) | leer = aus
api_key = hqk_...              ; HamQTH: Settings › Apps and API keys (empfohlen)
; user = OE3GAS / password = ...   ; HamQTH ohne API-Schlüssel, oder QRZ
```

Gespeichert werden nur Name, QTH, Locator und Land (`data/tbclient/callbook.json`, 30 Tage).
Schlüssel und Passwort bleiben auf diesem PC und gehen nur per HTTPS an den Dienst.


### 3.10 APRS-Programm (Client, CR152)

*Station › APRS* bündelt alles Interaktive an APRS. Nichts davon sendet von selbst – jede Aussendung
ist ein Knopfdruck (einzige Ausnahme: ein eigenes Bulletin, das du mit Ende startest).

| Reiter | Was |
|---|---|
| Messages | Unterhaltungen je Station; Ungelesen-Zähler, BK-Ton/Popup wie „Mention alert“. Chips **APRSP/APRSS/APRSD/APRSL** fragen die Station nach Position, Status, direkt bzw. lokal gehörten Stationen – die Antwort erscheint als Karte. |
| Stations | Zuletzt gehörte Stationen: ✉ nimmt Nachrichten an, Weg, Entfernung, Status, Gerät, Name (Callbook). „Message“ und „Query…“ je Zeile. |
| Bulletins | Tafel der gehörten Bulletins (BLN0-9 allgemein, BLNA-Z Ankündigung, BLN+Zeile+Gruppe, z. B. `BLN4WX`). Eigenes Bulletin: Zeile (`0`…`9` oder `1WX`), Text, Dauer 1/2/4 h – gesendet nach 0, 1, 3, 7, 15, 30 min, dann alle 30 min bis zum Ende oder **Stop**. |
| Groups | ANSRVR-Gruppen: **Join** (`J`, 12 h), **Renew** / **Renew all** (`K`, verlängert still), **Members** (`? <Gruppe>`), **Leave** (`U`), `CQ <Gruppe> Text` an alle Mitglieder, **My groups** (`L`), **Descriptions** (`D`). Die Liste aller Gruppen (`?`) ist am Server abgeschaltet. Antworten von ANSRVR stehen unter *Messages* und zusätzlich hier: Gruppenliste aus `D` (mit Filter und Join), Mitgliederzahlen, „member of …“ aus `L`, die letzten Antworten. |
| Services | MPAD (Wetter, METAR, Satelliten, Relais, DAPNET), EMAIL-2, WHO-IS, SMSGTE (Anmeldung nötig), WXBOT (USA-lastig), WLNK-1 (Winlink-Konto) – mit Vorlagen und Ping. Welche Dienste laufen: services.aprslive.com |
| My station | Position jetzt (mit QRV-Frequenz, z. B. `145.500` → `145.500MHz` im Kommentar), Status, Objekte setzen/erneut senden/löschen. |
| APRS OTA | siehe 3.9 |

Die Antworten der Dienste kommen über ein sendendes iGate – ohne eines in Reichweite gibt es keine
Antwort. Queries anderer Stationen an dich beantwortet der Client nicht.

### 3.11 Packet terminal (Client, CR153)

*Station › Packet terminal* öffnet einen freien Kanal mit dem Connect-Feld (letzte Ziele, Digi-Pfad
`OE3XNR-1 V OE3XWJ-10`). Jede Station, die keine TinyBox ist – Knoten, Mailbox, Digi –, läuft als
reines Terminal. Die Leiste darüber hat **Schnellbefehle** (Standard `MH, L, B, I, ?, NODES`,
„Edit…“ ändert sie, im Browser gespeichert) und **Save transcript** (die Zeilen des Kanals als
Textdatei).

## 4. Verbindungsqualität messen (kisshub, CR67)

Der kisshub wertet jede AX.25-Verbindung, die durch ihn läuft, passiv aus – für jeden TNC gleich,
so lassen sich Modems vergleichen.

**Konsole des kisshub:**

| Befehl | zeigt |
|---|---|
| `L` / `LINKS` | laufende und letzte Verbindungen: Wiederholungen, REJ/SREJ, Polls, Quittungszeit, Antwortabstand, Rate, S/N |
| `V` / `VARA` | VARA-Befehlsport: Bursts (Dauer, Wartezeit), gemessener Aufwand + Rate, BUSY-Anteil, S/N |
| `STATIONS` | gehörte Stationen mit Frames und S/N |
| `LOG MARK text` | Marke ins Log (vor jedem Testschritt) |
| `LOG TRACE` | jedes Byte zum/vom TNC |
| `S` | Kurzstatus TNC, Warteschlange, Clients |
| `I` / `INFO` | den Startblock noch einmal: Profil, Ports, Funkwerte, AX.25-Empfehlung, Log-Dateien – mit den aktuellen Werten (z. B. nach `TXDELAY` in der Konsole) |

Der Startblock (und `I`) ist auf 80 Spalten umbrochen. Unter **Radio values as defined in
conf-file** stehen die Werte aus dem TNC-Abschnitt ohne Quellenangabe; nur ein Wert von
anderswo nennt seine Herkunft, z. B. `(direwolf.conf)`, `(modem73 BPSK 1/2 short)` oder
`(console)`. Lange Pfade werden nicht getrennt.

**Links-Datei** (`[log] links_file`): je beendeter Verbindung eine JSON-Zeile mit TNC-Profil,
Einstellungen, VARA-Messwerten, Tunnel-Zählern und allen Kennzahlen. Für einen Vergleich je Lauf
einen eigenen Dateinamen setzen, auf **beiden** Stationen.

**Kennzahlen lesen:**

| Kennzahl | bedeutet | Hinweis auf |
|---|---|---|
| Wiederholungen (`retrans`) | I-Frame nochmals gesendet | Verluste auf dem Weg zur Gegenstelle |
| Polls | S-Frame mit P=1 ≈ T1 abgelaufen | T1 zu kurz oder Frame verloren |
| Quittungszeit (`ack`) | I-Frame bis zur Quittung | Laufzeit über das Modem (+ T2 der Gegenstelle) |
| Antwortabstand (`answers after`) | Frame der Gegenstelle nach dem eigenen | ein „Hin und Her“ |
| Vergleich gesendet ↔ angekommen | Frames bei A gesendet, bei B empfangen | Verluste je Richtung (beide Logs nötig) |
| S/N (VARA) | dem empfangenen Frame zugeordnet, Bezug 2500 Hz | Pegel/Hub, Reserve |

Statusabfrage für Programme: `GET http://127.0.0.1:8102/status` (Blöcke `tnc`, `radio`,
`queue`, `quality`, `vara`). `radio` enthält Profil, `air_baud`, `txdelay_ms`, `max_lead_ms`,
die AX.25-Empfehlung (`ax25`) und je Wert die Herkunft (`source`).

---

## 5. Fehlersuche

| Meldung / Beobachtung | Ursache | Abhilfe |
|---|---|---|
| kisshub-Startzeile zeigt alte Version oder `generic` statt `vara-fm` | kein `git pull` bzw. falsches Profil | `git pull`, Profil in der kisshub-conf |
| VARA: „Wrong KISS frame“ | Verbindungs-Frames als Typ 0 an VARA | Profil `vara-fm` (Tunnel) auf **beiden** Seiten |
| kisshub: „type-2 data that is not ours … ignored“ | Gegenseite sendet Bündel/Format, das diese Version nicht kennt | gleiche kisshub-Version auf beiden Stationen |
| VARA: „Soundcard … missing in action“ | Audio-Gerät nicht gefunden | Settings → Soundcard neu wählen, VARA neu starten |
| Viele Polls, Quittungen über T1 | T1 zu kurz für das Modem | Log: fehlt `radio values from kisshub`? kisshub ≥ 2026.10.18.7 und alte `[kiss]`/`[ax25]`-Werte entfernen |
| Start meldet `config hint: … overrides …` | alter Schlüssel in der conf überschreibt den Besitzer | Schlüssel entfernen (Tabelle 2.8), außer die Überschreibung ist gewollt |
| `[agw] direwolf_conf: direwolf.conf not readable` | Pfad falsch | Ordner oder Datei angeben, z. B. `C:\direwolf` |
| `[kiss] txdelay_ms … must be between 0 and 2550` | alte TinyBox | `git pull` (Grenze jetzt 10 000 ms) |
| Mail bleibt im Postausgang trotz Aussendung | alter Client (vor 2026.10.18) | `git pull`; CR68/CR69 |
| `not reachable … 8100` | VARA nicht gestartet oder KISS-Interface aus | VARA starten, Häkchen „KISS interface“ |
| PTT bleibt gedrückt | bekannter VARA-Fehler mit KISS + Befehlsport | kisshub mit Strg+C beenden, `vara_monitor = no` im Abschnitt `[vara-fm]` |
| kisshub: `no answer from the TNC … TM-D710: press the TNC key …` | TNC im APRS-Modus, falscher COM-Port oder falsche Baudrate | TNC-Taste bis PACKET, `device` im Abschnitt `[tm-d710]`, COM-Geschwindigkeit im Menü |
| kisshub: `kisshub.conf is in the old format …` | conf noch mit `[tnc]`, `[kiss]`, `[ax25]`, `[vara]` oder `[x.profil]` | auf einen Abschnitt je TNC umstellen (2.4, Tabelle „Umstellung“) |
| kisshub: `[<name>] missing: …` | Pflichtwerte fehlen im TNC-Abschnitt | genannte Schlüssel aus `kisshub.conf.example` übernehmen |
| kisshub: `-p <name>: no section [<name>]` | Abschnitt fehlt oder Tippfehler | `kisshub -l` zeigt die vorhandenen Abschnitte |
| kisshub: `[<name>] device: the serial port …` | serieller TNC ohne `device` | `device = COMx` im Abschnitt |
| Connect über einen älteren Digi kommt nicht zustande oder hängt bei langen Texten | Digi kann nur v2.0 bzw. verwirft 256-Byte-Frames | `[ax25] v20_digis` und `v20_digi_paclen = 128` (3.6) |
| GeoSphere: Zertifikatsfehler (`CERTIFICATE_VERIFY_FAILED`) | Stammzertifikate fehlen unter Windows (TLS-Prüfung seit 20.10.2026 ein) | `geosphere_aufgaben_einrichten.bat` erneut oder `py -3 -m pip install truststore` |

---

## 6. TinyBox im Betrieb

### 6.1 Starten und beenden

Am bequemsten über die Steuerkonsole (`TinyBox-Start.bat`, `INSTALL.md`). Allein:
`tinybox.bat` (Windows) bzw. `tinybox.sh` (Linux) oder

```
cd /d C:\Tinybox                 (Linux: cd ~/Tinybox)
py -3 -m tinybox -c tinybox.conf  (Linux: python3 -m tinybox -c tinybox.conf)
```

Beenden mit `SHUTDOWN` (verbundene Stationen werden 60 s vorher gewarnt), sofort mit
`SHUTDOWN NOW` oder Strg+C. Die Daten liegen unter `data\`. Mit Direwolf zeigt das Log nach
dem Start `connected to Direwolf AGW 127.0.0.1:8000` und `mailbox call … registered with
Direwolf`; die Reihenfolge des Starts ist nicht kritisch, die TinyBox verbindet sich alle
`reconnect_sec` Sekunden neu, auch nach einem Neustart von Direwolf.

### 6.2 Ohne Funk testen (Telnet)

Windows mit PuTTY: Host `127.0.0.1`, Port `6300`, Connection type **Telnet**. Linux:
`telnet 127.0.0.1 6300`. Als Rufzeichen z. B. `OE1ABC` eingeben; mit dem Sysop-Rufzeichen aus
`tinybox.conf` hat man von hier aus Sysop-Rechte. Abschalten: `[telnet] enabled = no`.

### 6.3 Sysop-Web-GUI

Beim Start zeigt das TinyBox-Fenster die Adresse (`http://127.0.0.1:8080/`); die Steuerkonsole
öffnet sie mit `w`, Konsolenbefehl `WEB` zeigt sie erneut. Erreichbar nur am eigenen Rechner
(`[web]`, nur Loopback).

**Token-Anmeldung (optional):** Standard ist `[web] token_login = no` – die Web-GUI öffnet sich
ohne Anmeldung; Host-Prüfung, Session-Cookie und CSRF-Schutz bleiben. Mit `token_login = yes`
geht es nur mit dem geheimen Token: das Fenster zeigt dann den Login-Link
(`http://127.0.0.1:8080/login?token=...`), `WEB` ebenso. Der Token liegt in `data\web.token` und
bleibt über Neustarts gleich; neuer Token: Datei löschen und neu starten. Sinnvoll, wenn mehrere
Personen am Rechner angemeldet sind. Die Seitenleiste: Dashboard
(Verbindungen, Connection log, JLOG, Live-Monitor), Messages, Rubriken, Monitor,
„User management“ (3.7a, mit User-Log) und Settings; oben die Knöpfe **Reload** (wie `RELOAD`), **Restart**
und **Shutdown**.

### 6.4 Sysop-Konsole

Eingaben im TinyBox-Fenster – also nur, wenn die TinyBox allein läuft (`tinybox.bat`); unter
der Steuerkonsole gibt es kein Eingabefenster, dort die Web-GUI. Über Funk geht ein Teil der
Befehle im TBClient mit freigegebenem Sysop-Schlüssel, jeder einzeln signiert (3.7b). Per Telnet
mit dem Sysop-Rufzeichen gibt es die Mailbox-Befehle mit Sysop-Rechten, nicht diese
Konsolenbefehle. Im Fenster gelten alle Mailbox-Befehle mit Sysop-Rechten (`L`, `R n`, `K n`,
`E n …`, `S call`, `SB ALL` …), dazu:

| Befehl | Wirkung |
|---|---|
| `H` | Hilfe mit allen Befehlen |
| `INFO` | Startblock: Version, Rufzeichen, Funkwerte, Adapter, Log, Web-GUI (`I` bleibt der Profil-Befehl der Mailbox) |
| `W` | wer ist verbunden, wer in welchem Chat-Board |
| `STATUS` | Funk-/AGW-/KISS-Verbindung, AXUDP, Benutzer, Nachrichten, Release-Hinweis |
| `MON [ON\|OFF]` | laufende Sitzungen mitlesen |
| `LOG …` | Log-Datei, Debug je Komponente, Marke, Paket zum Weitergeben (6.8) |
| `DISC call` | Benutzer trennen (ohne SSID: alle SSIDs) |
| `BEACON` | Bake jetzt senden (`[beacon]`) |
| `WEB` | Login-Link der Web-GUI |
| `UPDATE`, `UPDATE NEWS` | jetzt bei GitHub nach einem neuen Release fragen; TBNEWS-Bulletin dazu senden (2.9) |
| `FWD [call]`, `FWQ`, `HOLD n`, `REL n` | Forwarding jetzt (alle Partner oder einer), Warteschlange und Partnerstatus, Nachricht halten / freigeben |
| `KILL n[,n]`, `MOVE n[,n] RUB`, `COPY n[,n] RUB` | löschen, Bulletins verschieben / kopieren (3.7b) |
| `FILES [DEL hash]` | Dateien in den Chat-Boards |
| `USER …`, `TRUST …`, `LOTW …` | Schlüssel der Benutzer, vertraute TinyBoxen, LoTW-Zertifikate (3.7a) |
| `BAN [call]`, `UNBAN call`, `PURGE call [CONFIRM]` | Stationen sperren, wieder zulassen, entfernen (3.7a) |
| `GAMES`, `GAMES CLEAR <spiel\|ALL> [call] [CONFIRM]` | Spielstände ansehen bzw. löschen (6.7) |
| `SHUTDOWN [s\|NOW\|CANCEL]` | in s Sekunden beenden (Standard 60); alle Stationen bekommen sofort eine Systemnachricht, Erinnerung bei 30 und 10 s; ohne Verbindungen sofort |
| `RESTART [s\|NOW\|CANCEL]` | neu starten, z. B. nach einem `git pull`; prüft vorher die `tinybox.conf` – bei einem Fehler kein Neustart. Unter der Steuerkonsole, `tinybox.bat` und `tinybox.sh` startet die TinyBox sofort wieder |
| `RELOAD` | `tinybox.conf` neu einlesen, **ohne** jemanden zu trennen: übernimmt, was im Betrieb geht (Mailbox-Werte, Bake, Log-Level, Rubriken, Chat-Boards und MOTD, brocast, Forward-Partner …) und listet, was einen `RESTART` braucht (Rufzeichen, Funk, Ports, Adapter, gelöschte Boards) |

Nachricht beenden mit `/EX`. Log-Meldungen und Monitor erscheinen zwischen den Eingaben.

### 6.5 Chat-Boards

Im Terminal wechselt `C` in den Chat: `C` zeigt die Boards, `C TREFF` oder `C 1` betritt eines.
Jede Zeile ist Chat-Text, Befehle beginnen mit `/`: `/Q` (oder `/EX`, `^Z`) zurück zur
Mailbox, `/W` wer ist da (mit Name und Locator), `/L` Boards, `/J board` wechseln, `/H n`
Verlauf, `/H` Hilfe. Der TBClient zeigt die Boards als Chat mit Karte, Bildern, Dateien und
Spielen.

Die Boards legt der Sysop unter `[chat_boards]` fest (`NAME = Aufbewahrung Beschreibung`):

```
[chat_boards]
TREFF = 7d    General meeting point
DX    = 24h   DX spots and news
RUNDE = live  Live round, nothing is stored
```

`live` = nichts wird gespeichert; `12h`/`7d` = Verlauf so lange aufbewahren (höchstens
`history_lines` Zeilen je Abruf, `[chat]`); `nofile` sperrt Dateien in diesem Board. Im Chat
gilt kein Idle-Timeout. Neue und geänderte Boards übernimmt `RELOAD`, gelöschte erst `RESTART`.
Begrüßungstexte je Board: `[chat_motd]`.

### 6.6 DX-Zusammenfassung (dxfeed)

dxfeed sammelt die Spots eines DX-Clusters und legt Bulletins an **DX** in den Eingangsordner
(1.3), keine Live-Spots über Funk:

- alle 3 Stunden die letzten 24 Stunden als „DX-Zusammenfassung“ (Stationen nach Relevanz A/B/C
  aus Club Log Most Wanted und Spotterzahl) und „DX-Bandaktivitaet“ – gleitend, sie ersetzen sich;
- alle 10 Minuten `dxfeed live`: „DX jetzt“ (letzte 2 Stunden), „Bänder jetzt“ (letzte Stunde
  nach Kontinent), „Neu auf dem Band“ (seltenes DX), je als eigenes Bulletin, das nach 1½–2
  Stunden ausläuft (`[live]` in `dxfeed.conf`).

Alle tragen eine brocast-Seite `dxsum`, die der Listener als Band/Mode-Raster bzw. Heatmap zeigt.

1. `dxfeed.conf.example` nach `dxfeed.conf` kopieren, bei `[cluster] login` das Rufzeichen
   eintragen. Steht in der `tinybox.conf` ein Abschnitt `[rubrics]`, dort `DX` annehmen.
2. Den Sammler dauernd laufen lassen: Steuerkonsole mit `dxfeed = yes` in der `tbstart.conf`
   oder `dxfeed_dauerbetrieb.bat`. Die Ländertabelle `cty.dat` holt er selbst.
3. Einmal `dxfeed_aufgabe_einrichten.bat` ausführen: legt beide Aufgaben in der Aufgabenplanung
   an (Ordner *TinyBox*); bei schon eingerichteten Aufgaben einfach nochmals ausführen.

Prüfen: `dxfeed status` (auch Most-Wanted- und DXCC-Liste), `dxfeed live` und `dxfeed digest`
(zeigen nur an), `dxfeed show`; Most-Wanted-Liste sofort holen: `dxfeed mw-update`. Meldungen in
`logs\dxfeed.log`. Unter Linux übernehmen `deploy/systemd/dxfeed.service` und
`dxfeed-digest.timer` den Ablauf.

### 6.7 Spiele

Die Spiele sind für den TBClient gemacht (Karte „Spiele“ links); im Terminal gibt es nur
einfache Befehle im Chat-Board (`/PR …`, `/TOP`).

| Spiel | gegen | wo |
|---|---|---|
| **Prefix raten** | die TinyBox, mehrere Spieler | im Chat-Board: die Box nennt ein Rufzeichen, die Spieler tippen die DXCC-Entität; Stufen und IARU-Regionen wählbar |
| **CQ Contest** | einen anderen TBClient oder die TinyBox | Schiffe versenken mit Contest-Stationen |
| **Schach** | einen anderen TBClient | Client zu Client |

Die Ergebnisse von Schach und CQ Contest melden beide Clients signiert an ihre TinyBox; gezählt
wird, wenn beide passend melden. Daraus entstehen Bestenlisten (im TBClient, im Chat-Board
`/TOP [spiel]`).
Der Sysop sieht die Spielstände mit `GAMES` und löscht sie mit
`GAMES CLEAR <prefix|contest|chess|ALL> [call]` (zeigt zuerst, was gelöscht würde; dann mit
`CONFIRM`). Die Fuchsjagd (ARDF, `fuchsjagd/`) ist noch ein eigenständiger Prototyp im Browser.

### 6.8 Log-Datei

`[logging] log_dir` (z. B. `logs`) schaltet die Log-Datei ein: eine Datei pro Tag
(`tinybox-<Datum>.log`), ältere als `keep_days` (Standard 14) werden gelöscht. Jede Zeile ein
Ereignis mit Zeit, Level, Komponente, `#Session` und Rufzeichen. An der Konsole: `LOG` (Stand),
`LOG DEBUG agw` (Debug für eine Komponente, ohne Neustart), `LOG OFF [agw]`, `LOG MARK Text`,
`LOG BUNDLE` (Log, Version und Konfiguration ohne Token in einer Datei; ohne laufende TinyBox:
`py -3 -m tinybox --debugbundle`). Alles Weitere: `logging_manual.md`.
