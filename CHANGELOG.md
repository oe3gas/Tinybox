# Changelog

## Unveröffentlicht

- **Client: APRS OTA – Ops-Liste in Teilen** (CR158, Client 2026.12.20.5): kommt die Antwort auf CQ
  als `(1/2) …` und `(2/2) …`, wird sie jetzt erkannt und zusammengesetzt.
- **Client: APRS-Reiter deutlicher** (CR157, Client 2026.12.20.4): Reiter mit Kontur, der aktive
  hervorgehoben, die anderen gedämpft; am Handy in einer Zeile zum Wischen.
- **Client: ANSRVR-Antworten im Reiter Groups** (CR156, Client 2026.12.20.3): Gruppenliste aus `D`
  (Mitglieder, Beschreibung, Besitzer, Filter, Join), Mitgliederzahlen, „meine Gruppen“ aus `L`,
  Beitrittsbestätigung und die letzten Antworten; unter *Messages* bleibt alles wie bisher.
- **Client: APRS OTA nur mit dem Bot** (CR155, Client 2026.12.20.2): der Reiter zeigt keine anderen
  APRS-Nachrichten mehr; „Reply“ öffnet das Gespräch mit dem Host unter *Messages*.
- **Client: APRS-Gruppen** (CR154, Client 2026.12.20): ANSRVR-Befehle richtiggestellt – „Renew“ und
  „Renew all“ verlängern still mit `K`, „Members“ fragt `? <Gruppe>`, „Descriptions“ sendet `D`;
  „All groups (?)“ entfällt (am Server abgeschaltet), das bisherige „Describe“ hätte eine
  Beschreibung gesetzt.
- **Client: APRS-Programm** (CR152, Client 2026.12.19.10): *Station › APRS* mit Reitern – Nachrichten
  je Station (Ungelesen, BK-Ton/Popup wie bei Erwähnungen, Queries ?APRSP/S/D/L mit Antwortkarte),
  Stationsliste (nimmt Nachrichten an, Weg, Entfernung, Status, Callbook-Name), Bulletin-Tafel
  (BLN0-9, BLNA-Z, BLN+Gruppe) und eigene Bulletins mit abklingender Wiederholung und Ende,
  ANSRVR-Gruppen (J/U/CQ/K/L/D), Dienst-Karten (MPAD, EMAIL-2, WHO-IS, SMSGTE, WXBOT, WLNK-1),
  „My station“ (Position mit QRV-Frequenz, Status, Objekte setzen/löschen) und APRS OTA als Reiter.
  Nichts sendet von selbst; Stand in `data/tbclient/aprs.json`.
- **Client: Packet terminal** (CR153): eigener Menüpunkt für Verbindungen zu beliebigen Stationen,
  Schnellbefehle (frei belegbar) und Mitschrift als Textdatei.
- **Client: APRS OTA – Chips und Rückmeldung** (CR151, Client 2026.12.19.9): „Reply“ und „op“ als
  Chips; unter jedem Eingabefeld steht, was gesendet wurde („sent to … – waiting for the ack“) oder
  warum nicht. Umlaute werden für APRS umgeschrieben (für → fuer, ß → ss) statt die Nachricht
  abzulehnen; der Fehler stand bisher nur oben und blieb unbemerkt.
- **Client: APRS OTA – Stand, Reply, Callbook** (CR150, Client 2026.12.19.8): Verlauf, Jagden,
  „Worked“ und offene Acks in `data/tbclient/ota.json` – nach einem Neustart wieder da (Hinweis
  oben; junge unbestätigte Nachrichten gehen weiter, ältere „no ack (restart)“, keine automatische
  Bake). „Worked“ ist eine eigene Liste, eine neue Jagd ändert sie nicht; „Chase again“.
  „Reply“ schickt eine direkte APRS-Nachricht an Host oder Station. Neues `[callbook]`
  (HamQTH-API-Schlüssel oder QRZ-XML): Vorname und QTH neben den Rufzeichen, `NAME`/`QTH`/
  `GRIDSQUARE` im ADIF-Export; gespeichert werden nur Name, QTH, Locator, Land.
- **Client: APRS OTA – mehrere Jagden gleichzeitig** (CR149, Client 2026.12.19.7): je Host ein Stand,
  QSL und „Now chasing“ nach dem Rufzeichen zugeordnet (vorher landete das QSL eines früheren
  Hosts in der aktuellen Jagd), Liste „Worked“, „Send position now“ jederzeit.
- **Client: APRS-Nachrichten und APRS On The Air** (CR148, Client 2026.12.19.6): Nachrichten mit
  Nummer, Ack und Wiederholung (`prcore/aprsmsg.py`), Nachrichten an das eigene Rufzeichen werden
  bestätigt und angezeigt. Neue Ansicht *Station › APRS OTA* für aprsota.org: Ping, aktive Ops,
  Chase mit automatischer Positionsbake (nur nach eigenem Chase/Host), eigener Op, Verlauf.
  Neuer Abschnitt `[aprs]` in `tbclient.conf`. Lense erkennt den OTA-Bot. MANUAL 3.9.
- Test `test_tbclient` an den Reiter-Titel „TinyBox Client“ (CR146) angepasst.
- **Client: APRS-Grafik – Pfeilspitzen passend zur Linienstärke** (CR147, Client 2026.12.19.5).
- **Client: Titel im Browser-Reiter „TinyBox Client“** (CR146, Client 2026.12.19.4); davor wie bisher
  „(n)“ = ungelesene Mails.
- **APRS-Statistik: „Airtime improvement“ statt „Sins“** (CR145, Client 2026.12.19.3): Hinweise statt
  Anklage. Genannt wird nur, wer ≥ 2 % der Sendezeit belegt und außerhalb der üblichen Empfehlungen
  liegt (SmartBeaconing, WB4APR, New-N/Cavtat): fahrend erst unter 10 s oder bei kaum Strecke je
  Bake, stehend erst nach 30 min Stillstand, 10-min-Baken (Toleranz) und eigene Digi-Baken ohne Pfad
  sind in Ordnung, WIDE3-3 bei Feststationen auch. Neue Bezeichnungen; roter Ring in der Grafik:
  „potential airtime savings“.
- **APRS-Geräteliste automatisch aktuell:** `tools/update_aprs_data.py` holt die Gerätekennungen
  (tocalls, Mic-E) aus aprs-deviceid nach `prcore/aprs_data.json`; die GitHub Action
  `.github/workflows/aprs-data.yml` läuft jeden Montag und committet nur bei Änderungen. Liste jetzt
  auf Stand 19.12.2026 (480 statt 417 Kennungen).
- **Client: APRS-Grafik** (CR144, Client 2026.12.19.2): das Rufzeichen steht über dem Symbol statt
  darunter (der Mauszeiger deckte es ab), kleiner und fett.
- **kisshub: bekannte v2.0-Stationen** (kisshub 2026.12.19): `[kisshub] v20_calls = OE3XTC-6 OE3XTV`
  (auch `CALL-*`). TinyBox und Client übernehmen die Liste aus der Statusabfrage und rufen diese
  Stationen gleich mit SABM statt erst SABME. Startblock zeigt „v2.0 stations“.
- **Client: KISS-Weg auf allen Kanälen** (CR143, Client 2026.12.19): die Statuszeile der Verbindungs-
  kanäle zeigt wie der Monitor, über welchen TNC kisshub sendet (z. B. „offline · TM-D710 via KISS“).

- **Web-GUI: Token-Anmeldung optional** (`[web] token_login`, Standard `no`): ohne Eintrag öffnet sich
  die Sysop-Web-GUI ohne Login-Link (nur Loopback, CSRF- und Host-Prüfung bleiben); mit `yes` wie bisher
  nur mit dem Token aus `data/web.token`.
- **User-Log:** jeder Login eines Benutzers wird festgehalten – Login, Client-Login (Schlüssel/Zertifikat),
  wartender Schlüssel, fehlgeschlagener Client-Login, Abweisung (gesperrt, belegt, anderswo verbunden)
  und Logout mit Dauer. Web-GUI „User management“: Klick auf den Benutzer zeigt seine Logins, Export als
  CSV; Konsole `USER LOG call [n]`. Neue Tabelle `user_log` (Schema 18), bleibt auch bei Purge.

- **Steuerkonsole: Direwolf ohne Soundkarte oder PTT-Port** (CR139, tbstart 2026.11.17): findet Direwolf
  das Audio-Gerät aus `ADEVICE` nicht (es nimmt dann still das Windows-Standardgerät) oder lässt sich der
  PTT-Port nicht öffnen (z. B. microHAM-Router nicht gestartet), zeigt die Konsole Direwolf gelb
  „läuft ⚠“ mit dem Grund und eine `[WARN]`-Zeile statt nur „läuft“.

- **Dokumentation überarbeitet** (PLANUNG 32a): README nur noch Überblick, Schnellstart und Liste der
  Unterlagen. MANUAL neu mit 1.3 „Woher die Inhalte kommen“ (Eingangsordner, TinyBox → brocast, Station
  oder Listener) und Kapitel 6 „TinyBox im Betrieb“ (Starten, Telnet, Web-GUI, vollständige
  Sysop-Konsole, Chat-Boards, dxfeed, Spiele, Log). Alle Anleitungen ohne Angaben aus dem Testaufbau;
  GIT-ANLEITUNG auf den heutigen Ablauf (GitHub → `git pull`/Steuerkonsole, Release-Paket) umgestellt.

- **Steuerkonsole: Meldung je Programm beim Beenden** (CR138-Nachtrag, tbstart 2026.11.16.2): `q` bzw.
  Strg+C zeigt für jedes Programm „wird beendet“ und „sauber/hart beendet (Exit, Dauer)“, nicht laufende
  werden genannt; ein zweites Strg+C beendet den Rest hart. Das Fenster bleibt danach 10 s offen.
- **Konfigurationsdialog liest die vorhandenen Werte** (`release/konfig.py`): Rufzeichen, Locator, QTH,
  Heimat-Box, SSID, Frequenz, Direwolf (Ordner, Soundkarte, Baudrate, PTT), TNC-Profil und COM-Port sind
  die Vorschläge; `-` leert einen optionalen Wert. Vorhandene .conf bekommen nur die Antworten eingetragen
  (eigene Einstellungen bleiben), `tbstart.conf` behält `tbclient`/`dxfeed`; neu aus der Vorlage nur auf
  Wunsch. Ein geändertes Rufzeichen kommt auch in die vorhandene `direwolf.conf` (MYCALL).

- **Installation: Direwolf oder KISS:** Der Konfigurationsdialog (`release/konfig.py`) fragt die
  Funkanbindung – Direwolf (Soundkarte, AGW) oder KISS über kisshub. Bei KISS listet er die TNC-Profile
  aus `kisshub.conf.example`, der Anwender wählt seinen TNC und die COM-Schnittstelle; daraus entstehen
  `kisshub.conf` und `interface = kiss` in tbclient/tinybox/brocastd.conf. Das Startmenü startet dann
  kisshub statt Direwolf mit (`tbstart.conf`: `kisshub = yes`).
- **kisshub: Profil `dr-635`** (Alinco DR-635 mit EJ-50U), Init `KISS ON`.

- **Prefix raten (CR123, PLANUNG 31):** Spiel im Chatboard – die Box nennt ein fiktives Rufzeichen, die
  Spieler tippen die DXCC-Entität (A/B/C), 30 s je Call. Start mit Stufe, IARU-Regionen und Anzahl der Calls,
  Anmeldung („mit“), Zuschauer, Tipps nur an die Box. Spielliste `prcore/prefixraten.csv` (306 Entitäten).
  Zeilen `//PR`, Fähigkeit `PR`, Ereignisse `!PR …`; Terminal `/PR …`. Client 2026.11.12.5.
  CR124 (Client 2026.11.13): Oberfläche deutsch, Weltkarte als Hintergrund (im Spiel gedämpft und unscharf),
  Kreis-Timer für Anmeldung und Tipp, Einladung als Karte, gewählter Tipp farbig; der Starter beendet die
  Anmeldung vorzeitig mit `//PR GO` (Terminal `/PR GO`).
- **Spielstände und Leaderboards (CR126):** Prefix raten mit Tippzeit 5–30 s (`t=`), Ergebnis je Call
  (`RES … x/y`), Übersicht am Spielende (`END call=richtig/gefragt`, `ALL call=spiele/quote`). Neue Tabelle
  `game_stats` für alle Spiele (Prefix raten zählt jetzt; Schach und CQ Contest mit CR127), Leaderboards
  `//GAMES TOP [spiel]` (Fähigkeit `GAMES`, Terminal `/TOP`), Sysop `GAMES` / `GAMES CLEAR <spiel|ALL> [call]
  [CONFIRM]` (auch über `//ADM`); PURGE löscht die Spielstände mit. Client 2026.11.13.3.
- **Signierte Spielergebnisse (CR127):** Schach und CQ Contest (Client gegen Client) melden ihr Ergebnis mit
  `//GAME RES …` signiert (Geräteschlüssel, CR93) an die Box; gezählt wird nur, wenn beide Spieler dasselbe
  melden (Spiel-ID, Ergebnis über Kreuz, Hash über den Verlauf, Zügezahl, Ende ±10 min). Höchstens 50 Spiele
  je Paar und Tag, Meldungen verfallen nach 7 Tagen, strittige sieht der Sysop bei `GAMES`. Fähigkeit `GAME`,
  Tabelle `game_reports`. Client 2026.11.13.5.

- **CQ contest (CR122):** Schiffe versenken mit Amateurfunk-Touch – 8 × 8 Großfelder um die Box bzw. den
  Einladenden, je 5 Conteststationen mit passenden Rufzeichen, Zug `CQ <Großfeld>`, Ausbreitungshinweis
  „QRZ?“. Gegen einen TBClient oder gegen die TinyBox (mehrere Spiele gleichzeitig), Prüfung am Ende über
  Hash. Zeilen `//CT`, Fähigkeit `CT`. Client 2026.11.12. Nachtrag 2026.11.12.2: Einladung zwischen Clients
  annehmen/ablehnen (`//CT NO`), Log in zwei Spalten als Chips, CQ-Feld blinkt bis zur Antwort, QSO-Feld
  invertiert 3×. 2026.11.12.3: Pause-Taste (`//CT PAUSE`/`RESUME`) und Spiel hochklappen. 2026.11.12.4: im Chatboard gegen
  andere Teilnehmer – die Box reicht die Zeilen weiter (`//CTR`, Fähigkeit `CTR`). 2026.11.12.5: „QRZ?“ nur noch für
  Stationen, die noch nicht gearbeitet sind.

- **Eine Verbindung je Rufzeichen (CR121):** die TinyBox (KISS, AXUDP) beantwortet einen neuen Connect auf eine
  laufende Verbindung mit DM und beendet die Sitzung; ein N(R)-Fehler beendet die Verbindung mit DISC statt
  Neuaufbau. Beendet das Ping-Pong, wenn dasselbe Call zweimal auf der Frequenz ist.

- **Terminalmenü ohne `SB` für Gäste (CR119):** Hilfe und Usage zeigen `SB` nur, wer Bulletins schreiben
  darf (Sysop, Login mit Schlüssel).

- **Begrüßungsdialog (CR118):** Gruß nach dem Namen (zufällig aus 8 Floskeln), Home-BBS mit
  Rufzeichen-Plausibilität (kein Locator, kein Rubrikname), `S SYSOP` schreibt an den Sysop – auch mitten in
  den Fragen. Client 2026.11.11.15. Nachtrag: dieselbe Prüfung für den Empfänger bei `S` und die Mailbox
  nach `@` (nur bei Eingabe durch User, nicht beim Forward).

- **Bild-Upload: Fortschritt und TX (CR117):** der Balken springt bei einer ersten `Y`-Antwort 0 nicht mehr ans
  Ende, eigene I-Frames zählen mit (max. 95 % bis `//IMGOK`); TX leuchtet, solange Frames warten, und folgt
  den eigenen Frames. Client 2026.11.11.12. Nachtrag 2026.11.11.13: TX nur noch bei PTT (Fork), wartende
  Frames als eigener Chip „Queue n“ in der Kopfzeile. 2026.11.11.14: Queue zählt in Echtzeit mit den
  Frames auf der Luft („Queue n · ack m“, aus N(S)/N(R) im Monitor).

- **Web-GUI „User management“** (statt „Keys“): Karte „Users“ mit jeder bekannten Station (Name, Locator,
  Heimat-BBS, letzter Login, SSIDs, Ban/Purge) und darunter ihren Schlüsseln (Release/Revoke/Delete, ✓ LoTW);
  wartende Schlüssel zuerst und gelb, ihre Zahl in der Seitenleiste. Zwei Spalten: Users | Banned stations,
  Trusted TinyBoxen | LoTW. Erster/letzter Connect und Connects aus dem JLOG je Station.
- **Dashboard:** JLOG nur noch Call, Name, Loc, Home BBS, Connects, Last seen; Connection log in der
  Reihenfolge Connect, Disconnect, Call, Via, Duration, Bytes, On air, Ended. Klick auf ein Rufzeichen
  öffnet „User management“ mit diesem Rufzeichen.
- **Vorstellung:** wer die Box als Heimat-BBS angibt (auch mit `NH`), bekommt „Thank you for choosing
  OE3GAS-1 as your home!“.

- **LoTW, Stufe 2 (CR113):** die TinyBox prüft die LoTW-Bestätigung eines Client-Schlüssels (`//LOTW?`,
  `//LOTWP`) gegen die vom Sysop vertrauten ARRL-Zertifikate (`LOTW ADD`, Web-GUI „Keys“), vermerkt „LoTW bis“
  am Schlüssel und stellt Zertifikate `TBC2` mit Stufe `lotw` aus. `[client] lotw_release` (Vorgabe `no`).
  Schema 17. Client 2026.11.11.9.

- **TinyBox: BAN, UNBAN, PURGE (CR115):** Station sperren (alle SSIDs, Daten bleiben, `UNBAN` lässt
  sie wieder) oder entfernen (`PURGE` = Schlüssel, Profil, Logins, Chatzeilen, Board-Dateien löschen
  und sperren; Post, Bulletins, Verbindungsprotokoll bleiben). Konsole, `//ADM`, Web-GUI „Keys“.
  Schema 16.

- **LoTW als Vertrauensanker, Stufe 1 (CR113):** der Client bestätigt den eigenen Schlüssel einmal mit dem
  LoTW-Zertifikat (`.p12` von TQSL, Settings „LoTW confirmation“, nur auf 127.0.0.1); `.p12` und Passwort
  werden nicht gespeichert, der Nachweis liegt in `data/tbclient/lotw.json`. Gemeinsames Modul
  `prcore/lotw.py` (braucht `cryptography`). Prüfung in der Box und Anzeige folgen. Client 2026.11.11.5.

- **Direwolf-Fork 2026.11.11 und Client (CR112):** Fork: `Q` v=3 (N2, Modulo, k, N1, SREJ, Kanalauslastung,
  auch während des Aufbaus), AGW `E` (PTT, DCD, Verbindungszustand/Retries, Pegel je Frame), AGW `F`
  (Fork-Version, Features). Client: „Connecting · SABM 3/10“, „Retry 8/10“, „v2.2 · k=32“, „Channel 45 %“,
  echtes TX/RX, eigene Frames (`O`) und Pegel im Monitor, Pegel in der APRS-Statistik, „Retry-out“ rot.
  `prcore/linkq.py` versteht `v=3` – erst Repo aktualisieren, dann die neue `direwolf.exe`. Client 2026.11.11.3.

- **Statusleiste im Client (CR110):** über Chat, Mail, TBClient-Ansicht und Monitor zeigen Chips je
  Kanal die Phase (Connecting, Signing in, Wait 4 sysop, In board, Disconnecting; mit einem TBClient
  Probing, Checking key, Verified …), die laufenden Jobs (Sync, Bilder, Dateien, History, Profile,
  Zertifikat, Sysop-Befehl; History compare, Delivering, Serving, Ping, Speedtest …) und die Leitung
  (Queue, UI/I-Frames, Qualität, Budget). Fertige Jobs werden grün und verblassen in 5 s. Im Monitor
  eine Zeile je Kanal; in der Kopfzeile Direwolf/KISS, TX und RX. Ein/aus mit dem neuen Knopf oben
  und in den Settings. Client 2026.11.11.

- **Chatboard wie Client zu Client (CR107 Teil 2):** Karte der Teilnehmer aus ihren Locatoren
  (rechte Spalte), ✓ an der eigenen Zeile, sobald die TinyBox sie hat, Knopf ⇄ am Teilnehmer:
  Direktverbindung in einem freien Kanal – dort Ping, Speedtest, Heard there, Schach, QSL (wenn der
  andere ein TBClient in Reichweite ist). Ist der andere TBClient nicht verbunden, öffnet Enter im
  TBClient-Chat eine Mail an ihn über die eigene TinyBox. Client 2026.11.10.13.
- **Dateien im Chatboard (CR86, CR107 Teil 2):** 📎 im Board – der Client packt (LZHUF oder roh),
  lädt einmal zur TinyBox hoch (`//FPUT`, Fortschritt in der eigenen Blase, „Try again“), die Zeile
  trägt nur den Verweis `~%<hash> <Bytes> <auf Funk> <Name>`; die anderen holen per Antippen
  (`//FGET` → `//BF`), der Client prüft Hash und Inhalt. Programme (nach Name und Inhalt) gehen
  weder hoch noch werden sie angenommen. TinyBox: `[chat] file_max = 16k` (Größe wie gesendet),
  `nofile` je Board, keine Dateien in Live-Boards, Aufbewahrung wie die History, Sysop-Konsole
  `FILES` / `FILES DEL <hash>`; Schema 15 (`chat_files`). Terminal: `[File name 5.2 KB – TinyBox
  client only]`.
- **Längerer Hash für Bilder und Dateien (CR96/CR86):** 16 Hex-Zeichen (64 Bit) statt 6 – im Chat
  10 Byte mehr je Verweis. **Keine Übergangsregel:** TinyBox und alle Clients gleichzeitig
  aktualisieren; ältere Verweise erscheinen als Text. Client 2026.11.10.12.
- **Client zu Client wie im Chatboard (CR107 Teil 1):** Shoutout (💥), Sticker (🏷️), Kommentar mit
  Zitat und Reaktionen (Antippen einer Blase), anklickbare Links, `Monospace`, großes Einzel-Emoji,
  Avatar, Alarm (Popup/„BK“, CR85-Einstellungen) bei jeder neuen Zeile, wenn das Fenster nicht vorne
  ist. Bezug über die Zeilennummer im gemeinsamen Verlauf (`~^m12`, `~^y7`, Reaktion `~*m12 :+1`);
  ältere Clients sehen den Text. Client 2026.11.10.11.
- **Client zu Client mit Schlüssel (CR99, Audit TB-06):** `//TB?` und `//TB CLIENT` tragen eine
  Zufallszahl, beide antworten `//PAUTH` (Signatur, Schlüssel, Gerätekennzeichen, Zertifikat der
  Heimat-BBS). Die Peer-Karte zeigt „✓ verified by OE3GAS-1“, „✓ known key“, „first contact“ oder
  „⚠ another key than before“ (Knopf „Accept new key“). Verlauf abgleichen/löschen, Bilder und
  Dateien an den anderen nur bei vertrautem Schlüssel; ältere Clients: nur Chat. Box: `//TRUST?`
  liefert ihren Schlüssel und die vertrauten Boxen (der Client prüft damit Zertifikate).
  Client 2026.11.10.10 – **beide Seiten aktualisieren**, sonst kein Verlaufsabgleich.
- **Ein Schlüssel je Gerät (CR93, OE3GAS):** jeder Client-PC hat seinen eigenen Schlüssel, der Sysop
  gibt jeden einzeln frei; ein neues Gerät stört die anderen nicht mehr (vorher `other_key`).
  Höchstens 5 je Rufzeichen. Box: Schema 14 (`client_keys`, die bisherigen Schlüssel werden
  übernommen); Konsole `USER OK|REVOKE|DEL call [fingerprint]`, Web-GUI „Keys“ mit Gerät und Knöpfen
  je Schlüssel. Client 2026.11.10.9 schickt ein Gerätekennzeichen (`dev=`, 8 Hex-Zeichen: Hash des
  Rechnernamens mit dem geheimen Schlüssel – der Name geht nicht über Funk).
- **Bulletins verschieben und kopieren (CR21)** – nur der Sysop: Konsole `MOVE n[,n] RUBRIK`,
  `COPY n[,n] RUBRIK`, `KILL n[,n]`; Sysop-Web-GUI: „Move / copy“ im Leser; Client (Sysop mit
  Schlüssel, Client 2026.11.10.7): Knopf „Sysop ▾“ im Leser – in der TinyBox löschen, verschieben,
  kopieren, danach Abgleich. Verschieben behält Text, Absender, Datum und BID und gibt eine neue
  Nummer (alle Clients sehen es ohne neues Protokoll), Kopieren bekommt eine eigene BID und
  „(copied from …)“; beides nur lokal, kein erneutes Forwarding. Ein Bulletin des Sysops aus dem
  Client gilt als vom Sysop (an `WARN` → Warnseite). Sysop-Konsole im Client mit Schnellknöpfen.
- **Sysop über Funk mit dem Client (CR94, Variante B):** meldet sich der Sysop mit seinem hier
  freigegebenen Schlüssel an, bekommt der Client die Fähigkeit `ADM` und in den Settings eine
  **Sysop console**. Jeder Konsolenbefehl geht einzeln signiert (`//ADM <Befehl> c= sig=`), die
  Antwort als `//ADM>`-Zeilen. Über Funk erlaubt: H, INFO, WHO, STATUS, DISC, BEACON, FWD, FWQ, HOLD,
  REL, SHUTDOWN, RESTART, RELOAD, USER, TRUST – nicht WEB, MON, LOG, UPDATE. Jeder Befehl steht im
  Log. Mit einem Zertifikat einer anderen Box gibt es kein `ADM`. Client 2026.11.10.6.
- **Kein Sysop über Funk per Rufzeichen** (CR94, OE3GAS): eine Terminal-Verbindung über Funk mit dem
  Sysop-Rufzeichen hat Gast-Rechte, `[station] sysop_via_radio` wird ignoriert (Warnung beim Start).
  Jede Terminal-Sitzung (nicht der Client) mit diesem Rufzeichen über Funk steht im Log; der Sysop
  bekommt höchstens alle 6 h eine Nachricht. Lokal
  (Konsole, Web-GUI, Telnet auf 127.0.0.1, AXUDP vom eigenen PC) bleibt alles wie bisher.
- **Rollen und Rechte CR92** (Audit TB-08, TB-14, TB-15, TB-21; MANUAL 3.7b): Terminal-Verbindungen
  sind Gäste – keine Bulletins, Post nur als Text, Post an andere BBS wird für den Sysop gehalten
  (`REL n`). Bulletins löscht nur der Sysop (oder der angemeldete Autor); ein Rufzeichen wie `70CM`
  bekommt keine Rechte an der Rubrik, und solche Nicht-Rufzeichen werden beim Connect abgewiesen.
  Warnseiten (`WARN`) gehen nur aus Sysop-Quellen an brocast. brocast-Listener: die Seite gehört
  immer der sendenden Station (`org` aus den Daten zählt nicht mehr), eine ganz abgewählte Station
  schickt auch keine Warnungen, je Station höchstens 150 Seiten, und beim Platzmachen gehen zuerst
  Seiten von Stationen, die erst seit weniger als einem Tag gehört werden – Warnungen zuletzt.
- **Zertifikat der Heimat-BBS CR93 Stufe 3** (MANUAL 3.7a): die Box hat einen eigenen Schlüssel
  (`data/box.key`) und bestätigt damit den Schlüssel ihrer User (`//CERT?`, 180 Tage). Eine andere
  TinyBox, deren Sysop ihr vertraut (`TRUST ADD box key`), lässt den User damit in den Client-Modus.
  Box: Schema 13 (`trusted_boxes`). Sysop-Web-GUI: neue Ansicht **Keys** (Schlüssel freigeben,
  widerrufen, löschen; vertraute TinyBoxen). Client 2026.11.10.5 holt und schickt das Zertifikat.
- **Fix CR106:** Wartete der Schlüssel auf den Sysop (`//AUTHWAIT`) oder wurde er abgewiesen
  (`//ERR auth`), stand die Antwort der Box hinter dem Prompt und kam beim Client nie an: kein
  Client-Modus, kein Hinweis, Mail-Hinweis „4 new messages“ bei leerer Inbox und ein Sync, der 90 s
  in „connecting“ hing (Abort: weitere 30 s). Die Box schreibt während des Logins keinen Prompt
  mehr und jede Login-Antwort auf eine eigene Zeile; Client 2026.11.10.4 liest sie auch hinter dem
  Prompt einer älteren Box, der Sync bricht sofort mit dem Grund ab, Abort wirkt sofort.
- **Signierte Befehle CR93 Stufe 2** (MANUAL 3.7a): nach dem Login mit Schlüssel kommen `//SEND`
  (samt Betreff und Text), `//KILL`, `//SYNC k=` und `//PROF` (Speichern) einzeln signiert, mit
  aufsteigender Nummer und an die Login-Challenge gebunden. Unsigniert, falsch oder wiederholt →
  abgewiesen, der Text eines abgewiesenen `//SEND` läuft nie als Befehl. In so einer Client-Sitzung
  weist die Box die Terminal-Befehle zum Schreiben und Löschen ab (`S`, `SP`, `SB`, `K`, `KM`, `E`,
  `N`, `NH`, `NL`). Ein neues `//CLIENT` auf derselben Verbindung bedeutet einen neuen Login.
  Client 2026.11.10.2 signiert; **Clients bis 2026.11.10 können an einer neuen Box nicht mehr
  senden, löschen oder das Profil ändern** – alle Clients aktualisieren.
- Client 2026.11.10: **APRS-Statistik bei viel Verkehr (CR103)** – fest die neuesten 250.000 Frames
  statt 7 Tage, der Knopf „All“ zeigt den Zeitraum („Last 6.9 days“). Die Auswertung läuft in einem
  Thread und wird 10 s zwischengespeichert; der Client steht dabei nicht mehr still.
- **Client-Login mit Schlüssel CR93 Stufe 1** (MANUAL 3.7a): Client-Modus nur nach Login mit dem
  Ed25519-Schlüssel des Benutzers (Challenge-Response, `//AUTH?`/`//AUTH`); ein neuer Schlüssel
  wartet auf die Freigabe durch den Sysop (`USER OK call` nach Vergleich des Fingerabdrucks).
  Ohne Zusatzpaket (`cryptography` wird genutzt, wenn vorhanden). Box: Schema 12 (`user_keys`).
  Client 2026.11.09.7: Schlüssel `data/tbclient/identity.key` (für einen zweiten PC kopieren),
  Fingerabdruck im Startblock, Hinweisbalken in der Web-GUI. **Ältere Clients bekommen keinen
  Client-Modus mehr** – alle Clients aktualisieren.
- **Client-Audit CR98** (`docs/audit-client-cr98.md`): bestätigt, dass Peers nur auf selbst
  angebotene Dateien und gesendete Bilder zugreifen können. Behoben: eine mit `R n` gelesene Nachricht
  (auch weitergeleitete) konnte mit Zeilen wie `//SYS`, `//OK`, `#…`, `%Q` im Client als Befehl wirken
  – die TinyBox schickt solche Zeilen an Clients jetzt mit führendem Leerzeichen. Client
  2026.11.09.6: `//TB BOX`/`//TB CLIENT` gilt nur 90 s nach dem eigenen `//TB?` (eine Zeile in einer
  fremden Mail schaltet den Kanal nicht mehr um), `//IN` wird geprüft. Neuer Fuzz-Lauf über alle
  Zeilenparser (`tests/test_cr98_fuzz.py`).
- Alle Teile: **Ratenbegrenzung und Obergrenzen CR97 (Audit TB-03, TB-13, TB-17, TB-18, TB-19)** –
  Client 2026.11.09.5: was andere Stationen anfordern, kommt aus einem Sendebudget je Rufzeichen
  (96 KB) und für alle zusammen (256 KB) je halbe Stunde; dieselbe Datei höchstens zweimal, dasselbe
  Bild dreimal je Stunde, ein Speedtest je 10 min, `//HEARD?` und `//PING` begrenzt. Eingehende
  Verbindungen lassen einen Kanal frei und werden nach 30 min Schweigen getrennt. KISS-Port (Box und
  Client): höchstens 32 AX.25-Links, Verbindungen von Nicht-Rufzeichen (`ABCDEF`, `QST`) werden
  abgewiesen, und bei voller Tabelle macht ein Link Platz, der noch nie Daten brachte. AX.25: ein
  REJ/SREJ sendet frühestens nach einer halben Laufzeit wieder, nach N2 Wiederholungen eines Frames
  endet der Link. BBS: höchstens 2 Sitzungen je Rufzeichen (alle SSIDs); Mitlesen im Chat ohne
  Zeitgrenze (`[chat] idle_min = 0`), aber ist die Box voll und will jemand herein, macht der am
  längsten stille Chat-Leser Platz. kisshub
  2026.11.09.2: höchstens 500 gehörte Stationen (ein Tag), 200 verfolgte Links, 50 Links im Status.
- Client 2026.11.09.4 und TinyBox: **Datei- und Bildempfang CR96 (Audit TB-05, TB-16)** – der Client
  nimmt `//I` und `//F` nur für das an, was er gerade angefordert hat (anderes wird verworfen),
  Empfangenes überschreibt nie einen vorhandenen Eintrag (eigene Bilder schon), das Größenlimit gilt
  für jede Übertragungsart (auch `r`), und eine Ankündigung über dem Limit trennt die Verbindung.
  Programme und Skripte werden nicht angenommen – am angebotenen Namen schon vor dem ersten Byte, am
  Inhalt (`MZ`, ELF, Mach-O, `#!`, Verknüpfung, ZIP mit Programm darin) nach dem Empfang. Die TinyBox
  ordnet einen Bild-Upload der Station zu, die ihn begonnen hat: eine andere kann ihn weder übernehmen
  noch ersetzen (`//ERR img busy`), und ein anderes Bild unter demselben kurzen Hash wird abgewiesen
  (`//ERR img collision`).
- Alle Teile: **Zeichensatz-Policy CR95 (PLANUNG 29.9, Audit TB-11/TB-12/TB-22)** – Freitext in jeder
  Schrift, aber ohne Steuer-, Bidi- und unsichtbare Zeichen, NFC, höchstens 3 Kombinationszeichen je
  Buchstabe (`prcore.text.clean_text`): beim Speichern von Post, im Chatboard und im Client für
  empfangene Zeilen. Zeilen eines lokal geschriebenen Textes, die eine Mailbox oder der Client als
  Protokoll lesen würde (`/EX`, `***`, `R:`, `F>`, `FB …`, `;`, `//` – auch in voller Breite), bekommen
  ein führendes Leerzeichen. Konsole, Sysop-Konsole und Logdateien (TinyBox, brocastd, kisshub,
  Client) zeigen Steuerzeichen als `\x1b` usw., statt sie auszuführen (Bildschirm löschen, Zeilen
  fälschen, Fenstertitel, Zwischenablage per OSC 52). Client 2026.11.09.3: Text in `<bdi>`,
  ADIF-Felder der QSL-Karte nur ASCII ohne `<`/`>`, Locator wird geprüft.
- Forwarding: **zwei Stationen unter einem Rufzeichen erkennen (CR90 Stufe 1, Audit TB-02)** – sendet
  das Rufzeichen des Partners während einer Funk-Sitzung DM, FRMR oder ein überzähliges UA (die echte
  Station antwortet so, wenn jemand anderer ihr Rufzeichen benutzt), wird gesendete Post erneut
  angeboten, empfangene für den Sysop gehalten (`REL n`), und der Sysop bekommt eine Nachricht.
- Forwarding: **Robustheit CR89 (Audit TB-10, TB-11, TB-20a/b)** – eine Nachricht bekommt immer eine
  BID: ist `<n>_<CALL>` schon bekannt (Zähler übergelaufen, Datenbank neu, oder vorab von einem
  falschen Partner belegt), eine zufällige wie `K7Q2X_OE3XTC`; ältere Nachrichten ohne BID bekommen
  sie beim Senden, und eine unbrauchbare Nachricht wird übersprungen statt die Warteschlange zu
  blockieren. Steuerzeichen (vor allem Ctrl-Z) werden beim Empfang und beim Senden entfernt.
  B1-Restart-Daten gelten nur für denselben Vorschlag (gleiche Größe, Schema 11) und werden nach
  einem gescheiterten Restart verworfen. `;`-Zeilen verlängern den Timeout nicht mehr, höchstens 20
  in Folge, und jede Sitzung endet nach `max_session_min` (Vorgabe 60 min) je Partner.
- brocastd: **Dictionary-Integrität CR91 (Audit TB-04)** – ein neues Dictionary wird gegen jeden
  bestehenden Eintrag vollständig verglichen (bisher nur der Name): `scale`, `unit`, `exp`, `type`,
  `max` … dürfen sich nicht mehr ändern, nur die Anzeigetexte. Ein von einer Station aus
  `dict_trusted` automatisch übernommenes Dictionary sendet die eigene Station nicht weiter, bis der
  Sysop es freigibt (Knopf „Dictionary jetzt über Funk senden“, Import oder Freigabe von Hand); der
  Status zeigt „Dictionary weitersenden: angehalten“. Damit kann sich ein gefälschtes Dictionary
  nicht mehr von selbst durchs Netz verbreiten.
- TinyBox-Web-GUI: **Live-Monitor im Dashboard schlanker (CR101)** – nur Filter und Auswahl, Knopf
  „Switch to monitor screen“; APRS Lense, HEX und Clear gibt es nur noch auf dem Monitor-Bildschirm.
- Client 2026.11.09.2: **Web-GUI nur aus dem eigenen Netz (CR100)** – Anfragen von öffentlichen
  Adressen bekommen 403 (`[web] allow = lan`, auch 10.x; erweiterbar, z. B. HAMNET 44.0.0.0/8),
  Host-Prüfung gegen DNS-Rebinding (`[web] hosts` für eigene Namen), POST mit fremdem `Origin`
  wird abgewiesen. Im eigenen Netz weiter ohne Anmeldung (PLANUNG 29.6 AR3).
- Alle Teile: **Robustheit CR88 (Audit TB-09, TB-20c, TB-23)** – Zahlen werden nur noch aus den
  Ziffern 0–9 gelesen (`prcore.text.isnum`, 84 Stellen; `²` bestand bisher die Prüfung und ließ
  `int()` scheitern), ein Test hält `isdigit()` aus dem Code. Die Forward-Sitzung endet bei einem
  unerwarteten Fehler sauber mit Log, der Client verliert bei einem Fehler in einer Zeile nicht mehr
  den Rest des Frames, und Telnet hängt nicht mehr still. brocastd nimmt keine Zeitstempel nach
  2100 und keine Seiten mit mehr als einem Tag Vorlauf an; die Seitenliste übersteht kaputte Zeilen.
  Client 2026.11.09, kisshub 2026.11.09, dxfeed 2026.11.09.
- brocastd: **Sicherheitsfix CR87 (Audit TB-01)** – ein einzelnes UI-Frame mit falsch typisiertem
  Feld (z. B. `exp` als Text) konnte brocastd dauerhaft lahmlegen, auch nach jedem Neustart.
  Jetzt: Typprüfung aller Umschlag-Felder beim Empfang (Seite wird verworfen), Gültigkeit auch aus
  einem über Funk empfangenen Dictionary nur als plausible Zahl, Housekeeping kann den Daemon nicht
  mehr beenden, und kaputte Einträge einer älteren Datenbank werden beim nächsten Durchgang
  selbsttätig entfernt (kein Handeingriff nötig).
- brocast-Web-GUI: **„n neu“ als oranger Chip** neben den Rubriken und Stationen.
- brocastd (Station): **Rücksicht auf den echten Verkehr** (`[traffic]`) – eine Seite beginnt
  erst, wenn der Kanal `quiet_s` ruhig war (nach Verbindungs-Frames `connected_quiet_s`). Die
  TinyBox meldet `PUT /busy`: Stufe 1 (Benutzer über Funk verbunden) nur neue Revisionen, kleine
  Seiten, 1 Frame je Aussendung, `busy_percent`; Stufe 2 (Forward über Funk) nichts. Notfall-Seiten
  gehen immer, die Bake nur, wenn alles ruhig ist. Kopfzeile „⏸ ZURÜCKGESTELLT“ mit Grund.
- brocastd (Station): **Bake im Klartext** – `[beacon] interval_min`, `text`, `dest`, `path`:
  ein UI-Frame (z. B. an `BEACON`), der brocast als System nennt; Platzhalter `{call}` `{version}`
  `{pages}`. Zwischen zwei Seiten, im Sendeprotokoll, in der Ansicht „Sendung“.
- brocast (Station): **Seite nicht mehr senden** – „✕“ in der Ansicht „Sendung“ bzw. „Nicht mehr
  senden“ bei einer eigenen Seite. Bisher blendete „Löschen“ nur die empfangene Kopie aus, im
  Karussell blieb die Seite. Jetzt: Rücknahme an die Hörer, und derselbe Inhalt von der Quelle
  (TinyBox-Abgleich, dxfeed) bleibt draußen (Tabelle `blocked`); neuer Inhalt oder „Wieder senden“
  bringt sie zurück.
- brocast-Web-GUI (Station): **Sendestatus** – Feld in der Kopfzeile („ON AIR P120 … 3/7“ mit
  Fortschritt, sonst nächste Seite mit Countdown, Pause bei vollem Budget, kein Sender) und neue
  Ansicht **„Sendung“**: Seite auf Sendung mit Teilen, Bytes, Airtime, Restzeit, Direwolf-Queue,
  Airtime-Budget, als Nächstes, zuletzt gesendet. Zeitnah: brocastd aktualisiert den Zustand bei
  jeder Übergabe eines Frames an AGW/KISS, `GET /api/v1/tx`, Abfrage 1 s beim Senden, sonst 5 s.
- Sysop-Konsole: **`FWD` ohne Rufzeichen startet den Forward mit allen Partnern** (nacheinander,
  ein Funkkanal); `FWD call` nur mit diesem Partner. Der Partnerstatus steht jetzt bei `FWQ`
  über der Warteschlange.
- Sysop-Web-GUI, neue Nachricht: **„To“ nimmt eine @-Adresse** (und `$BID`) wie `SB`/`SP` am
  Terminal, z. B. `TEST @ WW` oder `OE1ABC @ OE1XAB.#WIE.AUT.EU`; Fehlermeldungen für
  ungültige Adresse, bekannte BID und Forwarding aus.
- Sysop-Web-GUI, Nachricht lesen: **„To“ mit @-Adresse** (z. B. `TEST @ WW`), der Kopf ist
  kompakter (jeder Eintrag so breit wie sein Wert statt vier fester Spalten).
- TinyBox-Chat: **weniger `%Q`-Frames** – keine `%Q`-Zeile, solange alle Balken noch `?` sind;
  ist nur eine Station im Board, geht ihr `%Q` per I-Frame nur an sie statt als UI-Frame an
  TBCHAT-n (PLANUNG 14.6).
- TinyBox-Konsole: `INFO` zeigt am Ende wieder **Web GUI** und **Web GUI login** wie beim Start
  (der Login-Link nur in der Konsole, nie im Logfile).
- **Startblock auf 80 Spalten** auch bei TinyBox und Client (2026.11.05.2): lange Werte und
  Anmerkungen gehen unter dem Wert weiter, Pfade und Links werden nicht getrennt. Gemeinsam
  in `prcore/termcolor.py` (`wrap_items`), der kisshub nutzt dieselbe Funktion.
- **INFO in den Konsolen:** TinyBox-Sysop-Konsole `INFO` (nur so – `I` bleibt der
  Profil-Befehl der Mailbox) und neue Konsole im tbclient-Fenster mit `I` / `INFO` und
  `H` (Client 2026.11.05): der Startblock noch einmal, beim Client mit den Funkwerten, die
  sonst nur mit `-v` kommen.
- kisshub 2026.11.05.2: Konsolenbefehl **`I` / `INFO`** zeigt den Startblock noch einmal (mit
  den aktuellen Werten). Startblock auf **80 Spalten** umbrochen; „Radio values as defined in
  conf-file“ mit einer Zeile je Wert, die Herkunft steht nur noch, wenn sie nicht der
  TNC-Abschnitt ist (direwolf.conf, modem73, Konsole).
- kisshub 2026.11.05: **ein Abschnitt je TNC** in der `kisshub.conf` – alle Werte eines TNC
  (Anschluss, Weck-/Init-/Exit-Dialog, Funkwerte, AX.25-Empfehlung) stehen in seinem eigenen
  Abschnitt, z. B. `[pk232]`, `[tm-d710]`, `[vara-fm]`; im Programm stehen keine Gerätewerte
  mehr. `type = tnc | vara | direwolf | modem73` wählt den Programmteil, `base = <abschnitt>`
  übernimmt einen anderen Abschnitt (z. B. `[tm-d710-9k6]`). Eigene Profilnamen sind erlaubt,
  `kisshub -l` listet sie. Fehlende Pflichtwerte werden alle auf einmal gemeldet. Beim Profil
  `direwolf` gewinnt jetzt die `direwolf.conf`. **Die alte conf wird nicht mehr gelesen** –
  Umstellung: MANUAL 2.4.
- **Sysop-Web-GUI: Dashboard** – alle Fenster lassen sich einklappen (Klick auf den Titel oder
  das Dreieck); der Kopf mit Zähler/Status bleibt sichtbar, der Zustand wird im Browser
  gemerkt. „Connection log“ und „Stations (JLOG)“ stehen jetzt im Dashboard (links unter
  Messages) und laden bei jedem Connect/Disconnect neu; die Menüpunkte „Users“, „Stations
  (JLOG)“ und „Connection log“ sind entfallen.
- kisshub 2026.11.01: **modem73** (OFDM-Soundkarten-Modem) als neues Profil `modem73` – der
  kisshub startet modem73 selbst aus `[modem73]` in der `kisshub.conf` (Rufzeichen, Modus,
  Soundkarte, PTT) und beendet es mit Strg+C. Sendezeit, PACLEN, Fenster und T1 berechnet er
  aus dem Modus; zu lange Frames werden verworfen statt von modem73 abgeschnitten.
  Windows-Build von modem73: `tools/modem73`. `kisshub.bat -p modem73`, MANUAL 3.5a.
  Funktest steht aus.
- kisshub 2026.11.01.2: `[modem73] exe` wird schon beim Start geprüft (Ordner der
  `kisshub.conf`, dann PATH); ein Kommentar direkt hinter dem Namen (`modem73.exe; ...`)
  gilt nicht mehr als Teil des Pfads.
- kisshub 2026.10.29: **TNC7multi** (IfD) als neues Profil `tnc7multi` – Drehschalter 1k2/9k6,
  kein Init-Dialog, USB 115200 Bd bzw. RS232 38400 Bd, KISS-Parameter mit den Werten aus dem
  Handbuch (TXDELAY 150 ms, P 64, SlotTime 50 ms). **SMACK** (KISS mit CRC-16): `[tnc] smack`,
  Standard `yes` beim TNC7multi; Frames mit falscher Prüfsumme werden verworfen und gezählt.
  `kisshub.bat -p tnc7multi`, Beschreibung MANUAL 3.3a. Funktest steht aus.
- **Testbed: Werte je Bitrate** (PLANUNG 27.2): `[air.0]`, `[air.1200]`, `[air.9600]` in
  `tbtest.conf` – Kanal, AX.25 und Verhalten der User; `tbtest run --air 9600` nimmt alle Werte
  aus `[air.9600]`. Eigener Client: `tbclient-testbed-<baud>.conf` je Bitrate.

- **Testbed Teil 2** (PLANUNG 27.2): simulierter 1200-Bd-Funkkanal im AXUDP-Weg (gemeinsame
  Frequenz, CSMA, Kollisionen, versteckte Stationen, Verlust je Profil good/medium/poor),
  bis 30 User, eigener Client per `tbclient-testbed.conf`, `tbtest run -t 0` bis Strg+C,
  Kanalstatistik im Bericht.
- **AXUDP mit Sendezeit**: `[axudp] air_baud` / `txdelay_ms` in `tinybox.conf`; im Client
  (2026.10.29) `[tinybox] axudp_air_baud`, `axudp_txdelay_ms`, `axudp_paclen`,
  `axudp_maxframe`, `axudp_t1_sec`, `axudp_n2`. Standard unverändert (ohne Sendezeit).

- **Testbed `tbtest`** (PLANUNG 27): 1–10 simulierte User arbeiten über AXUDP mit einer eigenen
  Test-TinyBox – Terminal-User (tippen Mailbox-Befehle) und Client-User (echter Client-Kern).
  Funktionen `conn`, `send`, `bull`, `read`, `kill`, `info`, `chat`, `img`, wählbar per CLI
  zusammen mit Anzahl User und Dauer. Ende-zu-Ende-Prüfung mit Prüfsummen, Chat-Fan-out,
  Bildvergleich; Bericht mit Zeiten je Funktion. Nichts geht in die Luft (Funk-Attrappe).
  `tbtest.bat init`, dann `tbtest.bat run -u 10 -t 10m`; Beschreibung in `tbtest/README.md`.

- **NanoPi-Deployment** (PLANUNG 26): brocastd schreibt nicht mehr bei jedem Funk-Frame in die
  Datenbank (Major Fix P1, offener Punkt 9). WAL-Journal mit `synchronous=NORMAL`; Empfangslog,
  gehörte Stationen, Sendezeitplan und Seiten-Wiederholungen gehen erst alle `db_flush_sec`
  (neu, Standard 600 s) und beim Beenden auf die Platte, echte Änderungen sofort. Leeres
  `txlog_dir` schaltet das Sendeprotokoll ab. `deploy/install.sh` installiert jetzt auch
  `prcore/`, `brocast/zdict/` und die Client-News (ohne `prcore` startete die TinyBox am NanoPi
  nicht); `build_production.sh` liefert `LICENSE` mit und schließt `kisshub/` und `*.sh` aus.

- Client 2026.10.27.2: läuft der Chat über lokales AXUDP (oder den Telnet-Testport), zeigt die
  Teilnehmerliste für die eigene Station keine Balken und keine Detailansicht, nur „you · axudp“.
  Andere lokale Teilnehmer haben keine Balken, weil die TinyBox für sie nichts mehr sendet;
  angetippt werden kann nur noch, wer Balken hat. Status-Feld `chat_link`.

- TinyBox: **keine Verbindungsqualität für lokale Stationen über AXUDP** (PLANUNG 25). Für eine
  AXUDP-Session wird nichts ermittelt (`linkq.is_local`): keine Balken in „Connected“, die
  Detailseite zeigt nur Verbindungsart, Connect-Zeit und Dauer; kein `%`-Balken im Chat,
  kein Empfangsfenster, `STAT` meldet keine Daten.

- **Feeder-Pi, späte Abholung**: `pi_abholung.py` zieht das Alter einer Datei am Pi von ihrem
  `Valid:` ab, damit ein spät abgeholter Wetterbericht nicht noch 2 h als aktuell gilt;
  schon abgelaufene Bulletins werden nicht zugestellt (nur quittiert). Dauert ein Ausfall länger
  als `--warnen-nach` (Standard 60 min), steht einmal eine `WARNUNG` im Protokoll; `--test`
  zeigt die letzte erfolgreiche Abholung.
- **CR74 – Rauschen als Rufzeichen**: Frames mit ungültigem Adressfeld (Rufzeichen nicht nur
  A–Z/0–9, SSID nicht 0–15) kommen nicht mehr in die Heard-Listen. Ursache: der TNC (TM-D710,
  9600 Bd, offene Rauschsperre) liefert ab und zu Rauschen, bei dem die Prüfsumme zufällig
  stimmt. kisshub 2026.10.27 verwirft sie gleich vom TNC (Zähler `invalid` in Statuszeile und
  Statusabfrage, INFO-Logzeile mit den ersten 32 Bytes), Client 2026.10.27 prüft dasselbe
  (`prcore.ax25.frame.addresses_valid`). TinyBox-Kanalkarte: „Dropped / invalid“.
- TinyBox-Monitor, **HEX-Ansicht**: auch die UI-Frames, die die TinyBox sendet (Baken, Chat),
  zeigen ihre Nutzlast als Hex – auch im AGW-Modus. **Frame-Inspektor**: in der HEX-Ansicht
  öffnet ein Klick auf einen Frame unten eine Leiste mit allen Bytes (Offset, 16 Bytes Hex,
  Text); Adresse, Control, PID und Info farbig, Rufzeichen-Bytes zurückgeschoben lesbar,
  Zeigen auf ein Byte erklärt es (Wert, Bits, SSID-/C-/H-Bit, PID). Esc oder Close schließt.
  `framemon` liefert dazu `raw` (ganzer Frame) und `ctl` (Offset des Control-Felds).

- kisshub 2026.10.26: **RTS/CTS wirklich ausgewertet** (PLANUNG 15). 32-Byte-Stücke, jedes
  ganz aus der Schnittstelle, bevor CTS erneut geprüft wird – nicht mehr nur der Treiber.
  **CTS-Monitor** (2 ms): Statuszeile `CTS low 3x (0.4 s, max 210 ms), writer waits …`, jeder
  Wechsel im DEBUG-Log. Linux meldet, ob der Treiber `CRTSCTS` gesetzt hat. Ein Schreibfehler
  öffnet den Port neu, statt den Sender still zu beenden. Tests in `tests/test_kisshub.py`.
- Client 2026.10.26.2 – AXUDP (PLANUNG 25, Schritt 3): mit `[tinybox] axudp =
  127.0.0.1:10093` (und `axudp_port`) erreicht der Client die Heim-TinyBox am selben PC
  über AXUDP, alle anderen Stationen weiter über Funk – ein Funkgerät für beide. Voller
  Client-Modus mit Bildern und Kompression, Mail-Sync ohne Funkpausen, Chat ohne
  UI-Frames. Kanal-Chip „AXUDP“. Tests `tests/test_tbclient_axudp.py`.
- TinyBox-Monitor (KISS-Modus): **PacLen** `[n]` hinter dem Frametyp bei I- und UI-Frames,
  Knopf **HEX** im Kopf zeigt die Nutzlast als Hex-Bytes statt Text (bleibt gemerkt, APRS-Karte
  dann aus), **Frametypen in festen Farben** (I grün, RR blau, RNR orange, REJ/SREJ rot,
  SABM violett, UA türkis, DISC/DM rosa, UI gelb). `framemon` liefert dazu `len` und `hex`.
- AXUDP (PLANUNG 25, Schritt 2): die TinyBox hat neben dem Funk einen **AXUDP-Port**
  (`[axudp]` in `tinybox.conf`, vorerst nur 127.0.0.1). Darauf läuft das eigene AX.25 –
  auch wenn der Funk über Direwolf/AGW geht – mit Login, Chat, Mail-Sync, Bildern und
  Kompression; UI-Frames bleiben beim Funk. Nur eingetragene Gegenstellen (IP und
  Rufzeichen), Sysop nur von Loopback, dieselbe Station nur einmal. `STATUS` zeigt den
  Port. Der Client folgt mit Schritt 3. Tests `tests/test_axudp_adapter.py`.
- Live-Monitore mit **Millisekunden** (`HH:MM:SS.mmm`): TinyBox-Web-GUI (Monitor und
  Frame-Monitor), Client 2026.10.26 (Monitor), brocastd (Empfangslog; neue Zeilen speichern
  `ts` mit ms, ältere zeigen `.000`).
- AXUDP (PLANUNG 25, Schritt 1): neues Modul `prcore/axudp.py` – AX.25 über UDP im Format von
  BPQ32/LinBPQ, XNet und JNOS (Frame + FCS CRC-16/X.25). Gegenstellen fest als Rufzeichen →
  IP:Port, angenommen wird nur, wenn IP **und** Absender-Rufzeichen zu einer Gegenstelle
  passen. `AxudpEndpoint` hat dieselbe Schnittstelle wie `KissTcpClient`. Noch nicht in
  TinyBox und Client eingebunden (Schritte 2 und 3). Tests `tests/test_axudp.py`.
- kisshub 2026.10.25.3: **RTS/CTS-Flusssteuerung** zum TM-D710 (`[tnc] rtscts`, Standard `yes`
  bei `tm-d710`, sonst `no`). Das Funkgerät bremst den kisshub über CTS, wenn sein
  TNC-Puffer voll ist; geschrieben wird in 64-Byte-Stücken, Strg+C hängt nie. Warnung bei
  CTS länger als 5 s tief, Zähler `cts_waits` / `cts_wait_s` in Status und Statuszeile.
- kisshub 2026.10.25.2: TM-D710 wahlweise mit **1200 oder 9600 Bd** auf dem Funk –
  `[kiss.tm-d710] air_baud = 9600` schickt `HBAUD 9600` an den TNC (bisher fest `HBAUD 1200`).
  Andere Werte werden beim Start abgelehnt. Bei 9600 eigene AX.25-Empfehlung (Fenster 7,
  T1 1,5–15 s, T2 0,5 s). 9600 noch nicht am Funk getestet.
- Update-Hinweis (PLANUNG 24): TinyBox, Client, brocastd und kisshub fragen einmal am Tag bei
  GitHub nach dem neuesten Release (`prcore/release.py`, Cache mit ETag, still ohne
  Internet, nichts wird installiert). Eine Release-Version für das ganze Repo (`RELEASE`).
  TinyBox: Hinweis im Log, bei `STATUS` und in der Web-GUI, dazu genau **ein** Bulletin pro
  Release in TBNEWS (`[update] announce`), Konsolenbefehle `UPDATE` und `UPDATE NEWS`.
  Client 2026.10.25: Banner mit Link. brocastd: Statusseite. kisshub 2026.10.25: Logzeile.
  Neuer Abschnitt `[update]` in allen vier `*.conf.example` (Vorgabe `check = yes`).
- brocast Karussell (PLANUNG 23): **Fehler behoben** – die Alterung (`aging`) griff nie, weil der
  stündliche Sync das Alter zurücksetzte; alte Bulletins liefen dauerhaft alle 30 min. Das Alter
  zählt jetzt ab der Revision bzw. ab `born` (neues Ingest-Feld, TinyBox schickt das
  Bulletin-Datum). Neue Vorgabe `aging = 24:120, 72:360, 168:1440`. Datenbank-Schema 4
  (`pages.rev_t`, wird automatisch nachgezogen).
- TinyBox `[brocast] air_days`: Bulletins nur n Tage nach dem Schreiben über brocast, in der
  Mailbox bleiben sie länger (0 = wie bisher).
- dxfeed live (PLANUNG 16c): „DX jetzt“ (letzte 2 h, nur bei Änderung), „Bänder jetzt“
  (letzte Stunde nach Kontinent der DX-Station, alle Gebiete) und „Neu auf dem Band“
  (seltenes DX, gedrosselt) als eigene, sich selbst ersetzende Bulletins; Aufgabe/Timer
  alle 10 min. Die 24-Stunden-Übersicht läuft gleitend alle 3 Stunden.
- brocast Dictionary v5: `dxsum` kind, path und Spalte qrg; Listener zeigt das Alter der
  DX-Seiten, die Pfad-Matrix und den Neu-Hinweis.
- Feeder-Pi (PLANUNG 22, `feederpi/README.md`): dxfeed und GeoSphere laufen auf einem
  Raspberry Pi (ab Modell 1, Raspberry Pi OS Lite 32-bit) mit systemd; der TinyBox-PC holt die
  Bulletins alle 5 Minuten per SSH in den Eingang (`pi_abholung.py`, eingeschränkter Benutzer
  `abholer`). Neu: `pi_sd_vorbereiten.bat`, `pi_abholung_einrichten.bat`,
  `pi_abholung_entfernen.bat`, `feederpi/install.sh`.
- Benutzerprofil (CR73, PLANUNG 21): Name, Locator, Home-BBS je Rufzeichen in der
  TinyBox. Terminal fragt nach dem Login nach fehlenden Angaben (`[mailbox]
  ask_profile`), Befehle `N`, `NL`, `NH`, `I call`; `/W` im Chat mit Name und Locator;
  Sysop-Web-GUI zeigt die Profile bei den Stationen. Client-Protokoll `PROF`
  (`prof=` im `//OK`, `//PROF`, `//WHOIS`). Client 2026.10.24: Formular „My profile“,
  Einladungsbalken, Teilnehmerliste mit Name, Locator und Entfernung.
- dxfeed: Most-Wanted-Rang wirkt jetzt (Club Log liefert ADIF-Nummern, nicht
  Präfixe); mindestens 10 Stationen auf der brocast-Seite (`brocast_min_rows`);
  Modes aus dem Bandplan auch für Digital-Segmente (DIGI), Region-2-Phonie und FM.
- dxfeed: Bandaktivität zählt dieselben relevanten Spots wie die Stationsliste.
- brocast Dictionary v4: Seitentyp `dxsum` (DX-Zusammenfassung), Listen `band`,
  `mode` und `dxcc` (alle DXCC-Gebiete mit ADIF-Nummer), Feldtyp `rows`,
  Blockart `data` (PLANUNG 16b). dxfeed sendet Stationen und Bandaktivität als
  zwei Bulletins mit je einer Seite in einem Frame (vorher drei Frames); der
  Most-Wanted-Rang findet jetzt auch Gebiete, die Club Log anders schreibt (1A0, IS0 ...).
- dxfeed: Relevanz der DX-Meldungen nach Club Log Most Wanted und Spotterzahl
  (Stufen A/B/C, PLANUNG 16a), neuer Befehl `mw-update`; Tabelle alphabetisch,
  Bandaktivität je Mode mit den anderen Modes namentlich. Das DX-Bulletin trägt
  eine brocast-Seite (nur Stufe A+B); der Listener zeigt sie als Band/Mode-Raster
  mit Heatmap der Bandaktivität.
- Konsole aller vier Programme (TinyBox, tbclient, kisshub, brocastd) einheitlich:
  `[ERROR]` (rot) und `[WARN]` (gelb) vor Fehlern und Warnungen, stehende
  Verbindungen grün, Startzeile hervorgehoben. Farben nur in einem echten
  Konsolenfenster, nicht in Log-Dateien; abschalten mit `[console] color = no`
  oder der Umgebungsvariable `NO_COLOR`.
- tbclient 2026.10.23: übersichtlicher Startblock (Call, Locator, TinyBox,
  Autoconnect, Verbindungsweg, Web-GUI); technische Details nur mit `-v`.
- TinyBox, kisshub und brocastd: Startblock im selben Muster (Beschriftung: Wert),
  Adressen von Web-GUI und Ports als eigene Zeilen; Inhalt unverändert.
- „Nicht erreichbar“ (Direwolf, KISS, TNC) wird nur noch einmal gemeldet, als `[ERROR]`.
- Linux-Startskripte `tinybox.sh`, `tbclient.sh`, `kisshub.sh`, `brocast/brocastd.sh`.

## v1.0.0 – 22.10.2026

Erste öffentliche Version.

**TinyBox** (Mailbox, Version 1.0.0)
- Post und Bulletins mit Rubriken, Suche (`F`), Eingangsordner für automatische Bulletins
- Chat-Boards (`C`) mit einstellbarer Aufbewahrung, auch „live“ ohne Speicherung
- Forwarding als optionales Modul: FBB-ASCII und B1 (komprimiert), Zeitplan,
  HOLD/REL, hierarchische Adressen, BID, R:-Zeilen; mit LinBPQ getestet
- Anbindung über Direwolf (AGW) oder KISS (eigenes AX.25 v2.2 mit SREJ/XID),
  auch über Digipeater; Telnet-Testport für den Betrieb ohne Funk
- Sysop-Konsole (Monitor, `SHUTDOWN`/`RESTART` mit Vorwarnung) und Sysop-Weboberfläche
- Log-Datei pro Tag mit Debug-Komponenten und `LOG BUNDLE` für Fehlerberichte

**TinyBox-Client** (`tbclient`, Version 2026.10.18.7)
- Web-Oberfläche für PC und Handy: Chat, Mailbox mit Offline-Abgleich, Suche
- bis zu 5 Verbindungen gleichzeitig, Terminal für beliebige Stationen, Monitor
- Verbindungslogbuch mit Export als CSV und ADIF
- Bilder im Chat, Post-Hinweis, Neuigkeiten als Bulletin (TBNEWS)

**Dazu**
- kisshub: ein KISS-TNC (PK-232, TM-D710, Direwolf-KISS, VARA FM) für mehrere
  Programme, mit Messung der Verbindungsqualität
- brocast: kompaktes Seitenprotokoll über UI-Frames (Wetter, Warnungen, Bilder)
- dxfeed: tägliche DX-Zusammenfassung als Bulletin
- fwdsim: Testpartner für das Forwarding

Voraussetzung: Python 3.10 oder neuer. Anleitung: `README.md` und `MANUAL.md`.
