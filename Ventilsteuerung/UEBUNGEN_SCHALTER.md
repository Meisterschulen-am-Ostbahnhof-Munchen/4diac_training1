# Übungen für Schalter (rastend) – Konzept

Stand: 2026-12-20, Entwurf. Branch `feature/uebungen-schalter`.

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

**Vorschlag:** A als Grundform in allen Schalter-Übungen. B und C jeweils in einer eigenen Vergleichsübung zu den Grundlagen.

## 3. Welche Übungen eine Schalter-Variante bekommen

Nur dort, wo es um Ein und Aus geht. Übungen, die gerade den Klick, den Doppelklick oder den langen Druck üben, bleiben Taster-Übungen.

| Gruppe | Taster-Übungen | Schalter-Variante |
|---|---|---|
| Ein/Aus | `004a`, `004a2…a5`, `004a10a/b` | Schalter direkt auf den Ausgang (A), Vergleich mit B und C |
| Zwei Ausgänge, verriegelt | `004b`, `004b2`, `004b3`, `004b3b/c` | zwei Schalter, die Verriegelung im Programm (beide ein → was dann?) |
| SR-Flip-Flop | `006`, `006a`, `006a2…a4`, `006b` | Schalter ersetzt das SR. Übung: „Wann braucht man das SR noch?“ (Not-Aus-Taster plus Betriebsschalter) |
| Blinker | `007a1…a4`, `007b`, `007c` | Blinker läuft, solange der Schalter ein ist (`E_PERMIT` oder `QI` von `E_CYCLE`) |
| Zähler | `080`, `080b…f`, `081`, `082`, `083` | zählt beim Einschalten (Flanke aus `IND` mit `IN = TRUE`, z. B. `E_SWITCH`) |
| Schrittketten, Lauflicht | `035…063` | Start/Stopp per Schalter: Kette läuft, solange „Ein“; „Aus“ stoppt oder setzt zurück |
| Speichern | `004a11a/b` | entfällt; der Schalter speichert selbst (Hinweis in der Doku) |

Erste Lieferung: die Gruppen **Ein/Aus**, **SR-Flip-Flop** und **Blinker**. Die übrigen Gruppen folgen, wenn die Grundform passt.

## 4. Benennung und Ablage

- Neue Übungen in `test_B/Uebungen` mit dem Suffix `_S`, z. B. `Uebung_004a_S.SUB` neben `Uebung_004a.SUB`. Es gibt bisher keine Datei mit `_S`.
- Kommentar der Übung beginnt mit „Schalter:“, damit man sie in der Liste von `uebung_waehlen.py` sofort erkennt.
- AX-Fassungen (`Uebung_004a_S_AX.SUB` mit `logiBUS_IXA`) erst, wenn die test_B-Fassungen abgenommen sind; Vorgehen nach dem Skill `4diac-ax-uebungen-umstellung`.
- Keine neuen FB-Typen nötig, deshalb auch keine neuen ELFs.
- Doku der Übungen im Wiki 4.2 (`4diac-exercises-docs`) als eigener Abschnitt „Schalter“.

## 5. Offene Fragen

1. Grundform A (`logiBUS_IX` mit `REQ` beim Start) für alle Schalter-Übungen, oder B als Grundform?
2. Suffix `_S` oder ein eigener Nummernblock (nach `Uebung_232`)?
3. Umfang der ersten Lieferung: nur Ein/Aus, SR und Blinker, oder gleich alle Gruppen aus Abschnitt 3?
4. AX-Fassungen gleich mit anlegen oder später?
5. Hardware im Kurs: Gibt es am Übungskoffer echte Schalter, oder wird ein Schalter mit einem Taster nachgestellt (Taster festhalten)? Davon hängt ab, ob Variante C im Kurs vorgeführt werden kann.
