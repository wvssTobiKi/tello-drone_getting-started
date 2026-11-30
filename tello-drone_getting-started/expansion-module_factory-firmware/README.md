# Zusatzmodul: Werks-Firmware wiederherstellen

Stand: 30.11.2026, erprobt in Alanya mit Arduino IDE 2 unter Windows: Das Display zeigt danach wieder Herz, Pfeil und Text.

## Wann brauche ich das?

Display, LED oben und Abstandssensor (`EXT mled …`, `EXT led …`, `EXT tof?`) funktionieren nur mit der Werks-Firmware auf dem ESP32 des Zusatzmoduls. Wurde dort eigener Code geflasht (auch ein leerer Sketch), passiert Folgendes:

- Das Display bleibt dunkel.
- Python meldet auf jeden `EXT`-Befehl `unknown command: keepalive`.
- Fliegen (`takeoff`, `land`, `move_…`) funktioniert weiterhin.

## Was brauche ich?

- Arduino IDE (getestet mit Version 2)
- USB-Treiber für das Modul: am einfachsten über Mind+ (*Connect Device → install serialport driver*)
- Die RMTT-Bibliothek von DJI: liegt hier als `RMTT_Libs.zip`, Original auf https://github.com/RoboMaster/RMTT_Libs
- Micro-USB-Kabel

## Schritte

1. **Board-Paket installieren:** *Werkzeuge → Board → Boardverwalter*, nach `esp32` (Espressif Systems) suchen und **Version 1.0.6** wählen, nicht die neueste.
   Grund: Die Bibliothek ist von 2021 und nutzt `ledcSetup`/`ledcAttachPin`, die ab Version 3 fehlen. 2.0.17 sollte auch gehen.
2. **Bibliothek einbinden:** *Sketch → Bibliothek einbinden → .ZIP-Bibliothek hinzufügen …* → `RMTT_Libs.zip`, danach die IDE neu starten.
3. **Einstellungen unter *Werkzeuge*:**

   | Einstellung | Wert |
   | --- | --- |
   | Board | ESP32 Dev Module |
   | CPU Frequency | 160 MHz |
   | Flash Size | 2MB (16Mb) – das Modul hat nur 2 MB |
   | Flash Mode | DIO |
   | Flash Frequency | 40 MHz |
   | Partition Scheme | Minimal (1.3MB APP/700KB SPIFFS) |
   | Upload Speed | 115200 |
   | Port | COM-Port des Moduls |

4. **Sketch hochladen:** *Datei → Beispiele → RMTT_Libs → default*, dann *Hochladen*.
5. **Testen:** Drohne einschalten (WLAN heißt wieder `RMTT-…`) und in Thonny:

   ```python
   from djitellopy import Tello
   tello = Tello()
   tello.connect()
   print(tello.send_command_with_return("EXT mled s r A"))   # red A on the display
   tello.end()
   ```

   Auf dem Display muss ein rotes A erscheinen.

## Alternativen

- **Mind+** (DFRobot): Online-Modus → *Extensions* → Board *RoboMaster TT(ESP32)* → COM-Port wählen → *Restore device initial settings*. Lief bei uns unzuverlässig.
- **RM Assistant** (DJI Education Hub): offizielles Update-Werkzeug für das Zusatzmodul, nicht ausprobiert.

## Hinweis: „unknown command: keepalive“ bleibt

Auch mit Werks-Firmware schickt das Zusatzmodul zwischendurch von sich aus `unknown command: keepalive`. `djitellopy2` hält diese Nachricht sonst für die Antwort auf den nächsten Befehl, und alle folgenden Antworten verrutschen um eine Stelle (z. B. bekommt `land` erst `unknown command: keepalive`, beim zweiten Versuch `matrix ok`).

`example-codes/4_Display-Remote-Control/Simple-Remote-Control_Display.py` filtert diese Nachrichten direkt nach `tello = Tello()` heraus (Klasse `IgnoreKeepalive`). Eigene Programme mit Display-, LED- oder Sensorbefehlen sollten diese Zeilen übernehmen.
