---
name: 4diac-ax-uebungen-umstellung
description: "Use whenever Übungen aus `test_B/Uebungen` nach `test_AX/Uebungen` auf AX-Bausteine umgestellt werden (_IX -> _IXA, _AX/_AR/_AUDI/_AIS-Adapterbausteine statt Event-/Daten-Bausteinen), wenn Wrapper-SubApps in MyLib_AX/OSCAT_adapter dafür gebaut werden, oder wenn eine Liste der noch nicht umgestellten bzw. der zu testenden Übungen erstellt werden soll. Enthält Vorgehen, Mapping-Regeln, Ausnahmen, Entscheidungen des Users und Commit-Konventionen."
---

# test_B -> test_AX: Übungen auf AX-Bausteine umstellen

Branch: `feature/ax_uebungen_anpassung` (Basis `origin/develop`). Nichts pushen,
keinen PR öffnen, solange der User es nicht ausdrücklich sagt.

## 1. Vorgehen

1. **Unveränderte Kopien finden:** pro Übung die Multiset der Bausteintypen
   (`<FB|SubApp Type=...>`) aus `test_AX/Uebungen/Uebung_<n>_AX.SUB` mit
   `test_B/Uebungen/Uebung_<n>.SUB` vergleichen. Gleiche Multiset = nicht
   umgestellt. (Das Perl-Skript `test_AX/scripts/CompareUebungen_B_AX.pl` listet
   alle Übungen; die Typ-Multiset ist die schärfere Prüfung.)
2. **Kategorisieren:** (A) reiner Typtausch auf vorhandene AX-Bausteine,
   (B) Wrapper nötig, (C) bewusst unverändert lassen (siehe Abschnitt 4).
3. **Nur existierende Bausteine** benutzen: Ports und Typen gegen
   `.lib/*/typelib` und `test_AX` prüfen. Fehlt ein AX-Baustein, ist ein
   **Wrapper erlaubt** (Entscheidung des Users).
4. **Vorbild in develop suchen** (bereits umgestellte `_AX`-Übungen, z. B.
   012b/012j, 013, 015) und dessen Muster übernehmen, keine Sonderfälle erfinden.
5. **Testliste** schreiben (Abschnitt 6).

## 2. Mapping-Regeln

- `_IX` -> `_IXA` (immer).
- `_IE` -> `_IXA` **nur**, wenn der Verbraucher ein AX-Adapterbaustein/-Socket
  ist. Speist der Ausgang reine Events, bleibt `_IE` (z. B. 013/015: `Softkey_IE`
  mit `SK_RELEASED` speist Event-Eingänge von `AX_SR`).
- `_IEA` nur in ASR-Demos, nicht allgemein.
- IXA/Softkey_IXA liefern **Pegel** (IND/CNF -> `IN.E1`, Level `D1`), keinen
  `InputEvent` (`BUTTON_SINGLE_CLICK` entfällt, der Parameter und sein Import
  müssen raus, sonst "Unused import"). Verhaltensänderung: gesendet wird bei
  jedem Tastendruck statt nur beim Einzelklick. Im Test vermerken.
- **Bei `_IE`-Übungen muss die Ausgangsseite angepasst werden** (z. B. alle
  CAN-Tx/Rx-Übungen): der Verbraucher bekommt einen AX-Socket oder einen
  Konverter.
- Konverter liegen in `adapter_conversion-3.0.0/typelib/unidirectional/*`
  (z. B. `AX_X_TO_BOOL`, `AX_BOOL_TO_X`, `AR_TO_AUS`, `AUS_US_TO_USINT`,
  `AR_TO_AUDI`, `AUDI_UDI_TO_UDINT`, `AIS_STRING_TO_S`, `AIS_S_TO_STRING`,
  `AD_TO_AUDI`, `AB_BYTE_TO_B`, `AR_REAL_TO_R`). Zähler: `AUI_CTU`
  (`AUDI_FB_CTU` ist flankenbasiert, nicht verwenden).

## 3. Umgestellte Gruppen (Kurzüberblick)

- Kategorie A: 003b, 011b4-7, 131, 144, 146, 149d, 174 (+ 137c/139c, 141).
- CAN Tx/Rx mit neuen Wrappern in `MyLib_AX`: 124, 127, 128, 128b, 132, 148
  (`AlPgnTxNew8B_AX`, `AlPgnTxNew8Bcycl_AX`, `AlPgnTxNew_TP_AX`,
  `AlPgnRxNew8B_REQ_AX`, `DlPgnRequest_AX`).
- Callback-Datenquellen: 125, 126, 145 (`CTU_TO_PCAN_Callback_AX`), 126b, 126b2
  (`SIN_TO_PCAN_Callback_Byte/DWord_AX`, `OSCAT_adapter::...::GEN_SIN_AR`).
- Strings: 136b, 137b, 138b, 139b (AIS + `AIS_S_TO_STRING`/`AIS_STRING_TO_S`).
- INI/NVS: 012c, 012e, 012f, 012k, 012m (reiner Typtausch auf
  `INI_IN_AND_STORE_*`/`NVS_IN_AND_STORE_*`).

## 4. Bewusst NICHT umgestellt

- **017, 018, 018a, 026:** Event-Lehrübungen (`E_DELAY`, `E_RDELAY`, `E_REND`,
  `Softkey_IE` mit `SK_RELEASED`, Audio). Develop lässt dasselbe Muster stehen.
- **Struct-/Watch-Übungen ohne AX-Anschluss:** 120-123, 122b, 129, 130, 133-135,
  137, 139, 143, 149b, 149c (NmGetCfInfo, LOG_16, STRUCT_MUX/DEMUX, Rx-Ausgabe).
- **042/043:** `SCALE`/`SCALE_LIM` sind Funktionen ohne AR-Variante.
- **172/173/175, 039a:** `E_MUX_2/8`, `E_TABLE_CTRL`, `E_TimeOut`: keine
  AX-Entsprechung, sequence_ET liefert Pegel statt Events.
- **140:** `SYS_ONTIME` steht allein, kein Verbraucher.
- **031:** nicht anfassen (User hat uncommittete IDE-Änderungen; `hsv2rgb`/
  `strip_set_pixel` ohne AX-Variante).
- **020f4:** nutzt bereits AX-Typen.
- 136/138/142/147/149 (String-Trigger via `F_STRING_TO_BYTES_TERM`): möglich,
  aber riskant (Funktion mit generischem Array); nur auf Wunsch.

## 5. Entscheidungen des Users (verbindlich)

- Wrapper-SubApps dürfen neu erstellt werden (`.SUB` statt `.fbt`, ELF ist nicht
  erzeugbar).
- 137c/139c "anders lösen" (AIS_PUBLISH_1 + AIS_STRING_TO_S); 141 umbauen.
- Keine Sonderfälle erfinden; nur Develop-Regeln.
- `test_AX/Uebungen/Uebung_031_AX.SUB`, `test_AX/sys/Training_AX/test_AX.sys`
  und `test_AX_nicht_umgestellt.md` nicht anfassen/committen
  ("Nein, so lassen").
- Bei IDE-Fehlern nach dem Umbau: Fehler beheben, dabei keine fremden Dateien
  (`test_B`, `.sys`) ändern.

## 6. Testliste `test_AX_angepasste_Uebungen.md`

Ablage: `Ventilsteuerung/4diacIDE-workspace/`. Aufbau: Kopf (Branch, Anzahl,
"nur per Skript geprüft, nicht in IDE/Hardware"), danach Gruppen als Tabellen
`| [ ] Nr | Änderung | Prüfen |`, dann "Neue Bibliothekselemente" und "Besonders
prüfen (höchstes Risiko)". Die Liste ist ungetrackt; bei Änderungen
(z. B. entfernte INIT-Verbindung in 128b) mitpflegen.

## 7. Commit-Konventionen

- Nur **eigene** Dateien explizit stagen (`git add <pfad>`), nie `git add -A`.
- Commit-Message deutsch, Trailer am Ende:
  `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`
- Nicht pushen, keine Secrets/Zugangsdaten in Dateien oder Messages.
- Eine Gruppe (z. B. CAN-Wrapper + zugehörige Übungen) pro Commit.

## 8. Typische Nacharbeit nach dem Umstellen

- Wird ein Adapter-Ausgang (`AX_SR.Q`, `AX_BOOL_TO_X.AX_OUT` ...) von mehreren Bausteinen gelesen, muss ein `AX_SPLIT_2` dazwischen (Beispiel Uebung 141: `Drahtbruch.Q`, `Handle_da.Q`). Siehe Skill `4diac-ide-validation-debugging` (Meldung `Multiple output connections on adapter`).
- Nach dem Umstellen immer: Layout-Kollisionen und unused Imports pruefen (gleicher Skill, `collision_check.py`).

## 9. Review-Feedback Uebung 141 / 149d (Video des Users)

- **Nicht mischen:** Eine umgestellte Übung soll *einheitlich* Adapter nutzen. Kein `AD_D_TO_DWORD` + `F_DWORD_TO_UDINT` + `F_LT` + `AX_BOOL_TO_X` (Event-/Datenbausteine mit Adapter-Konvertern dazwischen). Stattdessen die durchgehende Adapterkette: `logiBUS_AI_MVA.IN (AD)` → `AD_TO_AUDI` → `AUDI_SPLIT_2` → `AUDI_LT`/`AUDI_GE` (Schwelle über `initval_AUDI`, INIT unverdrahtet) → `AX_PERMIT` (EO nur bei TRUE) → `AX_SR.S/R`. Vergleichsbausteine `adapter::iec61131::comparison::<TYP>_<LT|GE|...>` liefern direkt `AX` – kein `AX_BOOL_TO_X`.
- **Fanout über Split:** Jeder Adapter-Ausgang hat genau einen Verbraucher; mehrere Verbraucher über `AX_SPLIT_2`, `AUDI_SPLIT_2` usw.
- **Variable Arrays (`INOUT ARRAY[*]`) und Adapter:** Der User bezweifelt, dass Übungen mit variablem Byte-Array (`PROVIDE_ARR_4000_BYTE`, `F_STRING_TO_BYTES_TERM`, `AlPgnTxNew_TP`, z. B. 149d/144) vollständig auf Adapter umstellbar sind; das Array bleibt ein InOut an Standard-FBs. Dort nur den Teil umstellen, der Adapter sinnvoll nutzen kann, oder die Übung unverändert lassen – im Zweifel nachfragen.
