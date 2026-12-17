#!/usr/bin/env python3
"""Erzeugt <programm>.libs.json rein lokal, kein Netzwerkzugriff -
make_4diac_training1_deploy.py ist das Upload-Skript (braucht erreichbare
Knoten). Ersetzt das fruehere make_libs_manifest.sh (Bash-Original entfernt,
siehe Git-Historie Branch feature/elf-loader).

Schreibt standardmaessig nach boot-files/<fboot-name>.libs.json - mit --out
<Pfad> konfigurierbar (z.B. fuer einen Testlauf ohne die echte Datei zu
ueberschreiben).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from deploy_common import NODE_BASES, NODE_ORDER, VENTILSTEUERUNG_DIR, preload_libs_with_requires, resolve_local_path
from elf_libs_manifest_lib import NODE_ARCH, build_libs_manifest, resolve_required_libs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=None,
        help="Zielpfad fuer das Manifest (Default: boot-files/<fboot-name>.libs.json).",
    )
    args = parser.parse_args()

    written: list[str] = []
    skipped: list[str] = []

    for ip in NODE_ORDER:
        fboot_base = next((b for b in NODE_BASES.get(ip, []) if b.endswith(".fboot")), None)
        if fboot_base is None:
            continue

        fboot_path = resolve_local_path(fboot_base)
        if fboot_path is None:
            print(f"WARNUNG: {fboot_base} ({ip}) nicht gefunden - uebersprungen.")
            skipped.append(fboot_base)
            continue

        arch = NODE_ARCH.get(ip)
        if not arch:
            print(f"WARNUNG: Keine Architektur fuer {ip} in NODE_ARCH hinterlegt - {fboot_base} uebersprungen.")
            skipped.append(fboot_base)
            continue

        required_libs = resolve_required_libs(fboot_path)
        # Eine DVC steht immer in files[] (DVC_AUSWAHL.md), daher Manifest
        # auch ohne Libs - gleiche Regel wie make_4diac_training1_deploy.py.
        has_dvc = any(b.lower().endswith(".dvc") for b in NODE_BASES.get(ip, []))
        if not required_libs and not has_dvc:
            print(f"{fboot_base} ({ip}): keine bekannten ausgelagerten Libs referenziert - kein Manifest noetig.")
            continue
        if not required_libs:
            # Nur wegen der DVC: Grundausstattung als libs[], sonst verdraengt
            # das Manifest elf_grundausstattung.libs.json (nur EIN Manifest).
            required_libs = preload_libs_with_requires()

        node_files = [p for base in NODE_BASES.get(ip, []) if (p := resolve_local_path(base)) is not None]

        if args.out:
            out_path = Path(args.out)
        else:
            out_path = VENTILSTEUERUNG_DIR / "boot-files" / f"{fboot_path.stem}.libs.json"

        print(f"{fboot_base} ({ip}, {arch}): benoetigt {' '.join(required_libs)}")
        result = build_libs_manifest(arch, node_files, out_path, required_libs)
        if result.ok:
            try:
                shown_path = out_path.relative_to(VENTILSTEUERUNG_DIR)
            except ValueError:
                # --out kann ausserhalb von VENTILSTEUERUNG_DIR liegen (z.B.
                # fuer einen Testlauf) - relative_to() wuerde das mit einem
                # Traceback quittieren, obwohl das Manifest laengst korrekt
                # geschrieben wurde.
                shown_path = out_path
            print(f"  Geschrieben: {shown_path}")
            written.append(str(out_path))
        else:
            skipped.append(fboot_base)

    print("-" * 78)
    print(f"ZUSAMMENFASSUNG: {len(written)} Manifest(e) geschrieben, {len(skipped)} uebersprungen.")
    for p in written:
        print(f"  OK: {p}")
    for b in skipped:
        print(f"  UEBERSPRUNGEN: {b} (siehe Warnung/Hinweis oben)")

    # Nicht blind 0 zurueckgeben: ein uebersprungenes Manifest (fehlendes
    # .fboot, fehlende Architektur, build_libs_manifest() nicht ok) ist ein
    # echter Fehler, den aufrufende Shells/IDE-External-Tools/CI sonst nicht
    # von einem erfolgreichen Lauf unterscheiden koennten.
    return 1 if skipped else 0


if __name__ == "__main__":
    raise SystemExit(main())
