---
name: 4diac-subapp-wrapper-authoring
description: "Use whenever building or editing an AX adapter wrapper as a `.SUB` (SubAppType) in 4diac libraries such as MyLib_AX or OSCAT_adapter, e.g. wrapping an event-based FB (CAN Tx/Rx, GEN_SIN, counters, string converters) so it can be wired with AX/AR/AUI/AIS adapters. Covers: the AX-socket trigger pattern, how to fill adapter plugs (never E1/D1 in Event-/DataConnections), `<SubApp>` vs `<FB>` instantiation, INIT/INITO pass-through, converter table, AUI_CTU, generic InOut arrays, MANIFEST.MF/.project dependencies and the wrappers already built."
---

# 4diac AX-Wrapper als `.SUB` bauen

Wrapper sind SubAppTypes (`.SUB`) ohne ELF. Composite-FBs (`.fbt`) kann man ohne ELF nicht erzeugen, deshalb immer `.SUB`.
Typname = `packageName` + `::` + `Name`. Reihenfolge der Netzwerk-Abschnitte: `EventConnections`, `DataConnections`, `AdapterConnections`.

## 1. Trigger-Wrapper (Event-Eingang durch AX-Socket ersetzen)

Muster: AX-Socket `REQ` (bei Trigger-Wrappern mit zyklischem Senden `UPD`) -> `AX_X_TO_BOOL` (`AX_IN` -> `CNF` + `IN` BOOL) -> `iec61499::events::E_SWITCH` (`EI` <- `CNF`, `G` <- `IN`) -> `EO1` -> `REQ` des inneren FB.

- Verbindung `AX_IN` liegt in `<AdapterConnections>` (`REQ` -> `AX_X_TO_BOOL.AX_IN`), `CNF`->`EI` in Event-, `IN`->`G` in DataConnections.
- Verhaltensänderung: Der Wrapper feuert bei **jedem Tastendruck** (D1 = TRUE) statt nur bei `BUTTON_SINGLE_CLICK`. Bei `logiBUS_IE` -> `logiBUS_IXA` (ohne `InputEvent`) vorher in der Übung den Parameter und den Import `BUTTON_SINGLE_CLICK` entfernen, sonst meldet die IDE "Unused import".
- Alle übrigen Pins des inneren FB (Events, Vars, Fehlerausgänge) 1:1 durchreichen.

## 2. Adapter-Plugs NIE direkt mit E1/D1 verbinden

Falsch (IDE: "Connection destination element missing: OUT" / "OUT_1"):
`GEN_SIN.CNF -> OUT.E1` in EventConnections, `GEN_SIN.Out -> OUT.D1` in DataConnections.

Richtig: Plug über einen Konverter-FB befüllen und mit `<AdapterConnections>` verbinden:

```xml
<FB Name="AR_REAL_TO_R" Type="adapter::conversion::unidirectional::AR_REAL_TO_R"/>
<EventConnections>  GEN_SIN.CNF -> AR_REAL_TO_R.REQ </EventConnections>
<DataConnections>   GEN_SIN.Out -> AR_REAL_TO_R.OUT </DataConnections>
<AdapterConnections> AR_REAL_TO_R.AR_OUT -> OUT </AdapterConnections>
```

Plugs/Sockets des SubApp selbst stehen nur in `AdapterConnections` (Beispiel: `INI_AR.AR_OUT -> AR_SPLIT_2.IN`, `AR_SPLIT_2.OUT1 -> VALUEO`). Adapter-Fanout ist strikt 1:1, für mehrere Verbraucher `AR_SPLIT_2`/`AX_SPLIT_2` o. ä. nutzen (sonst IDE-Fehler `Multiple output connections on adapter`).

## 3. SubApp-Typen mit `<SubApp>` instanziieren, nicht `<FB>`

Ist der Typ ein SubAppType (z. B. `GEN_SIN_AR`, `MyLib::sys::...`), muss die Instanz `<SubApp Name=... Type=...>...</SubApp>` sein. Mit `<FB>` meldet die IDE "Missing variable for value: ..." an jedem Parameter (z. B. `GEN_SIN.PT/AM/OS/DL`). Parameter bleiben als `<Parameter>` in der Instanz.

## 4. INIT/INITO durchreichen

- EInit-Events (`INIT`/`INITO`) im SubApp-Interface nur dann exponieren, wenn die Übung sie verdrahtet (z. B. `AlPgnTxNew_TP_AX`). Nicht exponierte INIT-Pins des inneren FB werden automatisch initialisiert; bei den vier Tx/Rx-Wrappern wurden sie bewusst nicht exponiert.
- Problem: In Übung 128b meldete die IDE "Connection destination endpoint missing: INIT" für `F_LEN_ARRAY.CNF -> AlPgnTxNew_TP.INIT` (einziger Fall, in dem ein SubApp-INIT von einem normalen Event statt `INITO` gespeist wird; Ursache ungeklärt, Typ und Datei enthalten INIT). Workaround: Verbindung in der Übung entfernen, der TP-Baustein initialisiert sich selbst (Funktion und Reihenfolge nicht auf Hardware getestet).

## 5. Konverter-Tabelle (`adapter_conversion-3.0.0/typelib/unidirectional/*`)

| Konverter | Richtung / Pins |
|---|---|
| `AX_X_TO_BOOL` | `AX_IN` -> `CNF` + `IN` BOOL |
| `AX_BOOL_TO_X` | BOOL -> AX |
| `AUI_UI_TO_UINT` | `AUI_IN` -> `CNF` + `IN` UINT |
| `AUDI_UDI_TO_UDINT` | AUDI -> UDINT |
| `AR_TO_AUS` / `AUS_US_TO_USINT` | AR -> AUS -> USINT (`AUS_IN` -> `CNF` + `IN`) |
| `AR_TO_AUDI` | AR -> AUDI |
| `AR_REAL_TO_R` | `REQ` + `OUT` REAL -> `AR_OUT` |
| `AR_R_TO_REAL` | `AR_IN` -> `CNF` + `IN` REAL |
| `AIS_S_TO_STRING` | `AIS_IN` -> `CNF` + `IN` STRING |
| `AIS_STRING_TO_S` | `REQ` + `OUT` STRING -> `AIS_OUT` |
| `AE_E_TO_EVENT` | AE -> Event |
| `AD_TO_AUDI`, `AB_BYTE_TO_B` | AD -> AUDI, AB-Byte -> Byte |

Anbindung alter Event-Logik: String-Eingang (`StringValue_AIS`) -> `AIS_S_TO_STRING`, `.CNF` an den alten `IND`-Verbraucher, `.IN` an den alten String-Eingang. Ausgang: alter `.CNF` -> `STRING_TO_S.REQ`, alter String -> `.OUT`, `AIS_OUT` -> `Q_StringValue_AIS`.

## 6. Zähler: `AUI_CTU`

`adapter::events::unidirectional::AUI_CTU` hat Plain-Events `CU/R/CUO/RO`, Plug `Q` (AX), `CV` (AUI), Socket `PV` (AUI; mit `initval_AUI` `INIT_VAL` UINT#0 speisen). Ersetzt `E_CTU` (`CV` -> `AUI_UI_TO_UINT`). `AUDI_FB_CTU` ist flankenbasiert und kein Ersatz für Event-Zählen.

## 7. Generische InOut-Arrays

`<InOutVars><VarDeclaration Name="Data" Type="BYTE" ArraySize="*"/></InOutVars>` im SubApp-Interface und im Netzwerk `Data -> InnerFB.Data` in DataConnections durchreichen (Beispiel `AlPgnTxNew_TP_AX`). Ob die IDE das akzeptiert, in der IDE prüfen (Übung 128b).

## 8. Abhängigkeiten

Neue Wrapper-Typen aus fremden Bibliotheken brauchen in `MANIFEST.MF` der Bibliothek (z. B. MyLib_AX) je ein `<Required SymbolicName="..." Version="..."/>` (benutzt: `isobus_pgn 3.0.0`, `convert 3.0.0`, `iec61131-3 3.0.1`, `logiBUS_utils 3.0.0`, `OSCAT_adapter 3.0.0`) und in `.project` den passenden Link `External Libraries/<lib>` (`WORKSPACE_LOC/.lib/<lib>-<ver>/typelib` plus `MANIFEST.MF`). Auch ein *nachträglich* eingebauter Konverter braucht sein `Required` (Fall `GEN_SIN_AR`: `AR_REAL_TO_R` aus `adapter_conversion`, in `OSCAT_adapter` vorher entfernt, da ungenutzt). Die IDE zeigt das nicht immer als Fehler; deshalb nach jedem Wrapper-Umbau pro Bibliothek die Pakete aller verwendeten Typen gegen die `Required`-Liste prüfen. Vorbild: MyLib_B. Die Bibliotheken liegen unter `Ventilsteuerung/4diacIDE-workspace/.lib/`.

## 9. Gebaute Wrapper (Stand dieser Session)

- `MyLib_AX/sys`: `AlPgnTxNew8B_AX`, `AlPgnTxNew8Bcycl_AX` (Trigger `UPD`), `AlPgnTxNew_TP_AX` (mit INIT/INITO, InOut `Data`), `AlPgnRxNew8B_REQ_AX`, `DlPgnRequest_AX`, `CTU_TO_PCAN_Callback_AX`, `SIN_TO_PCAN_Callback_Byte_AX`, `SIN_TO_PCAN_Callback_DWord_AX`.
- `OSCAT_adapter/typelib/Engineering/signal_generators`: `GEN_SIN_AR` (`REQ`/`RST` Events, Inputs `PT/AM/OS/DL`, Plug `OUT` AR, kein Änderungsfilter).

## 10. Nach dem Bauen

- XML wohlgeformt, Endpunkte und Portnamen gegen die Typen prüfen (Funktionstypen `.fct` und `Name.`-Endpunkte sowie STRUCT_MUX/DEMUX-Pins sind dabei Sonderfälle/False Positives).
- Layout: neue Konverter-Blöcke nicht überlappen lassen (IDE meldet "Collision between"); Skill `4diac-ide-validation-debugging` beachten.
- Die IDE validiert abhängige Dateien nach Änderung eines Typs nicht automatisch neu; ein echter Inhaltsunterschied im abhängigen `.SUB` plus Refresh (F5) nötig, `touch` reicht nicht.
