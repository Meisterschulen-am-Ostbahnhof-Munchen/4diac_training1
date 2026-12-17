# DVC-Auswahl passend zum Anbaugerät

Konzept und Auftrag an die Firmware (ELFMASTER, LOGIBUS-Repo). Stand 2026-12-17.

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
   - **Prüfsumme nicht identisch** oder lokal keine DVC für dieses Gerät:
     weiter mit Schritt 3.
3. **Übertragen:** Die DVC am Anbaugerät gilt als die neuere, sobald ihre
   Prüfsumme nicht mit der lokalen übereinstimmt (siehe [„Neuer“](#neuer)).
   Datei per FsGet holen, unter einem temporären Namen ablegen, Prüfsumme der
   übertragenen Datei nachrechnen und erst dann die alte Datei ersetzen.
   Bricht die Übertragung ab, bleibt die alte Datei gültig.
4. **Laden und anmelden:** Teilbreiten zählen und DDOP laden aus **derselben**
   Datei, einmal geparst.

### Prüfsumme

ISO 11783-13 kennt keinen Befehl, der eine Prüfsumme liefert. Der Client
kommt nur über Lesen an den Inhalt.

**Hindernis (laut ELFMASTER):** Der logiBUS-File-Server gibt nicht `/data`
frei, sondern nur `/data/fs` (Volume `\\LOGIBUS\`, `IsoFileServer.cpp`,
`kRoot "/data/fs"`). Die DVC des Anbaugeräts und das Libs-Manifest liegen
direkt in `/data`. Ein fremder FS-Client sieht also keins von beiden. Ganz
`/data` freizugeben kommt nicht in Frage, weil dann `wlan.ini`
(Passwörter), `functionalities.ini` und die ELFs über den Bus lesbar und
schreibbar wären.

**Vorschlag: DVC-Info in `/data/fs`, von der Firmware des Anbaugeräts
erzeugt.**

Das Anbaugerät legt beim Boot und immer dann, wenn sich seine DVC ändert,
zwei Dateien im freigegebenen Bereich ab:

```
\\LOGIBUS\DVC\DVC.JSON    → /data/fs/DVC/DVC.JSON
\\LOGIBUS\DVC\<name>.DVC  → /data/fs/DVC/<name>.DVC   (Kopie der aktiven DVC)
```

```json
{ "format": 1, "file": "SCHLAUCH.DVC", "size": 4711, "sha256": "3f9a…" }
```

- Fester Name, keine Suche nötig. 8.3-Namen in Großbuchstaben, damit auch
  ältere FS-Clients sie lesen können.
- Weil die Firmware die Datei selbst aus der aktiven DVC erzeugt, stimmt sie
  immer, egal ob die DVC per Deploy, FTP oder Web-Client kam. Ein Abgleich
  mit dem Libs-Manifest entfällt.
- Ablauf beim Güllefass-Controller:
  1. `DVC.JSON` per FsGet holen (unter 200 Bytes).
  2. `sha256` mit der im Verzeichnis gespeicherten Prüfsumme zu diesem NAME
     vergleichen. Sind sie gleich, wird nichts weiter übertragen.
  3. Sonst die DVC holen, SHA-256 über die übertragene Datei rechnen und mit
     `DVC.JSON` vergleichen. Stimmt sie nicht, wird die Datei verworfen und
     die alte bleibt gültig.
- **Kein `DVC.JSON`** (fremdes Anbaugerät): Es wird **nichts übertragen**
  (Franz, 2026-12-17, Frage 12). Es gilt die lokale DVC zu diesem NAME oder
  die Ausweich-DVC.
- Die Kopie zählt gegen das Kontingent von `/data/fs`.

Die Firmware hat alles, was dafür nötig ist: cJSON (wird vom ELF-Loader
benutzt) und SHA-256 über PSA Crypto (`sha256_buf()` in
`elf_libs_loader.c`). Auf dem P4 mit ECC-PSRAM muss über einen 4-KB-Puffer
im internen RAM gerechnet werden, wie der Loader es tut.

**Pflicht: DVC im Libs-Manifest** (Franz, 2026-12-16, „auf alle Fälle“).
Das Deploy nimmt die DVC des Geräts immer in `files[]` des Libs-Manifests
auf. Die Hash-Anzeige im Web-File-Server zeigt dann, ob die DVC auf dem Gerät
zum Deploy passt.

- Umsetzung in training1: `make_4diac_training1_deploy.py` übergibt an
  `build_libs_manifest()` alle Dateien, die es für den Knoten hochlädt
  (`NODE_BASES`). Steht die DVC in `NODE_BASES`, landet sie automatisch in
  `files[]`. Heute erzeugt das Deploy das Manifest aber nur, wenn das
  `.fboot` ELF-Libs braucht. Damit die DVC auf jeden Fall drinsteht, muss das
  Manifest auch ohne ELF-Libs erzeugt werden. `libs[]` bekommt dann die
  Grundausstattung, weil der Loader nur **ein** `*.libs.json` liest und ein
  leeres `libs[]` die Grundausstattung verdrängen würde. Umgesetzt in PR #472.
- Der Loader prüft `files[]` beim Boot nur syntaktisch (Name ohne Pfad,
  unter 48 Zeichen, `sha256` mit 64 Zeichen) und liest die Dateien nicht.
  Eine später getauschte DVC hindert FORTE also nicht am Start.
- Ein **ungültiger** Eintrag oder eine falsche `manifest_sha256` macht das
  ganze Manifest ungültig, und dann **startet FORTE gar nicht**
  (`main.c` ruft `forte_main()` nur bei `ESP_OK` auf). Der Eintrag
  muss also exakt stimmen.
- `libs[]` und `files[]` zusammen höchstens 64 Einträge, das Manifest
  höchstens 64 KB.

Verworfen:

- **Libs-Manifest direkt lesen:** liegt in `/data`, über den Bus nicht
  erreichbar.
- **Deploy legt die Info-Datei ab statt der Firmware:** stimmt nicht mehr,
  sobald die DVC anders ausgetauscht wird.
- **Zweites Volume nur zum Lesen:** mehr Aufwand im FS-Kern.
- **Structure Label und Localization Label:** keine echte Prüfsumme.

### „Neuer“

Entschieden (Franz, 2026-12-16): **„Neuer“ heißt: Prüfsumme nicht
identisch.** Datum, Version oder Dateiname werden nicht ausgewertet. Die DVC
am Anbaugerät gewinnt immer, auch wenn die lokale Kopie jünger wäre. Das
Anbaugerät ist damit die Quelle der Wahrheit für seine eigene DVC.

### Fälle

| Lokal zum NAME des Anbaugeräts | Prüfsumme identisch | Prüfsumme nicht identisch |
|---|---|---|
| DVC zum NAME im Verzeichnis | lokale nehmen, nichts übertragen | übertragen, ersetzen, nehmen |
| keine DVC zu diesem NAME | – | übertragen, ablegen, nehmen |

Übertragen wird nur, wenn der Filter im 4diac-Projekt das Anbaugerät zulässt.
Sonst nimmt der Controller die lokale DVC zu diesem NAME, falls vorhanden,
und andernfalls die Ausweich-DVC.

| Anbaugerät abgesteckt (Adresse weg oder FS-Status etwa 6 s aus) | |
|---|---|
| kein Auftrag am TC aktiv | Rückfall auf die Ausweich-DVC |
| Auftrag aktiv | Rückfall merken, ausführen, sobald der Auftrag endet |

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
eigene Datei.

Maßgeblich ist der NAME des Steuergeräts (CF), das den **File Server**
betreibt. Erkannt wird es so: Nach einem Address Claim wartet der Controller
bis zu etwa 3 s auf die **FS-Statusmeldung** dieses Teilnehmers (PGN 0xAB00,
Funktion 0x00, alle 2 s). Die Funktion im NAME allein reicht nicht, weil der
File Server auf einem anderen CF sitzen kann als der Working-Set-Master des
Anbaugeräts.

### Verzeichnis NAME → Dateiname

Entschieden (Franz, 2026-12-16): Der Controller führt ein **Verzeichnis**,
statt den Dateinamen aus dem NAME zu bilden. Vorschlag `/data/dvc_index.ini`:

```ini
[A00086000C2004E8]          ; voller NAME in Hex
file    = Schleppschlauch_24m.dvc
sha256  = 3f9a…              ; Prüfsumme der lokalen Datei
used    = 2026-12-16T07:40   ; zuletzt benutzt

[fallback]
file    = Prallkopf.dvc
```

- Die DVC-Dateien behalten lesbare Namen, in der Regel den Namen vom
  Anbaugerät. Kommt dieser Name schon für einen anderen NAME vor, hängt der
  Controller ein Suffix an.
- Das Verzeichnis wird über einen temporären Namen geschrieben und dann
  umbenannt, damit es bei Stromausfall nicht halb geschrieben bleibt.
- Dateien ohne Eintrag (alte DVCs) bleiben liegen und werden nicht gelöscht.

Ablauf mit NAME:

1. Address Claim und FS-Statusmeldung des Anbaugeräts empfangen → NAME
   bekannt.
2. Im Verzeichnis nachsehen, welche Datei zu diesem NAME gehört.
3. Prüfsumme vergleichen wie im Soll-Ablauf. Bei gleicher Prüfsumme nichts
   übertragen.
4. Bei nicht identischer Prüfsumme: übertragen, die
   Datei dieses NAME überschreiben bzw. neu anlegen, Verzeichnis
   nachführen.

Bestand: Mehrere DVC-Dateien liegen nebeneinander in `/data`, eine je
Anbaugerät. Üblich sind bis zu 10, eine feste Grenze gibt es aber nicht: ein
11. oder weiteres Anbaugerät ist kein Problem, solange der Flash nicht voll
ist. Ältere DVCs mit alten Namen bleiben liegen. Hat dasselbe Gerät eine
neuere Datei, wird seine Datei überschrieben, und es entsteht keine zweite.

Flash voll: Vor jeder Übertragung prüft der Controller den freien Platz im
LittleFS (Dateigröße aus FsDir plus Reserve für die temporäre Datei und das
Verzeichnis). Reicht er nicht, löscht er die DVC mit dem ältesten `used`
aus dem Verzeichnis, nie die Ausweich-DVC und nie die gerade aktive DVC.
Reicht es dann immer noch nicht, bleibt alles, wie es ist: Der Controller
nimmt die vorhandene DVC zu diesem NAME (oder die Ausweich-DVC) und meldet
den Fehler im Log.

### Ausweich-DVC

Die Ausweich-DVC (z. B. Prallkopf) steht im Verzeichnis im Abschnitt
`[fallback]`. Die Firmware bestimmt sie so:

1. **Eintrag `[fallback] file = …`** in `dvc_index.ini`, wenn die Datei
   existiert.
2. **Umstieg (erster Start mit der neuen Firmware, noch kein Verzeichnis):**
   Die Firmware wählt die DVC nach der bisherigen Regel (erste `*.dvc` in
   `/data`), legt das Verzeichnis an und trägt diese Datei als `[fallback]`
   ein. Vorhandene Maschinen mit genau einer DVC verhalten sich damit wie
   heute, ohne dass jemand etwas einstellen muss.
3. **Eintrag fehlt oder Datei gelöscht:** wieder die bisherige Regel, aber
   nur unter den Dateien, die keinem NAME zugeordnet sind. Der Fund wird als
   neue `[fallback]` eingetragen und im Log gemeldet.
4. **Keine solche Datei:** kein DDOP, Fehlermeldung wie heute.

Ändern lässt sich die Ausweich-DVC, indem man den Eintrag im Verzeichnis
umschreibt (z. B. per Web-Client oder per FTP/File Server auf `/data`). Ein
Bedienweg am VT kann später dazukommen. Die Ausweich-DVC wird nie
automatisch gelöscht oder überschrieben.

Hinweis: Ein Anbaugerät mit neuer Identity Number (z. B. Steuergerät
getauscht) gilt als neues Gerät und bekommt eine eigene Datei.

## Filter im 4diac-Projekt

Entschieden (Franz, 2026-12-16): Welche Anbaugeräte ihre DVC an den
Güllefass-Controller übertragen dürfen, wird im **4diac-Projekt** festgelegt,
nicht in der Firmware. Stand heute ist nur HR Agrartechnik zugelassen
(`isobus::pgn::M_HR_AGRARTECHNIK` = 1116).

Entschieden (Franz, 2026-12-16): ein neuer Baustein `TC_DVC_SOURCE` in einer
**eigenen Bibliothek** `isobus_tc_dvc-1.0.0` (Paket `isobus::tc_dvc`, FORTE-Modul
`isobus_tc_dvc`), nicht in `isobus_TC-3.0.0`. Abhängigkeiten: `core`,
`isobus_pgn` (für `NAMEFIELD_T`).

| Eingang | Typ | Bedeutung |
|---|---|---|
| `QI` | BOOL | Filter aktiv |
| `NAME_n` | `isobus::pgn::NAMEFIELD_T` | erlaubter NAME, n = 1…4 |
| `MASK_n` | `isobus::pgn::NAMEFIELD_T` | welche Felder von `NAME_n` geprüft werden |

- NAME und Maske funktionieren wie bei den Übungen 157–159b
  (`FS_ADD_LOGIBUS` / `FS_FLT_LOGIBUS` in `FileServer.gcf`). Für HR
  Agrartechnik wird nur `wManufCode` geprüft, die übrigen Felder sind
  maskiert.
- Ein Anbaugerät ist zugelassen, wenn sein NAME zu mindestens einem
  aktiven Paar passt.
- **Ohne Baustein oder mit `QI = FALSE` überträgt die Firmware nichts.**
  Sie nimmt dann nur DVCs, die schon lokal im Verzeichnis stehen, sonst die
  Ausweich-DVC.
- Der Baustein übergibt den Filter bei `INIT` an die Firmware. Ändert sich der
  Filter, gilt er ab dem nächsten Address Claim.

**Neue Bibliothek:** `isobus_tc_dvc-1.0.0` braucht eigene ELFs
(`elf/riscv32`, `elf/xtensa`), einen Eintrag in `LIB_VERSIONS` der
Deploy-Skripte und in `lib_sync.toml`-Zielen, sobald sie ausgeliefert wird. Die
Firmware braucht eine Host-Funktion, die den Filter entgegennimmt. ELFs und
Host-Funktion macht ELFMASTER, den `.fbt` schreibe ich in training1.

## Wechsel zur Laufzeit: Neustart des TC-Clients

Entschieden mit ELFMASTER (2026-12-16): gehört in den **ersten Schritt**,
und zwar als **Neustart des TC-Clients**, nicht als Austausch im laufenden
Betrieb (Hot-Swap). Der Grund: Der Hauptfall ist, dass das Anbaugerät nach
dem Traktor eingeschaltet wird. Ohne Wechsel bliebe dann die Ausweich-DVC
aktiv.

Was der CCI-TC-Treiber bietet (laut ELFMASTER, aus den API-Headern):

- Eine Client-Instanz lässt sich schließen. Danach kann für denselben
  Working-Set-Master eine neue angelegt werden. Diese meldet sich neu an und
  fordert den Pool wieder über dasselbe Ereignis wie beim Boot an
  (`IsoEvLoadObjects`). Dort wird die neue DVC übergeben.
- Ein Nachladen im laufenden Pool gibt es nur für die DVC/DVP-Objekte
  (Sprache/Einheiten), nicht für einen Pool mit anderer Struktur.

Ablauf des Wechsels (Zustandsautomat in `App_TCClient.cpp`):

1. Neue DVC bestimmen (siehe Soll-Ablauf) und **einmal** parsen.
2. Läuft am TC ein Auftrag (Statusabfrage „Task aktiv“ im Treiber), den
   Wechsel als *ausstehend* merken und erst ausführen, wenn kein Auftrag mehr
   läuft, sonst beim nächsten Boot. Eine Abmeldung mitten im Auftrag sieht der
   TC als Verbindungsabbruch, Summen und Teilbreitenzustände können verloren
   gehen.
3. TC-Client schließen und warten, bis er abgemeldet ist (läuft asynchron).
4. Flag `called` zurücksetzen, Teilbreiten aus der neuen DVC übernehmen,
   Versionsmeldung (Anzahl Teilbreiten) und SC-Diagnose nachführen.
5. Neue Client-Instanz anlegen. Schlägt das fehl, solange die alte noch
   nicht abgemeldet ist, erneut versuchen.
6. Beim Ereignis `IsoEvLoadObjects` den neuen Pool laden. Der TC sieht ein
   anderes Structure Label und übernimmt den neuen Pool.

Entprellen: Jeder Wechsel lässt den TC den Pool neu hochladen oder
aktivieren, und reale TCs brauchen dafür einige Sekunden. Deshalb keine
schnellen Wechsel hin und her.

Anbaugerät weg: Verliert der Teilnehmer seine Adresse oder bleibt die
FS-Statusmeldung etwa 6 s aus, gilt das Anbaugerät als weg. Ob dann zur
Entschieden (Franz, 2026-12-16): **Rückfall auf die Ausweich-DVC**, auf dem
gleichen Weg (Neustart des TC-Clients). Läuft gerade ein Auftrag, wird der
Rückfall wie jeder Wechsel gemerkt und ausgeführt, sobald der Auftrag endet.

Test: mit echten Terminals (CCI 1200 und mindestens ein weiteres).

## Offene Fragen

1. **Ablage nach NAME:** ~~voller NAME oder ohne Identity Number?~~
   Entschieden (Franz, 2026-12-16): **voller NAME**, inklusive Identity
   Number. Vorhandene DVCs mit alten Namen **bleiben liegen**. Es können bis
   zu **10 DVC-Dateien** liegen, eine je Anbaugerät. Hat dasselbe Gerät eine
   neuere Datei, wird seine Datei **überschrieben**. Ablage über ein
   **Verzeichnis NAME → Dateiname** (entschieden 2026-12-16). Das 11. und
   jedes weitere Anbaugerät ist kein Problem, solange der Flash nicht voll
   ist (Franz, 2026-12-16). Bei vollem Flash siehe Bestand.
2. **Von welchen Anbaugeräten wird übertragen?** Entschieden (Franz,
   2026-12-16): Nur von Anbaugeräten, die der Filter im 4diac-Projekt zulässt.
   Heute ist das nur HR Agrartechnik (Hersteller-Code 1116). Der Filter steht
   **nicht fest in der Firmware**, sondern ist frei im 4diac-Projekt
   konfigurierbar (siehe [Filter im 4diac-Projekt](#filter-im-4diac-projekt)).
3. **Mehrere DVC, kein Anbaugerät erreichbar:** Entschieden (Franz,
   2026-12-16): Es gilt eine **Ausweich-DVC**, z. B. für den Prallkopf, also
   das Güllefass ohne eigenes Anbaugerät mit File Server. Erkannt wird
   sie über den Eintrag `[fallback]` im Verzeichnis, mit Umstieg und Ersatz
   nach der bisherigen Regel (siehe
   [Ausweich-DVC](#ausweich-dvc), genehmigt von Franz 2026-12-16).
4. **Wartezeit:** Entschieden (Franz, 2026-12-16): Beim Start wartet der
   Güllefass-Controller **bis zu 10 s** auf den File Server des Anbaugeräts.
   Kommt keiner, meldet er sich mit der Ausweich-DVC am TC an. Wird später
   ein Anbaugerät angesteckt (sein **Address Claim kommt herein**), startet
   die Auswahl erneut. Erkannt wird ein Anbaugerät mit File Server an seiner
   FS-Statusmeldung (siehe Vergleichskriterium).
5. **Wechsel zur Laufzeit:** Entschieden mit ELFMASTER (2026-12-16): im
   ersten Schritt, als Neustart des TC-Clients, während eines laufenden
   Auftrags gesperrt (siehe
   [Wechsel zur Laufzeit](#wechsel-zur-laufzeit-neustart-des-tc-clients)).
   Beim Abstecken: Rückfall auf die Ausweich-DVC (Franz, 2026-12-16), bei
   laufendem Auftrag verzögert.
6. **Wo entscheiden:** Entschieden (Franz, 2026-12-16): **Baustein.** Ein
   4diac-Baustein liefert die Konfiguration (Filter, siehe
   [Filter im 4diac-Projekt](#filter-im-4diac-projekt)). Der Ablauf selbst
   (Auswahl, Prüfsumme, Übertragung, Neustart des TC-Clients) liegt in der
   Firmware. Neuer FB-Typ → neue ELFs. Noch offen: Name und Bibliothek des
   Bausteins: `TC_DVC_SOURCE` in der eigenen Bibliothek `isobus_tc_dvc-1.0.0`
   (entschieden 2026-12-16).
7. **Prüfsumme:** Das Libs-Manifest liegt in `/data` und ist über den Bus
   nicht erreichbar. Vorschlag: Die Firmware des Anbaugeräts legt
   `\\LOGIBUS\DVC\DVC.JSON` (Datei, Größe, SHA-256) und eine Kopie der
   aktiven DVC in `/data/fs` ab (siehe [Prüfsumme](#prüfsumme)). Genehmigt
   von Franz 2026-12-16. Die DVC steht außerdem auf jeden Fall in
   `files[]` des Libs-Manifests (entschieden 2026-12-16).
8. **„Neuer“:** Entschieden (Franz, 2026-12-16): Prüfsumme nicht identisch.
9. **Aktive DVC auf dem Anbaugerät** (Rückfrage Q3 von ELFMASTER):
   Entschieden (Franz, 2026-12-17): Ein Anbaugerät hat im Normalfall **nur
   eine DVC**. Mehrere DVCs gibt es nur auf dem Güllefass-Controller. Liegen
   auf dem Anbaugerät doch mehrere, gilt die **alphabetisch erste**. Sie wird
   in `DVC.JSON` eingetragen, nach `\\LOGIBUS\DVC\` kopiert und zum
   Güllefass übertragen. Das entspricht der bisherigen Regel in
   `AppTCC_LoadDvc()`, nur mit fester Sortierung statt Readdir-Reihenfolge.
10. **Filter fehlt beim Boot** (Rückfrage Q4 von ELFMASTER): FORTE startet
    oft erst nach den 10 s, der Filter aus `TC_DVC_SOURCE` fehlt dann bei der
    ersten Auswahl. Ein `INIT` mit geändertem Filter prüft die schon bekannten
    Anbaugeräte sofort neu. Zusätzlich (Franz, 2026-12-17): eine **Boot-Zeit
    wie beim VT**, im NVS gespeichert. Vorschlag zur Umsetzung:
    - Die Firmware misst bei jedem Boot die Zeit vom Start bis zum ersten
      `INIT` von `TC_DVC_SOURCE` und speichert sie im NVS (z. B. Schlüssel
      `dvc_boot_ms`).
    - Beim nächsten Boot wartet die Auswahl so lange auf das `INIT`, höchstens
      aber 60 s. Ohne gespeicherten Wert gelten die 10 s.
    - Kommt bis dahin kein `INIT`, gilt die Ausweich-DVC. Das spätere `INIT`
      löst die Auswahl neu aus, wie oben.
    - **Entschieden (Franz, 2026-12-17), nach Prüfung des CCI-VT-Clients
      durch ELFMASTER**, ersetzt die beiden Punkte oben, wo sie abweichen:
      - Gespeichert wird **nicht im NVS**, sondern wie bei VT und TC in einer
        INI: `/data/dvc_index.ini`, Abschnitt `[boot]`, Schlüssel `init_ms`.
        Löschen von `/data` setzt den Wert mit zurück.
      - Wartezeit = gemessene Zeit × 1,5 + 2 s, Default 10 s, höchstens 60 s.
        Anders als beim VT meldet kein Gerät die Zeit, sie ist gemessen,
        daher der Zuschlag.
      - Geschrieben wird nur, wenn das `INIT` kam und der neue Wert um mehr
        als 20 % abweicht. So wird `/data` nicht bei jedem Boot beschrieben.
      - Der letzte Filter wird **nicht** gespeichert. Ohne `INIT` gibt es
        keinen Filter, und ohne Filter wird nichts übertragen.
11. **Abstecken und Entprellen** (Rückfrage Q6 von ELFMASTER): Vorschlag von
    ELFMASTER nach Prüfung der CCI-Lib (2026-12-17), **genehmigt von Franz
    2026-12-17**.
    Die Zeiten kommen aus der CCI-Lib, wo sie eine vorgibt:
    - **Abgesteckt** heißt: Die CCI-Lib meldet den File Server des
      Anbaugeräts als verloren (kein FS-Status für rund 6 s) oder als
      inaktiv im Netzwerkmanagement. Die Firmware misst dafür keine eigene
      Zeit.
    - **Nur die Adresse hat sich geändert** (gleicher NAME, neue
      Source Address): kein DVC-Wechsel, nur die FS-Verbindung wird neu
      aufgebaut.
    - **Neustart des TC-Clients:** schließen, auf die Abmeldung warten, dann
      neu anlegen. Die CCI-Lib erlaubt nur eine TC-Instanz je Steuergerät.
      Bleibt die Abmeldung aus, wird nach 6 s trotzdem neu angelegt.
    - Ein Neustart dauert selbst mindestens rund 6 bis 8 s plus Pool-Upload,
      weil die CCI-Lib vor der Anmeldung fest 6 s wartet.
    - **Entprellen:** mindestens 15 s zwischen zwei Neustarts. Diesen Wert
      gibt die CCI-Lib nicht vor, er ist unser eigener. Er liegt knapp über
      Erkennen (rund 6 s) plus Neustart (6 bis 8 s), damit sich zwei
      Neustarts nicht überlappen.
    - Eine Sperre während eines laufenden Auftrags kennt die CCI-Lib nicht.
      Sie bleibt in `App_TCClient.cpp`.
12. **Weitere Rückfragen von ELFMASTER**, entschieden von Franz 2026-12-17:
    - **Q1, mehrere zugelassene File Server am Bus** (z. B. ein weiterer
      logiBUS): Der File Server mit `\\LOGIBUS\DVC\DVC.JSON` hat Vorrang.
      Haben mehrere eins, gilt die niedrigste Adresse, mit Warnung im Log.
    - **Q2, fremdes Anbaugerät ohne `DVC.JSON`:** Es wird nichts übertragen.
      Es gilt die lokale DVC zu diesem NAME oder die Ausweich-DVC. Keine Suche
      nach `*.DVC` auf fremden Laufwerken.
    - **Q5, FS-Verbindungen:** Die DVC-Auswahl belegt eine der 4
      FS-Client-Verbindungen nur während einer Übertragung. Sind alle
      belegt, wird später erneut versucht.
    - **Q7, Lieferung in drei Commits**, nach jedem wird geflasht und
      getestet:
      (a) Verzeichnis `dvc_index.ini`, Ausweich-DVC, Fehlerbehebungen in
      `AppTCC_LoadDvc()`, `DVC.JSON` am Anbaugerät;
      (b) Holen per FS-Client, Filter, forte-Modul `TC_DVC_SOURCE`;
      (c) Wechsel zur Laufzeit mit Neustart des TC-Clients.
    - **Schnittstelle `TC_DVC_SOURCE`: die volle Variante.**
      - `INIT` → `INITO` mit `QO`, `STATUS`. Eingänge `QI`, `NAME_1..4`,
        `MASK_1..4` (`NAMEFIELD_T`). Ein Paar zählt nur, wenn seine Maske
        nicht 0 ist. Für HR Agrartechnik reicht `MASK.wManufCode = 16#7FF`.
      - `REQ` → `CNF`, und `IND`, wenn die Firmware eine Änderung meldet.
        Beide mit `QO`, `STATUS`, `DVC_FILE`, `SOURCE` (USINT: 0 = kein
        DDOP, 1 = Ausweich-DVC, 2 = lokal zum NAME, 3 = gerade übertragen),
        `IMPL_NAME` (`NAMEFIELD_T`), `PENDING` (Wechsel wartet auf das Ende
        des Auftrags).
      - Mehrere Instanzen: Es gilt das letzte `INIT`, mit Warnung im Log.
13. **Wartezeit auf den File Server des Anbaugeräts** (ergänzt Frage 4):
    Weder ISO 11783-13 noch die CCI-Lib kennen eine Boot-Zeit des File
    Servers (die FS-Eigenschaften enthalten nur Version, maximal offene
    Dateien und Capabilities; Prüfung ELFMASTER 2026-12-17). Entschieden
    (Franz, 2026-12-17): Die Wartezeit wird **je Anbaugerät gelernt**, nach
    denselben Regeln wie die Boot-Zeit in Frage 10:
    - Gemessen wird ab dem Address Claim des Anbaugeräts bis `DVC.JSON`
      gelesen ist oder feststeht, dass es keine gibt. Der erste FS-Status
      genügt nicht: Das Anbaugerät sendet ihn sofort, die DVC-Kopie legt es
      aber erst später an.
    - Gespeichert in `/data/dvc_index.ini`, im Abschnitt des NAME, Schlüssel
      `fs_ms`.
    - Wartezeit = gemessen × 1,5 + 2 s. Ohne Eintrag 10 s, höchstens 60 s.
      Geschrieben wird nur bei Erfolg und mehr als 20 % Abweichung.
    - Ist die Zeit um, gilt die lokale DVC zum NAME oder die Ausweich-DVC.
      Taucht der File Server später auf, startet die Auswahl neu, wie beim
      Wechsel zur Laufzeit (15 s Mindestabstand, nie während eines Auftrags).

## Abgrenzung

- Die Konformität des FS-Clients ist nicht getestet (der AEF-Lauf prüfte nur
  den Server). Dieser Ablauf hängt am Client.
- Das Konzept ist generisch und gilt für jede Kombination aus TC-Client und
  Anbaugerät mit eigener DVC, nicht nur für das Güllefass.
