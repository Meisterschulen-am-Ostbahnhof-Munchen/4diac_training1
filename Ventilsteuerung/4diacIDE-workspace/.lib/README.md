# Bibliotheken

Wir verwenden ausschliesslich Bibliotheken in Version **3.0.0**.

Aeltere Versionen (z.B. 1.0.0) sind nicht zu verwenden, auch wenn sie
in der 4diac-IDE-Typbibliothek vorhanden sind.

## Auf logiBUS noch nicht unterstützt (geplant)

- **powerlink-3.0.0**: POWERLINK-Manager (`POWERLINK_MN`) und
  B&R-X20-Klemmen. Das FORTE-Modul braucht den Stack openPOWERLINK
  und direkten Ethernet-Zugriff. Derzeit läuft es nur mit FORTE unter
  Linux. Für logiBUS gibt es noch keinen ESP-IDF-Port, keine Firmware
  und keine ELF, ein Deploy scheitert dort mit „unknown type“. Die
  Unterstützung auf logiBUS ist geplant.
