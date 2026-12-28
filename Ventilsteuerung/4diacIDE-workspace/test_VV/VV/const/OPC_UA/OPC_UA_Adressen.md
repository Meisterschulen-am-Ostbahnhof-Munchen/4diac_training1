# OPC-UA-Adressen (`myOpcUaAddresses.gcf`)

Die OPC-UA-IDs für die Trainings `test_VV/sys/03_OPC_UA/Training_01` bis `_12`
werden in der GCF aus wenigen Grundwerten berechnet. Die Functions dafür stehen in
der Standard-Lib `opcua` (`eclipse4diac::opcua`). Der 4diac-Export wertet sie aus, im
Bootfile stehen die fertigen Strings.

## Stationen ändern: nur hier

```
PC_A : WSTRING := logiBUS::stations::Computers::C_11;
PC_B : WSTRING := logiBUS::stations::Computers::C_12;
```

- Die `.sys`-Dateien nutzen `PC_A`/`PC_B` als `MGR_ID`.
- Die Hosts `PC_A_HOST`/`PC_B_HOST` werden daraus mit
  `F_OpcUaHostFromMgrId` abgeleitet (`192.168.1.12:61499` -> `192.168.1.12`).
  Der Port steht einmal in `OPC_PORT` (4840).

Eine andere Station, etwa `C_13`, wirkt damit auf Deployment und alle Remote-IDs.

## Aufbau pro Signal

```
Q1_BROWSE       := "/Objects/DigitalOutput/Q1";     // Knoten, einmal
Q1_ID           := "1:s=Output_Q1";
Q1_LOCAL_READ   := eclipse4diac::opcua::F_OpcUaCreateReadId(Q1_BROWSE, Q1_ID);                                 // Station, die den Knoten hat
Q1_REMOTE_WRITE := eclipse4diac::opcua::F_OpcUaCreateRemoteWriteId(Q1_BROWSE, Q1_ID, PC_B_HOST, OPC_PORT);    // andere Station
```

| Function | Ergebnis |
|---|---|
| `F_OpcUaCreateReadId(browse, id)` | `opc_ua[READ;BROWSE,ID]` |
| `F_OpcUaCreateWriteId(browse, id)` | `opc_ua[WRITE;BROWSE,ID]` |
| `F_OpcUaCreateMethodId(browse, id)` | `opc_ua[CREATE_METHOD;BROWSE,ID]` |
| `F_OpcUaCreateRemoteReadId(browse, id, host, port)` | `opc_ua[READ;opc.tcp://HOST:PORT#;BROWSE,ID]` |
| `F_OpcUaCreateRemoteWriteId(browse, id, host, port)` | `opc_ua[WRITE;opc.tcp://HOST:PORT#;BROWSE,ID]` |
| `F_OpcUaCreateCallMethodId(browse, id, host, port)` | `opc_ua[CALL_METHOD;opc.tcp://HOST:PORT#;BROWSE,ID]` |
| `F_OpcUaCreateSubscribeId(browse, id, host, port)` | `opc_ua[SUBSCRIBE;opc.tcp://HOST:PORT#;BROWSE,ID]` |

- `id` mit `=` (z. B. `1:s=Output_Q1`) wird unverändert übernommen. Ein leeres `id`
  (`""`, z. B. bei Methoden) lässt `,ID` ganz weg.
- Die Functions kommen aus dem PR für eclipse-4diac/4diac-ide#3077 und liegen hier
  vorab in `.lib/opcua-3.0.0`.

Zusammengehörige Aktionen (siehe 4diac-Doku `opcua.adoc`):

| Lokal | passender FB lokal | Remote | passender FB remote |
|---|---|---|---|
| `READ` | `AX_SUBSCRIBE_1` / `SUBSCRIBE_n` | `WRITE` | `CLIENT_n_0` |
| `CREATE_METHOD` | `SERVER_0` | `CALL_METHOD` | `CLIENT_0` |

- Der Name-Suffix `*_LOCAL_*`/`*_REMOTE_*` ist geblieben, damit die SubApps
  unverändert weiterlaufen.
- `SW2_*` bündelt zwei Knoten in einer ID (mit `;` getrennt) für `SUBSCRIBE_2`/`CLIENT_2_0`.
  Die Lib kann bisher nur ein Paar. Bis dahin hängt `SW2_*_ID` per `CONCAT` das zweite
  Paar an das erste an (offene Frage im PR, nach ca. 3 Monaten wieder ansehen).
- `T18_*` (CREATE/DELETE von Objekt und Variable) hat keine Function in der Lib. Die IDs
  werden per `CONCAT` aus `T18_*_BROWSE` gebaut, damit der Pfad nur einmal dasteht.

- `T19_*` (Servo per Joystick, verteilt): `T19_SERVO_WRITE` legt auf PC_A den Knoten
  `/Objects/T19/Servo` an (`AW_PUBLISH_1`), PC_B abonniert ihn mit
  `T19_SERVO_REMOTE_SUBSCRIBE` (`AW_SUBSCRIBE_1`). Training_19b/19c nutzen dieselben IDs
  (19c mit `PUBLISH_1`/`SUBSCRIBE_1`). Details in
  `ISO-DesignerProjects/Workspace_Servo/SERVO_JOYSTICK_KONZEPT.md`.

- `T20_*` (zwei Achsen, Training_20/20b/20c): wie `T19_*`, aber je Servo ein Knoten,
  `/Objects/T20/Servo1` und `/Objects/T20/Servo2`.
  `T20_PAAR_WRITE`/`T20_PAAR_REMOTE_SUBSCRIBE` (Training_20d/20e) fassen beide Knoten in
  einer ID zusammen, für `AW_PUBLISH_2`/`AW_SUBSCRIBE_2` bzw. `PUBLISH_2`/`SUBSCRIBE_2`.

## Hinweise

- `Comment=` in der GCF kurz halten, sonst schneidet der Resave der IDE lange
  Kommentare ab. Ausführliches gehört in diese Datei.
- Geprüft: Die Bootfiles von Training_01 (PC_A und PC_B) sind vor und nach der Umstellung byte-identisch.
- Geprüft (2026-12-17, Umstellung von `MyLib_OPC` auf die Lib `opcua`): Die Bootfiles von
  Training_01, _04, _12 und _18 (je PC_A und PC_B) sind vor und nach der Umstellung
  byte-identisch. Diese vier decken alle Fälle ab: Methoden ohne NodeId, READ/WRITE mit
  NodeId lokal und remote, zwei Paare in einer ID (SW2) und CREATE/DELETE (T18).

## Offener Punkt: Adressierung der Knoten (2026-11-05)

Die Endpunkte hängen an festen IPs aus `logiBUS_stations/Computers.gcf`. Das passt nicht,
wenn eine Platine per Link-Local am PC hängt (169.254.x.x, aus der MAC abgeleitet, wechselnd).
Ein gemeinsamer Hostname hilft auch nicht: `logibus.local` melden mehrere Platinen, aufgelöst
wird zufällig eine davon. Dasselbe Problem hat der ELF-Preload.

Mögliche Lösung: ein eindeutiger Name je Platine (z. B. `logibus-<MAC-Ende>.local`), genutzt
von Preload, Deploy und als `MGR_ID`/OPC-Endpunkt. Das muss die Firmware liefern (ELFMASTER).
Lokale Übungen mit `localhost` (`test_AX/Meins/OPC_UA_Lokal`) sind nicht betroffen.
