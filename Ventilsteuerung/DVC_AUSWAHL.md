# DVC-Auswahl passend zum Anbaugerät

Konzept und Auftrag an die Firmware (ELFMASTER, LOGIBUS-Repo). Stand 2026-12-16.

## Ausgangslage

```
Güllefass-Controller (TC-Client)          Anbaugerät am Güllefass
/data/                                    /data/
  (keine, eine oder mehrere *.dvc)          <eine>.dvc
```

- Das **Anbaugerät** (z. B. Verteiler) hat genau eine DVC-Datei in `/data`.
- Der **Güllefass-Controller** meldet sich als TC-Client am Task Controller an
  und lädt dafür eine DVC-Datei (DDOP) aus seinem `/data`. Dort liegen keine,
  eine oder mehrere DVC-Dateien, z. B. je eine pro möglichem Anbaugerät.
- Ziel: Der Güllefass-Controller nimmt **die DVC, die zum angebauten Gerät
  passt**, und nicht einfach die erste Datei im Verzeichnis.

## Ist-Stand in der Firmware

Quelle: `Application/components/App_TCClient/App_TCClient.cpp`,
Funktion `AppTCC_LoadDvc()`.

- `opendir("/data")` und `readdir`; genommen wird der erste Eintrag, der keine
  Verzeichnis ist und auf `.DVC` endet (Groß-/Kleinschreibung egal).
- Der Code sortiert nicht. Dass es „alphabetisch die erste“ ist, kommt nur
  daher, dass LittleFS v2 die Einträge nach Namen sortiert liefert.
- Nur `/data`, keine Unterordner.
- Keine Datei: Meldung „no files found“, es wird **kein** DDOP geladen, der
  TC-Client kann keinen Objektpool anmelden.
- Aufrufer:
  - `AppTCC_CountSections()` aus `AppTCClientLogin()` (Teilbreiten zählen),
  - `AppTCC_DDOPSet_File()` beim Treiber-Ereignis `IsoEvLoadObjects`
    (parsen mit `DDOPParser`, laden mit `IsoTC_DDLoadOfBinary`).
- Dateiname und Muster sind fest im Code. Es gibt keinen ini-Schlüssel, keine
  Kconfig-Option und keinen 4diac-Baustein dafür.
- Die DVC wird pro Boot genau einmal geladen (statisches Flag `called` in
  `AppTCC_DDOPSet_File`, wird nie zurückgesetzt). Ein Wechsel zur Laufzeit ist
  heute nicht möglich.

Fehler, die beim Umbau gleich mit behoben werden sollen:

- Der Puffer für die Endung (`char[5]`) wird mit `strncpy` ohne
  abschließende 0 befüllt.
- Dateinamen mit weniger als 4 Zeichen ergeben einen negativen Offset.
- Das Ergebnis von `malloc` wird nicht geprüft.
- Die Datei wird zweimal geladen und geparst (CountSections und DDOPSet).

## Soll-Ablauf

1. **Anbaugerät erkennen:** Der Güllefass-Controller findet den File Server
   des Anbaugeräts am Bus (FS-Client, wie in den Übungen 156–159b). Beim
   Start wartet er bis zu 10 s und nimmt danach die Ausweich-DVC. Kommt später
   der Address Claim eines Anbaugeräts herein, beginnt der Ablauf neu, und der
   Controller wechselt die DVC zur Laufzeit.
2. **Prüfsumme vergleichen:** Er holt die Prüfsumme der DVC des Anbaugeräts
   (siehe [Prüfsumme](#prüfsumme)) und vergleicht sie mit der Prüfsumme der
   DVC, die er sich zum ISOBUS NAME dieses Anbaugeräts gemerkt hat.
   - **Gleiche Prüfsumme gefunden:** Diese lokale Datei wird genommen. Es wird
     **nichts übertragen**.
   - **Keine gleiche Prüfsumme:** weiter mit Schritt 3.
3. **Nur übertragen, wenn neuer:** Er vergleicht die DVC des Anbaugeräts mit
   der lokalen DVC, die er sich zum ISOBUS NAME dieses Anbaugeräts gemerkt hat
   (siehe [Vergleichskriterium](#vergleichskriterium-isobus-name-des-anbaugeräts)).
   - **Anbaugerät neuer** oder lokal keine DVC für dieses Gerät: Datei per
     FsGet holen, unter einem temporären Namen ablegen, Prüfsumme der
     übertragenen Datei nachrechnen und erst dann die alte Datei ersetzen.
     Bricht die Übertragung ab, bleibt die alte Datei gültig.
   - **Lokale DVC gleich alt oder neuer:** nichts übertragen, die lokale wird
     genommen, und das wird als Warnung geloggt.
4. **Laden und anmelden:** Teilbreiten zählen und DDOP laden aus **derselben**
   Datei, einmal geparst.

### Prüfsumme

ISO 11783-13 kennt keinen Befehl, der eine Prüfsumme liefert. Der Client
kommt nur über Lesen an den Inhalt. Damit der Vergleich ohne Übertragung der
ganzen Datei geht, gibt es diese Möglichkeiten (offene Frage 7):

- **Begleitdatei** auf dem Anbaugerät, z. B. `<name>.dvc.sha256` (oder
  CRC32). Sie ist klein und wird per FsGet oder FsRead gelesen. Sie muss beim
  Ablegen der DVC mit erzeugt werden.
- **Structure Label und Localization Label** aus dem Device-Objekt am Anfang
  des DDOP, per FsRead nur die ersten Bytes. Das ist keine echte Prüfsumme,
  aber im Standard genau als Änderungskennung gedacht.
- **Größe und Datum aus FsDir** als Vorprüfung. Allein reicht das nicht, weil
  Datum und Uhrzeit beim Kopieren verloren gehen können.

Lokal rechnet der Güllefass-Controller die Prüfsummen seiner eigenen Dateien
selbst und speichert sie zwischen, damit nicht bei jedem Start alles neu
gelesen wird.

### „Neuer“

Noch festzulegen (offene Frage 8): Datum aus FsDir, Software-Version im
Device-Objekt oder eine Versionsnummer im Dateinamen.

### Fälle

| Lokal zum NAME des Anbaugeräts | Prüfsumme gleich | Prüfsumme anders, Anbaugerät neuer | Prüfsumme anders, lokal gleich alt oder neuer |
|---|---|---|---|
| `<NAME>.dvc` vorhanden | lokale nehmen, nichts übertragen | übertragen, ersetzen, nehmen | lokale nehmen, Warnung |
| keine DVC zu diesem NAME | – | übertragen, ablegen, nehmen (offene Frage 2) | – |

| Kein Anbaugerät oder kein File Server erreichbar | |
|---|---|
| keine DVC lokal | kein DDOP, Fehlermeldung wie heute |
| eine DVC lokal | diese (Verhalten wie heute) |
| mehrere DVC lokal | die **Ausweich-DVC** (z. B. Prallkopf), siehe Frage 3 |

Jede Entscheidung wird geloggt: welche Dateien gefunden wurden, welche
Kennung das Anbaugerät hat und welche Datei warum genommen wurde.

## Vergleichskriterium: ISOBUS NAME des Anbaugeräts

Der Güllefass-Controller merkt sich jede DVC über den **vollen ISOBUS NAME**
(64 Bit, ISO 11783-5, inklusive Identity Number) des Anbaugeräts, von dem sie
stammt. Baugleiche Geräte mit anderer Seriennummer bekommen also jeweils eine
eigene Datei. Der NAME kommt aus
dem Address Claim des Anbaugeräts. Er ist eindeutig, weil er die
Identity Number (Seriennummer) und den Hersteller-Code enthält.

Vorschlag zur Ablage (offene Frage 1):

- Dateiname aus dem NAME in Hex, z. B. `/data/A00086000C2004E8.dvc`. Die Datei
  ist damit ohne weitere Tabelle zu finden.
- Zusätzlich speichert der Controller zu jeder Datei ihre Prüfsumme und ihren
  Stand (Datum oder Version), z. B. in `/data/dvc_index.ini` oder als
  Begleitdatei `<NAME>.dvc.sha256`.

Ablauf mit NAME:

1. Address Claim des Anbaugeräts empfangen → NAME bekannt.
2. Lokal `<NAME>.dvc` suchen.
3. Prüfsumme vergleichen wie im Soll-Ablauf. Bei gleicher Prüfsumme nichts
   übertragen.
4. Bei anderer Prüfsumme und neuerem Stand am Anbaugerät: übertragen und unter
   `<NAME>.dvc` ablegen.

Bestand: Bis zu 10 DVC-Dateien liegen nebeneinander in `/data`, eine je
Anbaugerät. Ältere DVCs mit alten Namen bleiben liegen. Hat dasselbe Gerät
eine neuere Datei, wird seine Datei überschrieben, und es entsteht keine
zweite.

Hinweis: Ein Anbaugerät mit neuer Identity Number (z. B. Steuergerät
getauscht) gilt als neues Gerät und bekommt eine eigene Datei.

## Offene Fragen

1. **Ablage nach NAME:** ~~voller NAME oder ohne Identity Number?~~
   Entschieden (Franz, 2026-12-16): **voller NAME**, inklusive Identity
   Number. Vorhandene DVCs mit alten Namen **bleiben liegen**. Es können bis
   zu **10 DVC-Dateien** liegen, eine je Anbaugerät. Hat dasselbe Gerät eine
   neuere Datei, wird seine Datei **überschrieben**. Noch offen: Dateiname
   `<NAME hex>.dvc` oder ein Index NAME → Dateiname? Was passiert beim
   11. Anbaugerät (älteste bzw. am längsten nicht benutzte Datei löschen oder
   ablehnen)? Zählen die alten Dateien in die 10 mit?
2. **Keine passende DVC auf dem Güllefass:** Nach dem Soll-Ablauf wird die
   DVC des Anbaugeräts übertragen. Gilt das immer, oder nur für bestimmte
   Geräte (Hersteller-Code)?
3. **Mehrere DVC, kein Anbaugerät erreichbar:** Entschieden (Franz,
   2026-12-16): Es gilt eine **Ausweich-DVC**, z. B. für den Prallkopf, also
   das Güllefass ohne eigenes Anbaugerät mit File Server. Noch offen: Woran
   erkennt die Firmware die Ausweich-DVC (fester Dateiname wie
   `default.dvc`, oder ein ini-Schlüssel mit dem Dateinamen)? Zählt sie in die
   10 Dateien mit? Was gilt, wenn sie fehlt?
4. **Wartezeit:** Entschieden (Franz, 2026-12-16): Beim Start wartet der
   Güllefass-Controller **bis zu 10 s** auf den File Server des Anbaugeräts.
   Kommt keiner, meldet er sich mit der Ausweich-DVC am TC an. Wird später
   ein Anbaugerät angesteckt (sein **Address Claim kommt herein**), startet
   die Auswahl erneut. Noch offen: Woran erkennt die Firmware, dass der neue
   Teilnehmer ein Anbaugerät mit File Server ist und nicht irgendein anderes
   Steuergerät (Funktion im NAME, FS-Statusmeldung)?
5. **Wechsel zur Laufzeit:** Folgt aus Frage 4 und gehört damit in den
   **ersten Schritt**. Wenn ein Anbaugerät nach dem Start angesteckt wird,
   muss die Firmware von der Ausweich-DVC auf die DVC des Geräts wechseln.
   Dafür muss sie das Flag `called` zurücksetzen, die Teilbreiten neu zählen
   und den Pool über die TC-Treiber-API neu anmelden. Noch offen: Was passiert,
   wenn das Anbaugerät wieder abgesteckt wird (zurück zur Ausweich-DVC oder
   die aktuelle DVC behalten)? Darf der Wechsel während eines laufenden
   Auftrags am TC passieren?
6. **Wo entscheiden:** ganz in der Firmware, oder liefert ein 4diac-Baustein
   (z. B. im `isobus_fs`-Umfeld) den Dateinamen an die Firmware? Ein neuer
   Baustein bräuchte neue ELFs.
7. **Prüfsumme:** Begleitdatei (welcher Algorithmus: SHA-256 oder CRC32), die
   Labels aus dem DDOP oder beides?
8. **„Neuer“:** woran gemessen (Datum, Software-Version im DDOP,
   Versionsnummer im Namen)?

## Abgrenzung

- Die Konformität des FS-Clients ist nicht getestet (der AEF-Lauf prüfte nur
  den Server). Dieser Ablauf hängt am Client.
- Das Konzept ist generisch und gilt für jede Kombination aus TC-Client und
  Anbaugerät mit eigener DVC, nicht nur für das Güllefass.
