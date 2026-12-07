# 🚜 4diac Training: Ventilsteuerung & ISOBUS Automation

[![License](https://img.shields.io/badge/License-EPL%202.0-red.svg)](LICENSE.md)
[![4diac](https://img.shields.io/badge/Eclipse-4diac-purple)](https://www.eclipse.org/4diac/)
[![Standard](https://img.shields.io/badge/Standard-IEC%2061131--3-green)](https://en.wikipedia.org/wiki/IEC_61131-3)
[![Standard](https://img.shields.io/badge/Standard-DIN%20EN%2061131--3-green)](https://de.wikipedia.org/wiki/EN_61131-3)
[![Standard](https://img.shields.io/badge/Standard-IEC%2061499-green)](https://en.wikipedia.org/wiki/IEC_61499)
[![Standard](https://img.shields.io/badge/Standard-DIN%20EN%2061499-green)](https://de.wikipedia.org/wiki/EN_61499)
[![Protocol](https://img.shields.io/badge/Protocol-ISOBUS%20%2F%20J1939-orange)](https://en.wikipedia.org/wiki/ISO_11783)
[![MegaLinter](https://github.com/Meisterschulen-am-Ostbahnhof-Munchen/4diac_training1/actions/workflows/megalinter.yml/badge.svg)](https://github.com/Meisterschulen-am-Ostbahnhof-Munchen/4diac_training1/actions/workflows/megalinter.yml)

🇩🇪 Deutsch | 🇬🇧 [English](README.en.md)

Dieses Repository bietet eine umfassende Sammlung von Trainingsmaterialien, Beispielprojekten und Implementierungen für die **Ventilsteuerung** unter Verwendung von **Eclipse 4diac™**. Der Fokus liegt auf der mobilen Automation, insbesondere der Integration von **ISOBUS (ISO 11783)** Technologien.

Es eignet sich hervorragend für Schulungszwecke, Meisterkurse und Entwickler, die sich in die IEC 61131-3 / IEC 61499 Programmierung mit verteilten aber auch lokalen Steuerungssystemen einarbeiten möchten.

logiBUS® <https://www.logibus.tech/> 

## 📋 Inhaltsverzeichnis

- [Über das Projekt](#-über-das-projekt)
- [Hauptkomponenten](#️-hauptkomponenten)
- [Verwendete Technologien](#-verwendete-technologien)
- [Ordnerstruktur](#-ordnerstruktur)
- [Voraussetzungen](#-voraussetzungen)
- [Erste Schritte](#-erste-schritte)
- [Dokumentation & Übungsreihen](#-dokumentation--übungsreihen)
- [SEO & Schlagwörter](#-seo--schlagwörter)

---

## 📖 Über das Projekt

Das Hauptziel dieses Repositories ist die Demonstration einer **SPS-basierten Ventilsteuerung** im Kontext landwirtschaftlicher Anwendungen. Es verbindet die Logik-Programmierung (Funktionsbausteine) mit modernen HMI-Schnittstellen über ISOBUS Virtual Terminals (VT).

Enthalten sind zahlreiche Übungen (`Uebung_001` bis `Uebung_160`), die schrittweise von einfachen Logikgattern bis hin zu komplexen Sequenzsteuerungen und Kommunikationsprotokollen führen.

---

## ⚙️ Hauptkomponenten

### 1. Ventilsteuerung (Logic)

Implementierung der Steuerungslogik für Hydraulikventile.

- **Funktionen:** Zeitgesteuerte Abläufe, Verriegelungen, PWM-Ansteuerung.
- **Sicherheit:** Not-Halt-Routinen und Fehlerbehandlung.

### 2. ISOBUS Integration (HMI)

Vollständige Design-Projekte für **Virtual Terminals (VT)**.

- **ISO-Designer Projekte:** Enthalten Masken, Softkeys und Alarmmeldungen (`Workspace`, `Workspace_Joystick`, `Workspace_PWM`, `Workspace_PWM12`, `Workspace_TECU`, `Workspace_TC_SC`, `Workspace_Horse`, `Workspace_Scroll`, `Workspace_DIDO`).
- **Pool-Dateien:** `.jop`, `.jvi` und Bildressourcen für verschiedene Auflösungen (Monochrom & Farbe).
- **Task Controller (TC-SC):** Beispiele für Section Control (`.dvc` Dateien).

### 3. APIXON Web-Clients (OPC UA)

Browserbasierte Test-Clients (`Ventilsteuerung/Web-Clients/`) für den Zugriff über **OPC UA**, jeweils ohne zusätzliche Tools direkt im Browser nutzbar.

- **Technologien:** Vue 3, TypeScript, Vite (Single-File-Build), Vitest für Unit-/Coverage-Tests.
- **`apixon-diodo-client/`:** 8 digitale Eingänge, 12 digitale Ausgänge.
- **`apixon-pwm-client/`:** 12 PWM-Ausgänge (0-100 % Duty) inkl. Kanal-Ein/Aus-Schalter und Status-LED (Weiß/Grün/Rot).

### 4. Trainingsübungen

Eine strukturierte Reihe von Lernmodulen:

- Grundlagen der digitalen Logik (AND, OR, XOR).
- Zeitglieder (TON, TOF, TP).
- Zustandsautomaten und Sequenzen.
- Datenkonvertierung und Arrays.

---

## 🛠 Verwendete Technologien

- **IDE:** [Eclipse 4diac IDE](https://www.eclipse.org/4diac/) (IEC 61131-3 / IEC 61499 Standard)
- **Laufzeitumgebung:** Eclipse FORTE (4diac RTE)
- **HMI Design:** Jetter / Bucher ISO-Designer (für ISOBUS VT)
- **Kommunikation:** CAN-Bus, SAE J1939, ISO 11783 (ISOBUS)
- **Hardware-Ziele:** ESP32, PC (Soft-SPLC), Mobile Controller

---

## 📂 Ordnerstruktur

Ein kurzer Überblick über die wichtigsten Verzeichnisse:

```text
4diac_training1/
├── Ventilsteuerung/
│   ├── 4diacIDE-workspace/       # Haupt-Arbeitsbereich für 4diac Projekte
│   │   ├── test_AX/              # Übungsprojekte Serie AX (mit AX Adapter)
│   │   ├── test_B/               # Übungsprojekte Serie B (ohne AX Adapter)
│   │   ├── test_VV/              # Übungsprojekte Serie VV (Verteilte Verarbeitung)
│   │   └── .lib/                 # Bibliotheken (logiBUS®, isobus, iec61131, iec61499, OSCAT)
│   ├── ISO-DesignerProjects/     # HMI/VT Designs
│   │   ├── Workspace/            # Basis Pool für die meisten Übungen
│   │   ├── Workspace_Joystick/   # Joystick-Integration
│   │   ├── Workspace_PWM/        # PWM-Visualisierung (Einzelkanal-Showcase)
│   │   ├── Workspace_PWM12/      # PWM-Trainingsbeispiel (12 Kanäle)
│   │   ├── Workspace_TECU/       # Tractor ECU auslesen
│   │   ├── Workspace_TC_SC/      # Task Controller / Section Control Masken
│   │   ├── Workspace_Horse/      # Erweiterte HMI-Übung
│   │   ├── Workspace_Scroll/     # Scroll-/Listendarstellung
│   │   └── Workspace_DIDO/       # I/O-Testmasken (digital, 8 Ein-/12 Ausgänge)
│   ├── TaskController-SC/        # Section Control Konfigurationen (.dvc)
│   ├── boot-files/               # FORTE .fboot Startdateien für die Zielgeräte
│   ├── Web-Clients/              # Browserbasierte OPC-UA-Testclients (Vue/TypeScript/Vite)
│   │   ├── apixon-diodo-client/  # Digitale I/O (8 Eingänge, 12 Ausgänge)
│   │   └── apixon-pwm-client/    # 12 PWM-Ausgänge + Kanal-Schalter/Status
│   └── scripts_central/          # Python-Hilfsskripte (Bibliotheks-/Namenskonsistenz, Konvertierung)
├── .github/                      # CI-Workflows (u. a. Test-Coverage für die Web-Clients)
├── README.md
└── README.en.md
```

## ✅ Voraussetzungen

- [Eclipse 4diac IDE](https://www.eclipse.org/4diac/) (getestet mit `4diac-ide_3.2.0`, siehe `readme.txt`) inkl. Java-Laufzeitumgebung
- Jetter / Bucher **ISO-Designer** zum Bearbeiten der `.jop`/`.jvi` VT-Pool-Dateien
- **Node.js** (für die Web-Clients, z.B. `npm --prefix Ventilsteuerung/Web-Clients/apixon-diodo-client install && npm --prefix Ventilsteuerung/Web-Clients/apixon-diodo-client run build`, analog für `apixon-pwm-client`)
- **Python 3** (für die Hilfsskripte in `scripts_central/`)
- Optional: FORTE-Laufzeitumgebung (PC oder Zielgerät) zum Deployen der `.fboot`-Dateien

## 🚀 Erste Schritte

### 1. Projekt beschaffen

Sie haben zwei Möglichkeiten, die Dateien zu erhalten:

- **Option A: ZIP-Download (Einfach & Schnell)** Sie können den aktuellen Stand direkt als ZIP-Datei herunterladen. Dafür ist **kein Git-Client** notwendig.  
    📦 [**Hier geht es zu den Downloads / Releases**](https://github.com/Meisterschulen-am-Ostbahnhof-Munchen/4diac_training1/releases)

- **Option B: Repository klonen (Für Entwickler)** Nutzen Sie diese Methode, wenn Sie Versionskontrolle verwenden möchten:

    ```bash
    git clone https://github.com/Meisterschulen-am-Ostbahnhof-Munchen/4diac_training1.git
    ```

### 2. 4diac IDE starten

Wähle den Ordner `Ventilsteuerung/4diacIDE-workspace` aus dem heruntergeladenen Paket als deinen Workspace.

### 3. Bibliotheken importieren

Stelle sicher, dass die `isobus`, `logiBUS` und `iec61131` Bibliotheken korrekt im Pfad eingebunden sind.

### 4. Übung wählen

In `test_AX` und `test_B` steckt die Übung im SubApp `Control` des Systems. Statt
Rechtsklick → „Change Type“: **External Tools → `RunSkript_UebungWaehlen_AX.bat`**
(bzw. `_B`). Nummer von der Einzelkarte eintippen (`Uebung_161_AX_single.pdf` → `161`)
und Enter – oder einen Begriff aus dem Titel suchen und doppelklicken. Das Werkzeug
(`scripts_central/uebung_waehlen.py`) ändert nur `Type` von `Control` in der `.sys`;
die IDE lädt das System danach neu.

Unter den Übungen stehen (mit `[Meins]`) auch die eigenen Subapps aus dem Ordner `Meins`,
die wie die Übungen keine Ein- und Ausgänge haben – z. B. die InputOutputTester:
„DIDO“ ins Suchfeld tippen, doppelklicken.

### 5. Deploy

Nutze die `.launch`-Dateien im Ordner `Ventilsteuerung/4diacIDE-workspace/test_*/Launches` bzw. die `.fboot`-Dateien im Ordner `Ventilsteuerung/boot-files`, um die Applikation auf dein Zielgerät (oder FORTE PC) zu laden.

---

## 📚 Dokumentation & Übungsreihen

Detaillierte Anleitungen und Beschreibungen zu den einzelnen Übungspaketen finden Sie in unserer ReadTheDocs-Dokumentation. Die Doku ist auf drei Wikis aufgeteilt:

| Bereich | Beschreibung | Dokumentation |
| :--- | :--- | :--- |
| **Übungen AX** | Grundlagen der Ventilsteuerung (Serie AX) | [📘 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/4diac-exercises-docs/de/latest/Uebungen/test_AX/Uebungen_doc/) |
| **Übungen B** | Erweiterte Übungen ohne AX-Präfix | [📙 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/4diac-exercises-docs/de/latest/Uebungen/test_B/Uebungen_doc/) |
| **Versuche B** | Array-Verarbeitung & logiBUS-Adapter-Demos (Serie B) | [📗 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/4diac-exercises-docs/de/latest/Uebungen/test_B/Versuche_doc/) |
| **Übungen VV** | Verteilte Verarbeitung & Kommunikation | [🚀 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/4diac-exercises-docs/de/latest/Uebungen/test_VV/Uebungen_doc/Uebungen/) |
| **Bibliotheken** | FB- & Adapter-Referenz (alle Function Blocks & Adapter) | [📚 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/4diac-library-reference-docs/de/latest/) |
| **Grundlagen & Design Patterns** | IEC 61499-Konzepte, Entwurfsmuster (Modul 6) | [🧩 Zur Dokumentation](https://docs.ms-muc-docs.de/projects/visual-programming-languages-docs/de/latest/) |

Jedes der drei Wikis (4, 4.1, 4.2) hat auch ein herunterladbares PDF-Handbuch, verlinkt auf der jeweiligen Startseite.

## 🔍 SEO & Schlagwörter

**Themengebiete:**
`Automatisierungstechnik`, `Mobile Automation`, `Landtechnik`, `SPS Programmierung`, `Embedded Systems`

**Technologien:**
`Eclipse 4diac`, `FORTE`, `IEC 61131-3`, `IEC 61499`, `Function Block Diagram (FBD)`, `Structured Text (ST)`, `ESP32`

**Protokolle & Standards:**
`ISOBUS`, `ISO 11783`, `SAE J1939`, `CAN Bus`, `Virtual Terminal (VT)`, `Task Controller (TC)`

**Spezifisch:**
`Ventilsteuerung`, `Hydraulik`, `Meisterschule Projekt`, `Open Source PLC`

---

**Hinweis:** Dieses Projekt dient primär Bildungszwecken im Rahmen der Meisterschulen am Ostbahnhof München.

<https://www.ms-muc-docs.de/>

<https://www.ms-muc.de/>
