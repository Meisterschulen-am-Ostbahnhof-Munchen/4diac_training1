# Übungen für Schalter (rastend) – Konzept

Stand: 2026-12-20. Umgesetzt: 62 Übungen (31 in `test_B`, 31 in `test_AX`), geprüft mit `validate.py` und `check_versioninfo.py`. Branch `feature/uebungen-schalter`.

## 1. Ausgangslage

Die Übungen in `test_B/Uebungen` gehen fast alle von einem **Taster** am Eingang aus:

- 283 `logiBUS_IE` mit `InputEvent = BUTTON_SINGLE_CLICK`, dazu in 70 Übungen ein `E_T_FF`. Ein Klick schaltet um, ein weiterer Klick schaltet zurück.
- 120 Übungen verwenden `logiBUS_IX`. Die meisten davon geben den Pegel aber nur durch, wie `Uebung_001`, und sind keine eigenen Übungen zum Schalter.
- Nur `Uebung_006a5` („SR und T-Flip-Flop als Rastend/Tastend Implementierung“) ist ausdrücklich für Taster **oder** Schalter gebaut.

Mit einem **Schalter** am Eingang funktionieren die Taster-Übungen nicht richtig:

| Bedienung | Taster | Schalter |
|---|---|---|
| Was die Hand tut | drücken und loslassen | umlegen, bleibt liegen |
| Zustand des Kontakts | nur während des Drückens geschlossen | geschlossen, solange „Ein“ |
| Events von `logiBUS_IE` | `PRESS_DOWN`, `PRESS_UP`, `SINGLE_CLICK` | `PRESS_DOWN`, dann `LONG_PRESS_START` und wiederholt `LONG_PRESS_HOLD`; beim Ausschalten `LONG_PRESS_UP` und `PRESS_UP` |
| Gespeicherter Zustand | im Programm (`E_T_FF`, `E_SR`) | im Schalter selbst |

Folge: Ein Schalter erzeugt kein `BUTTON_SINGLE_CLICK`, wenn er länger als die Klickzeit eingeschaltet bleibt. Die Toggle-Übungen reagieren dann gar nicht. Oder sie reagieren nur, wenn man den Schalter schnell ein- und wieder ausschaltet. Dann ist der Ausgang an, obwohl der Schalter aus ist.

## 2. Wie man einen Schalter einliest

### A. Pegel mit `logiBUS_IX` (Grundform)

- `IND` kommt bei jeder Änderung, `IN` ist der Schalterzustand. Daran hängt direkt der Ausgang oder die Logik.
- **Startzustand:** `INITO` liefert **kein** `IN`. Ist der Schalter beim Einschalten der Steuerung schon „Ein“, kommt kein `IND`. Lösung: `INITO` → `REQ`, dann liefert `CNF` den aktuellen Pegel. Diese Verdrahtung gehört in jede Schalter-Übung und ist selbst ein Lernziel.
- Vorteil: Der Ausgang folgt immer dem Schalter, auch nach einem Neustart.

### B. Events mit `logiBUS_IE`: `PRESS_DOWN` und `PRESS_UP` auf `E_SR`

- `BUTTON_PRESS_DOWN` → `E_SR.S`, `BUTTON_PRESS_UP` → `E_SR.R`.
- Zeigt den Unterschied zum Taster sehr deutlich: Beim Taster setzt ein Klick, beim Schalter setzt das Einschalten und das Ausschalten setzt zurück.
- Gleiches Problem mit dem Startzustand wie bei A. `logiBUS_IE` kann den Pegel nicht abfragen, deshalb braucht es zusätzlich ein `logiBUS_IX` mit `REQ` beim Start, oder man nimmt den Fehler bewusst als Diskussionspunkt.

### C. Universal (wie `Uebung_006a5`)

- `E_T_FF_SR`: `SINGLE_CLICK` → `CLK`, `LONG_PRESS_START` → `S`, `LONG_PRESS_UP` → `R`.
- Funktioniert mit Taster und Schalter, solange der Schalter länger als die Zeit für den langen Druck eingeschaltet bleibt.
- Grenzfall: Schaltet man den Schalter schnell ein und wieder aus, kommt ein Klick und der Ausgang schaltet um. Danach passt er nicht mehr zum Schalter. Gut für eine Übung „Warum ist universal nicht immer richtig?“.

**Festgelegt:** A ist die Grundform (`Uebung_004a_S7`). B steckt in `Uebung_006_S10`, C in der bestehenden `Uebung_006a5`.

## 3. Welche Übungen eine Schalter-Variante bekommen

Nur dort, wo es um Ein und Aus geht. Übungen, die gerade den Klick, den Doppelklick oder den langen Druck üben, bleiben Taster-Übungen.

| Gruppe | Taster-Übungen | Schalter-Variante | Umgesetzt (B und `_AX`) |
|---|---|---|---|
| Ein/Aus | `004a`, `004a2…a5`, `004a10a/b` | Schalter direkt auf den Ausgang (A), Vergleich mit B und C | `Uebung_004a_S7`: Grundform A, `INITO` → `REQ` liest den Schalter beim Start. Vergleich B = `Uebung_006_S10`, C = bestehende `Uebung_006a5` |
| Zwei Ausgänge, verriegelt | `004b`, `004b2`, `004b3`, `004b3b/c` | zwei Schalter, die Verriegelung im Programm (beide ein → was dann?) | `Uebung_004b3_S1`: je Schalter `IX` + `E_RF_TRIG`. Einschalten setzt den eigenen und setzt den anderen Ausgang zurück, Ausschalten setzt den eigenen zurück. Beide ein → der zuletzt eingeschaltete gewinnt |
| SR-Flip-Flop | `006`, `006a`, `006a2…a4`, `006b` | Schalter ersetzt das SR. Übung: „Wann braucht man das SR noch?“ (Not-Aus-Taster plus Betriebsschalter) | abgedeckt durch `Uebung_004a_S7` (Schalter ersetzt das SR), `Uebung_006_S7`/`S8` (Betriebsschalter plus Aus-Taster) und `S9`/`S10` (ohne) |
| Blinker | `007a1…a4`, `007b`, `007c` | Blinker läuft, solange der Schalter ein ist (`E_PERMIT` oder `QI` von `E_CYCLE`) | `Uebung_007a1_S1`: `IX` + `E_RF_TRIG`, `ER` → `E_CYCLE.START`, `EF` → `E_CYCLE.STOP` und `R` des Flip-Flops (`E_T_FF_SR` statt `E_T_FF`), damit der Ausgang beim Ausschalten aus ist |
| Zähler | `080`, `080b…f`, `081`, `082`, `083` | zählt beim Einschalten (Flanke aus `IND` mit `IN = TRUE`, z. B. `E_SWITCH`) | `Uebung_080_S1`: `IX` + `E_R_TRIG` → `CU` (`E_CTU` bzw. `AUI_CTU`), Taster an I2 setzt weiter zurück |
| Schrittketten, Lauflicht | `035…063` | Start/Stopp per Schalter: Kette läuft, solange „Ein“; „Aus“ stoppt oder setzt zurück | `Uebung_061_S1`: `IX` + `E_RF_TRIG` an I1, `ER` → `START_S1`, `EF` → `RESET`. I4 entfällt |
| Speichern | `004a11a/b` | entfällt; der Schalter speichert selbst (Hinweis in der Doku) | entfällt |

Umgesetzt: die Reihen **Toggle bei Flanken** (Abschnitt 4), **SR-Flip-Flop bei Flanken** (Abschnitt 5), **SR- und T-Flip-Flop** (Abschnitt 6), **Wechselschaltung** (Abschnitt 7) und je Gruppe eine Schalter-Übung (Tabelle oben). Weitere Schalter-Fassungen innerhalb der Gruppen (z. B. `007b`, `081`, `040`) nach demselben Muster, wenn sie gebraucht werden.

## 4. Toggle bei Flanken (Basis `Uebung_004a`)

Festgelegt am 2026-12-20. Vorbild sind `test_B/Uebungen/Uebung_004a.SUB` und `test_AX/Uebungen/Uebung_004a_AX.SUB`: `logiBUS_IE` mit `BUTTON_SINGLE_CLICK` auf `CLK` eines T-Flip-Flops, `Q` auf `DigitalOutput_Q1`.

Die neue Reihe ersetzt den Klick durch eine **Flanke** am Eingang `Input_I1`. Damit toggelt der Ausgang auch mit einem Schalter. Jede Variante gibt es in **B** und in **AX**, also 12 Dateien.

| Datei (B / AX) | Eingang | Flanke | toggelt bei |
|---|---|---|---|
| `Uebung_004a_S1` / `Uebung_004a_S1_AX` | `logiBUS_IX` + `E_RF_TRIG` | steigend **und** fallend | jedem Ein- und Ausschalten |
| `Uebung_004a_S2` / `Uebung_004a_S2_AX` | `logiBUS_IX` + `E_R_TRIG` | steigend | jedem Einschalten |
| `Uebung_004a_S3` / `Uebung_004a_S3_AX` | `logiBUS_IX` + `E_F_TRIG` | fallend | jedem Ausschalten |
| `Uebung_004a_S4` / `Uebung_004a_S4_AX` | `logiBUS_IE` `BUTTON_PRESS_DOWN` | steigend | jedem Einschalten |
| `Uebung_004a_S5` / `Uebung_004a_S5_AX` | `logiBUS_IE` `BUTTON_PRESS_UP` | fallend | jedem Ausschalten |
| `Uebung_004a_S6` / `Uebung_004a_S6_AX` | 2× `logiBUS_IE` `BUTTON_PRESS_DOWN` und `BUTTON_PRESS_UP` | beide | jedem Ein- und Ausschalten |

### Verdrahtung B (`test_B`)

- **S1–S3:** `DigitalInput_I1` (`logiBUS_IX`, `QI = TRUE`, `Input = Input_I1`).
  - `IND` → `EI` des Triggers, `IN` → `QI` des Triggers.
  - S1: `E_RF_TRIG.ER` **und** `E_RF_TRIG.EF` → `E_T_FF.CLK` (zwei Event-Verbindungen auf einen Eingang, wie in `Uebung_004a3`, ohne `E_MERGE`).
  - S2: `E_R_TRIG.EO` → `E_T_FF.CLK`. S3: `E_F_TRIG.EO` → `E_T_FF.CLK`.
- **S4–S6:** `logiBUS_IE` mit `QI = TRUE`, `Input = Input_I1` und dem jeweiligen `InputEvent`; `IND` → `E_T_FF.CLK`. S6 hat zwei `logiBUS_IE` am selben Eingang (`DigitalInput_DOWN_I1`, `DigitalInput_UP_I1`), beide `IND` auf `E_T_FF.CLK`.
- Ausgang immer wie in `Uebung_004a`: `E_T_FF.EO` → `DigitalOutput_Q1.REQ`, `E_T_FF.Q` → `DigitalOutput_Q1.OUT`.
- Typen: `iec61499::events::E_RF_TRIG`, `E_R_TRIG`, `E_F_TRIG`, `E_T_FF` (IDE-Bibliothek `events`).

### Verdrahtung AX (`test_AX`)

- **S1–S3:** `DigitalInput_I1` (`logiBUS_IXA`, `QI = TRUE`, `Input = Input_I1`), Plug `IN` → Socket `QI` von `AX_RF_TRIG` / `AX_R_TRIG` / `AX_F_TRIG` (`<AdapterConnections>`).
  - S1: `AX_RF_TRIG.ER` und `AX_RF_TRIG.EF` → `AX_T_FF.CLK`.
  - S2: `AX_R_TRIG.EO` → `AX_T_FF.CLK`. S3: `AX_F_TRIG.EO` → `AX_T_FF.CLK`.
- **S4–S6:** wie B, aber `IND` → `AX_T_FF.CLK`. `logiBUS_IE` bleibt, es gibt dafür keine AX-Fassung, so wie in `Uebung_004a_AX`.
- Ausgang immer wie in `Uebung_004a_AX`: `AX_T_FF.Q` → `DigitalOutput_Q1.OUT` (`logiBUS_QXA`).
- Typen: `adapter::events::unidirectional::AX_RF_TRIG`, `AX_R_TRIG`, `AX_F_TRIG`, `AX_T_FF` aus `.lib/adapter_events-3.0.0`. `INIT` von `logiBUS_IXA`/`QXA` bleibt unverbunden, nur `QI` als Parameter.

### Lernziele Toggle bei Flanken

- Ein Schalter liefert zwei Flanken pro Schaltspiel, ein Taster auch; der Unterschied liegt in der Zeit dazwischen. Mit Flanken statt Klick funktioniert dieselbe Übung mit beiden.
- S1 und S6 toggeln bei **jeder** Flanke: Bei einem Schalter wechselt der Ausgang beim Ein- **und** beim Ausschalten. Mit einem Taster wechselt er beim Drücken und beim Loslassen, steht also nach einem Tastendruck wieder wie vorher. Das ist der Aha-Effekt der Reihe.
- S1–S3 gegen S4–S6: Flanke im Programm bilden (`IX` + Trigger) gegen Flanke vom Treiber melden lassen (`IE`).
- Am Hardware-Koffer zu prüfen: ob `logiBUS_IX.IND` nur bei einer Pegeländerung kommt. Falls ja, toggelt S1 genauso, als hinge `IND` direkt an `CLK`; dann ist das eine eigene Frage in der Übung („Wozu der Trigger?“).

### Umsetzung

- `Uebung_004a_S2` entspricht in B der bestehenden `Uebung_005` (IX + `E_R_TRIG` auf `E_T_FF`). Sie steht trotzdem in der Reihe, damit S1–S6 vollständig vergleichbar sind.

- Kommentar der Übung beginnt mit „Schalter:“, z. B. `Comment="Schalter: Toggle Flip-Flop mit IX und E_RF_TRIG, toggelt bei jeder Flanke"`.
- `VersionInfo` neu (`Version="1.0"`, Datum des Anlegens), Copyright-Kopf wie in `Uebung_004a`.
- Prüfen mit `validate.py` und `check_versioninfo.py`; `CompareUebungen_B_AX.pl` darf die AX-Fassungen nicht als „gleich B“ melden.
- Keine neuen FB-Typen, also keine neuen ELFs.

## 5. SR-Flip-Flop bei Flanken (Basis `Uebung_006`)

Festgelegt am 2026-12-20. Vorbild sind `test_B/Uebungen/Uebung_006.SUB` und `test_AX/Uebungen/Uebung_006_AX.SUB`: zwei `logiBUS_IE` mit `BUTTON_SINGLE_CLICK`, `START` an `Input_I1` → `S`, `STOP` an `Input_I2` → `R` eines SR-Flip-Flops (`E_SR` bzw. `AX_SR`), `Q` auf `DigitalOutput_Q1`.

**S1–S6** sind genau die Varianten aus Abschnitt 4, jeweils für **beide** Eingänge gleich: `START` (`Input_I1`) erzeugt mit seiner Flanke `S`, `STOP` (`Input_I2`) mit seiner Flanke `R`.

| Datei (B / AX) | Eingänge `START` und `STOP` | Flanke | `S` bzw. `R` bei |
|---|---|---|---|
| `Uebung_006_S1` / `Uebung_006_S1_AX` | je `logiBUS_IX` + `E_RF_TRIG` | steigend und fallend | jedem Ein- und Ausschalten des Schalters |
| `Uebung_006_S2` / `Uebung_006_S2_AX` | je `logiBUS_IX` + `E_R_TRIG` | steigend | jedem Einschalten |
| `Uebung_006_S3` / `Uebung_006_S3_AX` | je `logiBUS_IX` + `E_F_TRIG` | fallend | jedem Ausschalten |
| `Uebung_006_S4` / `Uebung_006_S4_AX` | je `logiBUS_IE` `BUTTON_PRESS_DOWN` | steigend | jedem Einschalten |
| `Uebung_006_S5` / `Uebung_006_S5_AX` | je `logiBUS_IE` `BUTTON_PRESS_UP` | fallend | jedem Ausschalten |
| `Uebung_006_S6` / `Uebung_006_S6_AX` | je 2× `logiBUS_IE` `BUTTON_PRESS_DOWN` und `BUTTON_PRESS_UP` | beide | jedem Ein- und Ausschalten |

**Neu dazu: S7–S10, fallende Flanke schaltet immer aus.** Ein Schalter an `Input_I1`: Die steigende Flanke setzt, die fallende Flanke setzt **immer** zurück. Der Ausgang folgt damit dem Schalter, egal was vorher war. Beides wird angelegt (Entscheidung 2026-12-20): S7/S8 **mit** `STOP` an `Input_I2` als zusätzlichem Aus-Befehl (steigende Flanke → `R`), S9/S10 **ohne** `STOP`, nur mit dem einen Schalter.

| Datei (B / AX) | `Input_I1` | `S` | `R` |
|---|---|---|---|
| `Uebung_006_S7` / `Uebung_006_S7_AX` | `logiBUS_IX` + `E_RF_TRIG` (AX: `logiBUS_IXA` + `AX_RF_TRIG`) | `ER` | `EF`, dazu `STOP` |
| `Uebung_006_S8` / `Uebung_006_S8_AX` | 2× `logiBUS_IE` `BUTTON_PRESS_DOWN` / `BUTTON_PRESS_UP` | `PRESS_DOWN.IND` | `PRESS_UP.IND`, dazu `STOP` |
| `Uebung_006_S9` / `Uebung_006_S9_AX` | wie S7 | `ER` | nur `EF` |
| `Uebung_006_S10` / `Uebung_006_S10_AX` | wie S8 | `PRESS_DOWN.IND` | nur `PRESS_UP.IND` |

### Verdrahtung SR-Flip-Flop

- Wie in Abschnitt 4, nur endet die Flanke von `START` auf `S` und die von `STOP` auf `R` statt auf `CLK`. Bei S1 und S6 gehen zwei Event-Verbindungen auf `S` bzw. `R`.
- B: `E_SR.EO` → `DigitalOutput_Q1.REQ`, `E_SR.Q` → `DigitalOutput_Q1.OUT`. AX: `AX_SR.Q` → `DigitalOutput_Q1.OUT`.
- FB-Namen wie im Vorbild: `START`, `STOP`; bei zwei Bausteinen pro Eingang `START_DOWN`/`START_UP`, `STOP_DOWN`/`STOP_UP`; Trigger `START_TRIG`, `STOP_TRIG`.
- Typen zusätzlich zu Abschnitt 4: `iec61499::events::E_SR`, `adapter::events::unidirectional::AX_SR`.

### Lernziele SR-Flip-Flop bei Flanken

- S1–S6: Mit einem Schalter als `START` setzt schon das Einschalten (S2/S4), das Ausschalten (S3/S5) oder beides (S1/S6). Ein- und Ausschalten des `START`-Schalters setzt bei S1/S6 zweimal, ändert also nichts mehr, nachdem einmal gesetzt ist.
- S7–S10: Erst die Kombination „steigend setzt, fallend setzt zurück“ macht aus dem SR-Flip-Flop eine Schalter-Auswertung. Der Vergleich mit `logiBUS_IX` direkt auf den Ausgang (`Uebung_001`) zeigt: Für einen reinen Schalter braucht man das Flip-Flop nicht. Man braucht es erst, wenn ein zweiter Befehl (`STOP`) dazukommt; genau das ist der Vergleich S9/S10 gegen S7/S8.

## 6. SR- und T-Flip-Flop bei Flanken (Basis `Uebung_006a`)

Festgelegt am 2026-12-20. Vorbild sind `test_B/Uebungen/Uebung_006a.SUB` und `test_AX/Uebungen/Uebung_006a_AX.SUB`: drei `logiBUS_IE` mit `BUTTON_SINGLE_CLICK` auf ein kombiniertes Flip-Flop (`E_T_FF_SR` bzw. `AX_T_FF_SR`): `Input_I1` → `S`, `Input_I2` → `R`, `Input_I3` → `CLK`, `Q` auf `DigitalOutput_Q1`.

Dieselben Varianten wie in Abschnitt 5, nur mit drei Eingängen:

- **`Uebung_006a_S1` … `_S6`** (B und AX): jede Flanken-Variante aus Abschnitt 4 für **alle drei** Eingänge gleich. I1 erzeugt mit seiner Flanke `S`, I2 `R`, I3 `CLK`.
- **`Uebung_006a_S7` / `_S8`** (B und AX): an `Input_I1` setzt die steigende Flanke, die fallende setzt **immer** zurück (S7 mit `IX` + `E_RF_TRIG` bzw. `IXA` + `AX_RF_TRIG`, S8 mit `IE` `PRESS_DOWN`/`PRESS_UP`). I2 (`R`) und I3 (`CLK`) bleiben dabei, mit steigender Flanke. Eine Fassung ohne I2/I3 gibt es hier nicht, sie wäre gleich `Uebung_006_S9`/`_S10`.
- FB-Namen wie im Vorbild, die Flanke im Namen: z. B. `DigitalInput_S_I1`, `DigitalInput_R_I2`, `DigitalInput_CLK_I3`, Trigger `TRIG_I1` … `TRIG_I3`.
- Typen zusätzlich: `iec61499::events::E_T_FF_SR`, `adapter::events::unidirectional::AX_T_FF_SR`.
- Was die Reihe zeigen soll: `CLK` an einem Schalter mit beiden Flanken (S1/S6) toggelt bei jedem Umlegen, wie die Wechselschaltung. Dazwischen können `S` und `R` den Ausgang fest setzen. Danach passt die Stellung des `CLK`-Schalters nicht mehr zum Ausgang. Bei S7/S8 fragen: Was gewinnt, wenn der Schalter an I1 ein ist und an I3 umgelegt wird?

## 7. Wechselschaltung (Basis `Uebung_004a`)

Festgelegt am 2026-12-20. Die klassische Wechselschaltung aus der Elektroinstallation (Treppenhaus): eine Lampe, zwei Schalter an zwei Stellen. **Jeder Schalter löst an jeder Flanke einen Wechsel aus**, egal in welcher Stellung der andere steht.

Aufbau wie `Uebung_004a` / `Uebung_004a_AX`, aber mit zwei Schaltern: `Input_I1` und `Input_I2`, beide auf `CLK` desselben T-Flip-Flops (`E_T_FF` bzw. `AX_T_FF`), `Q` auf `DigitalOutput_Q1`.

| Datei (B / AX) | je Schalter (`Input_I1`, `Input_I2`) | auf `CLK` |
|---|---|---|
| `Uebung_004a_W1` / `Uebung_004a_W1_AX` | `logiBUS_IX` + `E_RF_TRIG` (AX: `logiBUS_IXA` + `AX_RF_TRIG`) | `ER` und `EF` beider Trigger, also vier Event-Verbindungen |
| `Uebung_004a_W2` / `Uebung_004a_W2_AX` | 2× `logiBUS_IE` `BUTTON_PRESS_DOWN` / `BUTTON_PRESS_UP` | `IND` aller vier `logiBUS_IE` |

- FB-Namen: `Schalter1_I1`, `Schalter2_I2`, Trigger `Schalter1_TRIG`, `Schalter2_TRIG`; bei W2 `Schalter1_DOWN`, `Schalter1_UP`, `Schalter2_DOWN`, `Schalter2_UP`.
- Mehrere Event-Verbindungen auf `CLK` ohne `E_MERGE`, wie in `Uebung_004a3`.
- Was die Reihe zeigen soll: Elektrisch braucht die Wechselschaltung zwei Wechselschalter und zwei Korrespondierende. In der Steuerung genügen zwei einfache Schalter und ein T-Flip-Flop. Der Zustand steckt im Programm, nicht in der Stellung der Schalter. Deshalb verrät die Schalterstellung nicht, ob die Lampe an ist.
- Mögliche Erweiterung später: Kreuzschaltung mit drei Schaltern (`Input_I3` ebenso auf `CLK`), zeigt, dass das Programm beliebig viele Stellen ohne Mehraufwand kann.

## 8. Benennung und Ablage

- Neue Übungen mit dem Suffix `_S` (Schalter) bzw. `_W` (Wechselschaltung) und einer laufenden Nummer, z. B. `Uebung_004a_S1.SUB` neben `Uebung_004a.SUB`. Es gibt bisher keine Datei mit `_S` oder `_W`.
- Kommentar der Übung beginnt mit „Schalter:“, damit man sie in der Liste von `uebung_waehlen.py` sofort erkennt.
- B und AX werden gleich zusammen angelegt (`Uebung_004a_S1_AX.SUB` mit `logiBUS_IXA`); Vorgehen nach dem Skill `4diac-ax-uebungen-umstellung`.
- Keine neuen FB-Typen nötig, deshalb auch keine neuen ELFs.
- Doku der Übungen im Wiki 4.2 (`4diac-exercises-docs`) als eigener Abschnitt „Schalter“.

## 9. Offene Fragen

1. Hardware im Kurs: Gibt es am Übungskoffer echte Schalter, oder wird ein Schalter mit einem Taster nachgestellt (Taster festhalten)? Davon hängt ab, ob Variante C im Kurs vorgeführt werden kann.
2. Am Hardware-Koffer zu prüfen: ob `logiBUS_IX.IND` nur bei einer Pegeländerung kommt (siehe Abschnitt 4).
