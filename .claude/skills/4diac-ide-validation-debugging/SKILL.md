---
name: 4diac-ide-validation-debugging
description: "Use whenever the user pastes 4diac IDE Problems-view messages (Validation Problem / Import Problem) and they must be fixed without access to the IDE: `Connection destination element/endpoint missing`, `Type '...' not found`, `Missing variable for value`, `Collision between A and B`, `Unused import`. Covers how to find the real cause from the file contents, why stale markers persist (IDE revalidates only on content change, `touch` is not enough, needs F5/Clean), how the IDE reads type names, how to inspect the IDE jars with javap, the exact collision formulas, and the bundled Python collision checker `collision_check.py` that reproduced every reported collision. Trigger on any pasted problem table with `4diac IDE Validation Problem` or when moving/adding blocks in `.SUB`/`.fbt` networks."
---

# 4diac-IDE-Problemmeldungen ohne IDE beheben

Die Meldungen kommen aus dem Problems-View. Jede Zeile hat Resource, Path, Location.
Gleiche Datei erscheint mehrfach, wenn sie ueber mehrere Projekte verlinkt ist
(`/test_AX/External Libraries/...` und `/test_B/External Libraries/...`) - das ist **ein** Fehler.

## Meldungen und Ursachen

| Meldung | Ursache (so in der Praxis gefunden) |
|---|---|
| `Connection destination element missing: X` | Es gibt keinen FB/SubApp namens `X` im Netzwerk. Typisch: Plug/Socket eines SubApp-Typs wurde in `<EventConnections>`/`<DataConnections>` als `OUT.E1`/`OUT.D1` angesprochen. **Adapter-Pins (Plug/Socket) gehen nur in `<AdapterConnections>`.** Ereignis+Wert in einen Plug: ueber einen Konverter-FB (z. B. `adapter::conversion::unidirectional::AR_REAL_TO_R`: `REQ`+`OUT` -> `AR_OUT`) und dann `Konverter.AR_OUT -> Plug` als Adapter-Verbindung. |
| `Connection destination endpoint missing: P` | FB/SubApp existiert, aber der Pin `P` nicht in dessen *geladenem* Interface. Erst pruefen: steht `P` im Typ? Wenn ja -> veralteter Typ-Cache oder IDE-Eigenheit (siehe unten). Bei 128b war die Ursache nicht eindeutig; Workaround: die Verbindung entfernen (INIT wird automatisch verteilt). |
| `Type 'a::b::T' not found` | Typ nicht ladbar/registriert (Typ hatte beim ersten Laden Fehler) **oder** abhaengige Datei wurde nicht neu validiert (veralteter Marker). |
| `Missing variable for value: V` (Location `FB.PIN`) | Folgefehler: die Instanz ist ein Platzhalter (Typ unbekannt) **oder** der Typ ist ein **SubApp-Typ, aber mit `<FB ...>` statt `<SubApp ...>` instanziiert**. Immer pruefen: Dateiendung des Typs `.SUB` => Tag `<SubApp>`/`</SubApp>`. |
| `Multiple output connections on adapter` (Location `FB.Q`) | Ein Adapter-Ausgang (Source, z. B. `AX_SR.Q`) hat mehr als eine Verbindung in `<AdapterConnections>`. Adapter-Fanout ist strikt 1:1. Loesung: `adapter::events::unidirectional::AX_SPLIT_2` (`IN`, `OUT1`, `OUT2`; analog `AR_SPLIT_2` etc.) einfuegen: `Quelle -> SPLIT.IN`, `SPLIT.OUT1 -> Ziel1`, `SPLIT.OUT2 -> Ziel2`. Die IDE listet oft nur einen Pin; deshalb vorher alle Dateien auf mehrfach verwendete Source-/Destination-Pins in `AdapterConnections` scannen (Python/ElementTree, `Counter` ueber `Source`). Beim Einsetzen Platz fuer den SPLIT lassen und mit `collision_check.py` pruefen. |
| `Collision between A and B` | Bounding-Boxen zweier Bausteine ueberlappen (Formeln unten). Loesung: verschieben. |
| `Unused import '...'` | Import steht in `<CompilerInfo>`, wird aber nirgends verwendet (z. B. `BUTTON_SINGLE_CLICK` nach Umstellung `logiBUS_IE` -> `logiBUS_IXA`). Import-Zeile loeschen; vorher `grep -c` auf den Namen (muss 1 sein). |

## Veraltete Marker (wichtig)

- Marker liegen persistent in `<workspace>/.metadata/.plugins/org.eclipse.core.resources/.projects/<projekt>/.markers`
  (`strings -n 8 .markers | grep ...` zeigt den Inhalt) und ueberleben einen IDE-Neustart.
- Die IDE validiert eine Datei **nur bei Inhaltsaenderung** (der Typ-Eintrag prueft den Inhalt, `isFileContentChanged`).
  `touch` aendert nur den Zeitstempel und bewirkt **nichts**. Eine abhaengige Datei (z. B. SubApp, die einen
  reparierten Typ nutzt) wird **nicht** automatisch neu validiert.
- Also: Typ reparieren **und** die abhaengige Datei inhaltlich aendern (z. B. Remarks im `VersionInfo`), dann in der IDE
  Workspace aktualisieren (F5), im Zweifel Project -> Clean ueber alle Projekte.
- Verbleibende Meldungen nach F5/Clean sind echte Fehler - nicht weiter auf "veraltet" schieben (siehe `<FB>` vs `<SubApp>`).

## Typname: Regex auf den Dateiinhalt

Die IDE liest den vollen Typnamen per Regex aus dem Text: erstes `Name="(\w*)"` und danach
`packageName="([\w:]*)"` -> `package::Name`. Der Pfad ist egal. Folge: `Name=` darf nicht vor dem Typnamen in
einem anderen Attribut auftauchen; Paketname muss exakt zum Verwendungs-Typ passen.

## IDE-Jars mit javap untersuchen

Laufende IDE feststellen: `ps aux | grep -i 4diac` (hier `~/Schreibtisch/4diac-ide/`; nicht die alten Kopien unter
`~/eclipse` verwenden). Model-Plugin: `plugins/org.eclipse.fordiac.ide.model_<version>.jar`.

```bash
mkdir -p $SCRATCH/m && cd $SCRATCH/m && unzip -q -o <IDE>/plugins/org.eclipse.fordiac.ide.model_*.jar
javap -c -p -constants -cp . org.eclipse.fordiac.ide.model.libraryElement.impl.ConnectionAnnotations   # Verbindungsfehler
javap -c -p -constants -cp . org.eclipse.fordiac.ide.model.libraryElement.impl.FBNetworkAnnotations    # Kollisionen
javap -c -p -constants -cp . org.eclipse.fordiac.ide.model.helpers.FBShapeHelper                        # Bausteingroesse
javap -c -p -cp . 'org.eclipse.fordiac.ide.model.dataimport.ConnectionHelper$ConnectionBuilder'        # Endpunkt-Aufloesung
```

Meldungstexte stehen in `plugin.properties` (`ConnectionAnnotations_DestinationEndpointMissing=...`).
"destination endpoint missing" = Ziel-FB gefunden, Pin fehlt im Interface; "element missing" = FB nicht gefunden.

## Kollisionspruefung (Formeln, aus der IDE abgelesen und validiert)

- Bounds je Baustein: `x,y` aus dem XML (Modelleinheiten), Breite/Hoehe aus `FBShapeHelper`; Margins (`MarginLeftRight/TopBottom`)
  Default 0; Beruehren zaehlt nicht, nur echte Ueberlappung.
- Umrechnung: 19 px Zeilenhoehe = 100 Einheiten (1 px = 100/19). `IEC61499_LINE_HEIGHT = 100`.
- **Hoehe** = (max(EvIn,EvOut) + 2 + max(In,Out) + InOut + max(Plugs,Sockets)) * 100 + 7 px (~36.8).
  Nur **sichtbare** Pins zaehlen: Parameter mit `<Attribute Name="Visible" Value="false"/>` blenden den Pin aus.
- **Breite** = max(Name*Wc + 5 px, min(Typname ohne Paket,121)*Wc + 47 px (der volle Name `pkg::Name` ueberzaehlt: Fehlalarme in fast jeder Uebung; Checker-Option `--full`), maxEvIn + maxEvOut, maxDatenIn + maxDatenOut),
  Pin-Breite = min(Label,60)*Wc + 12 px (Adapter 17 px, InOut 18 px). Zeichenbreite `Wc` ~ 46.5-49 Einheiten
  (8 px Standard; real kalibriert), mit 46.5/47/48 pruefen.
- STRUCT_MUX/DEMUX haben dynamische Pins (StructuredType) -> nur geschaetzt; der Checker ignoriert sie standardmaessig.
- Ein Python-Nachbau (`collision_check.py`) lieferte fuer alle gemeldeten Kollisionen in `test_AX/Uebungen` exakt die
  IDE-Liste (0 Extras); nicht nachbildbar blieb eine Kollision mit leerem Namen (`Q3` und ``).

```bash
python3 .claude/skills/4diac-ide-validation-debugging/collision_check.py --ws Ventilsteuerung/4diacIDE-workspace --wc 47 \
    Ventilsteuerung/4diacIDE-workspace/test_AX/Uebungen/Uebung_141_AX.SUB
```

## Kollisionen aufloesen

1. Checker auf die gemeldete Datei laufen lassen (Wc 46.5, 47, 48), Positionen/Groessen der Beteiligten ausgeben.
2. Bevorzugt entlang einer Achse verschieben, wo Platz ist (Kette waagerecht -> x vergroessern; gestapelte Bausteine -> y). Luecke >= ~150 Einheiten.
3. An verschobenen Bausteinen die Leitungsknicke der angeschlossenen Verbindungen entfernen (`dx1`, `dx2`, `dy`) - die IDE routet neu.
4. Erneut pruefen, dass keine neue Kollision entsteht (auch gegen STRUCT-Bausteine mit `--struct` grob gegenchecken).
5. Kollisionen in Dateien, die nicht zur eigenen Aenderung gehoeren (z. B. aus `develop`), nicht still mitreparieren, sondern melden.

## Haeufige Fallen

- `.sys`/Projektdateien mit eigenen IDE-Aenderungen des Nutzers nicht anfassen.
- Pin-Namen von Funktionen (`.fct`): Rueckgabewert hat leeren Namen -> Endpunkt `Name.` (Punkt am Ende) ist gueltig.
- Pin-Pruefskripte muessen `.fct` mit indizieren, sonst falsche Treffer.
