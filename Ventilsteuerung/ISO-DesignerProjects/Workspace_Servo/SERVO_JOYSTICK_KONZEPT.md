# Konzept: Übung 273 – Servo per Joystick (AUX-N, analog)

## Ziel

Die Teilnehmer steuern einen Modellbau-Servo an einem logiBUS-Ausgang mit einer
Joystick-Achse. Der Joystick ist ein eigenes ISOBUS-Gerät (Auxiliary Input,
„AUX-N“). Er wird am VT der Funktion des Steuergeräts zugewiesen, nicht fest verdrahtet.

Lerninhalte:

- Unterschied zwischen AUX-**Funktion** (Implement, unser Pool) und AUX-**Eingang**
  (Joystick-Gerät), Zuweisung am VT
- Analoge AUX-Werte: Wertebereich, Fehler- und Sonderwerte
- Ein Signal auf zwei Ziele verteilen (`AW_SPLIT_2`): Aktor und VT-Anzeige
- Sicherer Zustand bei ungültigen Werten

## Dateien

| Datei | Inhalt |
|---|---|
| `ISO-DesignerProjects/Workspace_Servo/` | VT-Pool (Basis: `Workspace_Empty`) |
| `test_AX/Uebungen/const/UT/Servo/*.gcf` | aus dem Pool erzeugt (`RunSkript_BuildServo_AX.bat`), nicht von Hand ändern |
| `test_AX/Uebungen/Uebung_273_AX.SUB` | die Übung (AX-Stil, Adapter) |
| `test_B/Uebungen/Uebung_273.SUB` | dieselbe Übung mit einfachen FBs (`logiBUS_QW_SERVO`, `Q_NumericValue`) |
| `test_B/Uebungen/const/UT/Servo/*.gcf` | Konstanten für test_B (`RunSkript_Workspace_Servo_B.bat`) |
| `test_AX/scripts/RunSkript_BuildServo_AX.bat` (+ `.launch`, `.sh`) | Pool bauen → GCF |

## Pool `Workspace_Servo`

| Objekt | ID | Zweck |
|---|---|---|
| `AuxFunction2_Servo` | 31000 | AUX-Funktion Typ 3 „Analog, Rückkehr auf 50 %“, CriticalControl = 0, Symbol vorerst `Logos_icon` |
| `NumberVariable_Servo` | 21000 | Servo-Stellung roh 0..64255 (0xFAFF), Startwert 50 % |
| `OutputNumber_Servo_Percent` | 12000 | Anzeige in % (Scale 100/64255, 1 Nachkommastelle) |
| `Bargraph_Servo` | 18000 | waagrechter Balken 0..64255, Ziellinie bei 50 % |
| `Label_Servo`, `Label_Servo_Percent` | 11002, 11003 | Beschriftung „Servo“ und „%“ |
| `FontAttributes_16x16` | 23001 | Schrift für Beschriftung und Zahl |

Zahl und Balken binden dieselbe `NumberVariable_Servo`. Das Steuergerät schreibt den Wert
deshalb nur einmal.

## Netzwerk `Uebung_273_AX` (AX-Stil, Adapter)

```
Aux_Val1_IWA ─AW─► AuxAnalog_MitteBeiFehler_AX ─AW─► AW_SPLIT_2
(AuxFunction2_Servo)                                  OUT1 ──► logiBUS_QWA_SERVO (Output_Q1, 50 Hz, 0,5..2,5 ms)
                                                      OUT2 ──► AW_TO_Q_NumericValue (MyLib, NumberVariable_Servo)

AuxAnalog_MitteBeiFehler_AX (innen):
IN ─AW─► AW_W_TO_WORD ─CNF─► F_LE (IN ≤ 0xFAFF) ─CNF─► F_SEL (G ? IN : MITTE) ─CNF─► AW_WORD_TO_W ─AW─► OUT
```

Die Prüfung steckt als wiederverwendbare SubApp **`MyLib::sys::AuxAnalog_MitteBeiFehler_AX`** in MyLib_AX
(Socket `IN`, Plug `OUT`, Eingang `MITTE`, Standard 0x7D80). Nach außen ist sie reiner Adapter-Stil. Innen wird
der Adapter ausgepackt, damit Prüfung und Auswahl als feste REQ/CNF-Kette laufen. Eine erste Fassung mit
`AW_SPLIT_2`, `AW_LE` und `AW_AX_SEL_AW` bekam Wert und Gültigkeit als zwei getrennte Ereignisse. Dabei
konnte für einen Zyklus ein Wert über 0xFAFF durchrutschen (Review PR #482). Die SubApp nutzt nur vorhandene
Typen, ein ELF-Neubau ist nicht nötig.

## Netzwerk `Uebung_273` (test_B, einfache FBs)

`Aux_Val1_IW` → **`MyLib::sys::AuxAnalog_MitteBeiFehler`** (MyLib_B: `F_LE` ≤ 0xFAFF,
`F_SEL` sonst `MITTE` = 0x7D80) → `logiBUS_QW_SERVO` und `WORD_TO_Q_NumericValue` (MyLib, `F_WORD_TO_UDINT` + `Q_NumericValue`).

Für eine Funktion vom Typ 4 („Analog, Rückkehr auf 0 %“) `MITTE` auf 0 setzen.

Der Joystick liefert 0..0xFAFF (0..100 %). `logiBUS_QWA_SERVO` erwartet genau diesen
Bereich. Es braucht also keine Umrechnung: Joystick in Mitte = Servo in Mitte.

`INIT` muss nicht verdrahtet werden (EInit, kommt vom `EMB_RES`).

## ISOBUS-Grundlagen (ISO 11783-6, Annex J)

### AUX-O und AUX-N

- AUX-O („old“, ab VT-Version 2): nur 3 Typen, Zuweisungen werden nicht gespeichert, kein Lernmodus.
- AUX-N („new“, ab VT-Version 3): 15 Typen, Zuweisung wird auf der ECU gespeichert,
  Lernmodus, Single-Assignment, Critical-Control-Flag. **AUX-O und AUX-N sind nicht
  miteinander kompatibel.** Diese Übung nutzt AUX-N (AuxFunction2/AuxInput2).
- Damit Zuweisungen funktionieren, muss das UT als Nummer 1 (Function Instance 0) angemeldet sein.

### Die 15 AUX-N-Funktionstypen

Quelle: CCI-Schulung „ISOBUS-Grundlagen“ (2021-12-14), Folien 68–71, sowie ISO 11783-6
Table J.5.

| Typ | Bezeichnung | Beispiel | Value1 / Value2 |
|---|---|---|---|
| 0 | Boolean – Latching | einrastender Kippschalter | an/aus |
| 1 | Analog (hält Position) | Schiebe- oder Drehregler | 0–100 % / – |
| 2 | Boolean – Non-Latching | Taster | an/aus |
| **3** | **Analog – Return to 50 %** | **Regler bzw. Joystick-Achse, federt in die Mitte** | **0–50–100 % / –** |
| 4 | Analog – Return to 0 % | Regler, federt auf null | 0–100 % / – |
| 5 | Dual Boolean – Both Latching | doppelter Kippschalter, rastend | |
| 6 | Dual Boolean – Both Non-Latching | doppelter Taster | |
| 7 | Dual Boolean – Latching (up) | oben rastend, unten Taster | |
| 8 | Dual Boolean – Latching (down) | unten rastend, oben Taster | |
| 9 | Combined Analog – Return to 50 % + Dual Boolean Latching | Regler mit Mittelrückstellung, Anschläge rastend | analog oder 0xFB00/0xFB01 / Zähler |
| 10 | Combined Analog – Maintains + Dual Boolean Latching | Regler, Anschläge rastend | |
| 11 | Quadrature Boolean – Non-Latching | „digitaler Kreuzsteuerhebel“ | |
| 12 | Quadrature Analog | analoger Kreuzhebel ohne Rückstellung | Achse 1 / Achse 2 |
| 13 | Quadrature Analog – Return to 50 % | analoger Kreuzhebel mit Rückstellung ins Zentrum | Achse 1 / Achse 2 |
| 14 | Bidirectional Encoder | Endlos-Drehgeber | |

Für einen Servo an **einer** Joystick-Achse ist Typ 3 der passende Typ. Für zwei Achsen
kommt Typ 13 in Frage (siehe Erweiterungen).

### Details (geprüft mit der Sitzung Professor-ISOBUS, in eigenen Worten)

- **Funktionstyp** (J.4.6, Table J.5): 3 = Analog, Rückkehr auf 50 % (gefederte Achse).
  Der Typ von Funktion und Eingang muss **exakt** gleich sein. Ein Joystick, der seine
  Achse z. B. als Typ 9 (Analog + Rastung) oder 13 (Quadratur, zwei Achsen in einem
  Objekt) anbietet, lässt sich auf Typ 3 **nicht** zuweisen. Pool dann anpassen.
- **Wertebereich** (J.7.9): Value1 0x0000..0xFAFF gültig, 0xFE00..0xFEFF Fehler,
  0xFF00..0xFFFF nicht verfügbar. 50 % ≈ 0x7D80. Value2 ist bei Typ 3 reserviert (0xFFFF).
- **Takt**: Status einmal pro Sekunde und bei Änderung, höchstens 20 Hz.
- **Ausfall des Joysticks** (J.7.10): Kommt die Maintenance-Nachricht 300 ms lang nicht,
  gilt das Gerät als ausgefallen.
- **Lernmodus** (J.8): Solange der VT im Lernmodus ist, darf das Implement keine
  AUX-Funktion ausführen.
- **CriticalControl** (Table J.2, Bit 5): bleibt 0. Mit gesetztem Bit nimmt die Funktion nur
  Eingänge an, die nach ISO 15077 als kritisch gekennzeichnet sind. Dann wäre normal keine
  Zuweisung möglich.

## Sicherer Zustand

Umgesetzt: Werte über 0xFAFF → Servo auf Mitte (0x7D80). Ohne diese Prüfung bliebe
der Servo bei 0xFFFF („nicht verfügbar“) auf der letzten Stellung stehen, denn
`logiBUS_QW_SERVO` behält bei Werten über 0xFAFF den letzten Puls. Ein Servo, der bei
einem Fehler unbemerkt ausgelenkt bleibt, ist kein sicherer Zustand.

Nicht umgesetzt (Erweiterung bzw. Arbeitsauftrag, siehe unten):

- Timeout: kein neuer Wert für mehr als ca. 2 s → Mitte
- Lernmodus, fehlende Zuweisung, Sperrbit → Mitte

Ob `Aux_Val1_IW` diese Zustände selbst meldet (z. B. über `QO`/`STATUS`), ist noch offen.
Das muss am Gerät geprüft werden.

## Ablauf der Übung

1. Pool bauen (`RunSkript_BuildServo_AX`) und `Control` auf `Uebungen::Uebung_273_AX` stellen.
2. Bootfile aus der IDE exportieren und deployen (`RunSkript_DeployAX`).
3. Pool hochladen: `Workspace_Servo/DefaultPool/Output/DefaultPool.iop` nach `/data/` des Knotens,
   z. B. über den Web-File-Server auf `http://<ip>/`. Das normale Deploy lädt keinen Pool hoch
   (nur das DIDO-Deploy tut das, mit dem DIDO-Pool). Ohne den Servo-Pool kennt das Terminal
   weder `AuxFunction2_Servo` noch `NumberVariable_Servo`.
4. Knoten neu starten. Servo an Q1, Joystick an den ISOBUS.
5. Am VT im AUX-Zuweisungsdialog die Joystick-Achse auf „Servo“ legen.
6. Joystick bewegen: Servo, Prozentanzeige und Balken folgen. Loslassen ergibt 50 %.

## Verteilte Variante (test_VV, Training_19)

Dieselbe Übung auf zwei Stationen: Der Joystick hängt am ISOBUS von **Station A**, der
Servo an Q1 von **Station B**. Dazwischen läuft OPC UA (Muster wie Training_13: lokal
PUBLISH, remote SUBSCRIBE).

```
Station A (PC_A, VT + Joystick)
Aux_Val1_IWA ─AW─► AuxAnalog_MitteBeiFehler_AX ─AW─► AW_SPLIT_2
                                                      OUT1 ──► AW_PUBLISH_1 (T19_SERVO_WRITE, Knoten /Objects/T19/Servo)
                                                      OUT2 ──► AW_TO_Q_NumericValue (MyLib, NumberVariable_Servo)
                                   │
                                OPC UA (SUBSCRIBE)
                                   ▼
Station B (PC_B)
AW_SUBSCRIBE_1 (T19_SERVO_REMOTE_SUBSCRIBE) ─AW─► logiBUS_QWA_SERVO (Output_Q1, 0,5..2,5 ms)
```

- System: `test_VV/sys/03_OPC_UA/Training_19_OPC_UA_RES/test_Training_19_OPC_UA.sys`,
  SubApps `SubApp_PC_A`/`SubApp_PC_B` daneben in `subapp/`.
- OPC-UA-IDs `T19_*` in `test_VV/VV/const/OPC_UA/myOpcUaAddresses.gcf`. Stationen wie bei
  allen Trainings über `PC_A`/`PC_B`.
- VT-Konstanten in `test_VV/Uebungen/const/UT/Servo/`, erzeugt mit `RunSkript_Workspace_Servo_VV`.
- Die Prüfung auf gültige Werte passiert auf Station A, vor dem Senden. Über OPC UA
  geht also nur 0..0xFAFF.
- Nur bewährte Bausteine aus `net_adapter`, kein ELF-Neubau.

### Varianten 19b und 19c (Stil Training_02)

Training_19 kapselt jede Station in einer eigenen SubApp (`SubApp_PC_A`/`SubApp_PC_B`).
Die Varianten b und c zeigen den anderen Weg aus Training_02: In der **Application** steht
das Netzwerk wie in der lokalen Übung, einzelne FBs werden auf die Geräte **gemappt**.
`ServoQ1` liegt auf PC_B, alles andere auf PC_A. Die Verbindung zum Servo geht damit über
die Gerätegrenze. In den **Ressourcen** ersetzen die OPC-UA-Bausteine diese Verbindung.

| Variante | Application wie | Ressource PC_A | Ressource PC_B |
|---|---|---|---|
| `Training_19b_OPC_UA_RES` (Adapter) | `Uebung_273_AX` | `AW_PUBLISH_1` an `AW_SPLIT_2a.OUT1` | `AW_SUBSCRIBE_1` → `ServoQ1.OUT` |
| `Training_19c_OPC_UA_RES` (diskret) | `Uebung_273` (test_B) | `PUBLISH_1`: `MitteBeiFehler.CNF`/`OUT` → `REQ`/`SD_1` | `SUBSCRIBE_1`: `IND`/`RD_1` → `ServoQ1.REQ`/`OUT` |

Alle drei Varianten nutzen denselben Knoten `/Objects/T19/Servo` (`T19_*`). Es läuft immer
nur eine davon. In den Ressourcen löst `E_TRIG` mit `EVENTTYPE 'EInit'` beim Kaltstart die
INIT-Ereignisse aus, wie in Training_11.

Ablauf: Pool auf **Station A** hochladen (siehe oben), beide Stationen aus der IDE
deployen (`App_OPC_UA_RES19`), Joystick am VT von Station A zuweisen.

Offen: Bricht die OPC-UA-Verbindung ab, bleibt der Servo auf der letzten Stellung
stehen. Ein Timeout auf Station B geht nicht einfach über „kein neuer Wert“: Die
Subscription meldet nur Änderungen, und bei ruhendem Joystick ändert sich nichts.
Dafür bräuchte es einen Lebenszeichen-Zähler von A nach B (Folgeübung).

## Zwei Achsen, zwei Servos (273d, Training_20/20b/20c)

Alle fünf Übungen gibt es auch mit zwei Joystick-Achsen und zwei Servos:

| Ein Servo | Zwei Servos | Projekt |
|---|---|---|
| `Uebung_273_AX` | `Uebung_273d_AX` | test_AX |
| `Uebung_273` | `Uebung_273d` | test_B |
| `Training_19_OPC_UA_RES` | `Training_20_OPC_UA_RES` | test_VV, SubApp je Station |
| `Training_19b_OPC_UA_RES` | `Training_20b_OPC_UA_RES` | test_VV, Stil Training_02, Adapter |
| `Training_19c_OPC_UA_RES` | `Training_20c_OPC_UA_RES` | test_VV, Stil Training_02, diskret |

- Pool: zweite AUX-Funktion **`AuxFunction2_Servo2`** (31001, ebenfalls Typ 3, eigener Icon-Proxy),
  `NumberVariable_Servo2` (21001), dazu Label „Servo2“, Prozentzahl und Balken in einer zweiten Zeile
  (Top 124..198). Die Ein-Achs-Übungen nutzen die neuen Objekte nicht, die zweite Zeile steht dort auf 50 %.
- Achse 2 ist eine vollständige Kopie von Achse 1 (Namen mit `_2`): eigene Prüfung `MitteBeiFehler_2`,
  Servo `ServoQ2` an **`Output_Q2`** (500/2500 µs), eigene Anzeige.
- OPC UA (test_VV): je Servo ein Knoten, `/Objects/T20/Servo1` und `/Objects/T20/Servo2`
  (`T20_SERVO1_*`, `T20_SERVO2_*` in `myOpcUaAddresses.gcf`).
- Am VT bekommt jede Funktion ihre eigene Achse. Ein Joystick mit zwei Typ-3-Achsen oder zwei
  Joysticks gehen beide.

### Beide Werte über eine Verbindung (Training_20d/20e)

20b und 20c schicken jeden Servo-Wert über eine eigene Verbindung (2× PUBLISH_1, 2× SUBSCRIBE_1).
20d und 20e bündeln beide Werte in **einer** Verbindung:

| Variante | PC_A | PC_B |
|---|---|---|
| `Training_20d_OPC_UA_RES` (aus 20b, Adapter) | `AW_PUBLISH_2` (Sockets `IN1`, `IN2`) | `AW_SUBSCRIBE_2` (Plugs `OUT1`, `OUT2`) |
| `Training_20e_OPC_UA_RES` (aus 20c, diskret) | `E_MERGE` beider `CNF` → `PUBLISH_2` (`SD_1`, `SD_2`) | `SUBSCRIBE_2.IND` → beide Servos, `RD_1`/`RD_2` |

- Die ID `T20_PAAR_*` enthält beide Knoten `/Objects/T20/Servo1` und `/Servo2`, mit demselben
  Trick wie `SW2_PRESS_ID` in Training_12 (weiteres Paar im ID-Teil).
- Jede Änderung an einer Achse schickt **beide** Werte. Der Servo, dessen Wert gleich bleibt,
  bekommt denselben Wert noch einmal, das schadet nicht.
- `AW_PUBLISH_2/4` und `AW_SUBSCRIBE_2/4` sind neu in `net_adapter-3.0.0/typelib/net/WORD`
  (Composite wie `AW_PUBLISH_1`, je Wert ein `E_D_FF_ANY`). Sie brauchen ein neues ELF von
  `net_adapter`. Die 4er-Variante deckt zwei Joysticks mit je zwei Achsen ab.

## Erweiterungen (Folgeübungen)

- **273b**: Timeout-Überwachung (`E_DELAY` neu starten bei jedem `IND`, Ablauf → Mitte)
- **273c**: Totzone um 50 % und Kennlinie (feinfühlig in der Mitte)
- **273d**: zwei Achsen, zwei Servos: umgesetzt mit zwei Typ-3-Funktionen, siehe unten.
    Alternative: eine Typ-13-Funktion (Value1/Value2, `Aux_Val2_IW`), je nachdem, was der Joystick anbietet
- Stellungsrückmeldung am Joystick-Display mit `Q_NumericValueAux`

## Test am Gerät (2026-12-21)

- Die Übung läuft auf zwei Terminals: **CCI 1200** und **Fendt One**.
- Der eingesetzte Joystick (Hersteller-Code 496, Model-ID 1588) bietet seine Achse als
  AuxInput2 32012 vom **Typ 3 „Analog, Rückkehr auf 50 %“** an. Die bevorzugte Zuweisung
  auf `AuxFunction2_Servo` (31000) klappt.
- In Mittelstellung meldet der Joystick Value1 = 32127 (0x7D7F), Value2 = 65535 (0xFFFF).
  `Aux_Val1_IWA` liefert den Wert laufend (in der IDE beobachtet).
- Beim ersten Test fehlte im ELF `isobus_UT_io` die vtable von `CIEC_AuxiliaryState_S`,
  die das neue `Aux_IEA` aus `isobus_UT_io_adapter` braucht. Folge: Laden der ELFs
  scheiterte, FORTE startete nicht. Behoben durch neu gebaute ELFs `isobus_UT_io` 3.0.1.

## Servo anschließen und parametrieren

- `logiBUS_QW(A)_SERVO` rechnet linear: Puls = PULSE_MIN + (PULSE_MAX − PULSE_MIN) · OUT / 0xFAFF,
  bei 50 Hz mit 1 µs Auflösung. Es gibt keine Begrenzung auf 1000..2000 µs (Auskunft ELFMASTER, Firmware-Code).
- Die Übung ist auf einen **270°-Servo** eingestellt: `PULSE_MIN = T#500us`, `PULSE_MAX = T#2500us`.
  Mit 1000..2000 µs (bis 2026-12-21 der Standardwert der Bausteine, seitdem 500..2500 µs) fährt ein solcher Servo nur etwa die Hälfte. Andere Servos:
  Pulsbereich laut Datenblatt eintragen (oft 1000..2000 µs oder 600..2400 µs).
- **Der Servo braucht ein 3,3-V-Logiksignal.** Auf Boards mit Endstufe muss das Signal *vor* der
  Endstufe abgegriffen werden. Hinter einem High-Side-Treiber (Klemme Qn) liegen Bordnetzpegel und
  langsame Flanken an. Das verfälscht die Pulsbreite und verkleinert den Weg. Servo getrennt mit
  5–6 V versorgen, Masse gemeinsam.
- Prüfen mit dem Oszi: Periode 20 ms, Puls 0,5 ms (Joystick an einem Anschlag), 1,5 ms (Mitte), 2,5 ms (anderer Anschlag).

## Offene Punkte

- [x] Bedeutung der Funktionstypen 0–14 (CCI-Schulung Folien 68–71, Table J.5)
- [x] Typ des Joysticks am Gerät geprüft: Typ 3 (siehe Test am Gerät)
- [ ] Eigenes Symbol für `AuxFunction2_Servo` statt `Logos_icon` (siehe Skill `vt-icon-pipeline`)
- [x] ELFs `isobus_UT_io_adapter` und `isobus_UT_io` neu gebaut
- [x] Auf Hardware getestet (CCI 1200, Fendt One)
- [ ] Pool im ISO-Designer-GUI öffnen und kontrollieren (wurde von Hand/Skript erzeugt,
      Build: 0 Warnings, 0 Errors)
- [ ] Wiki 4.2 (`4diac-exercises-docs`): Seite für Übung 273
