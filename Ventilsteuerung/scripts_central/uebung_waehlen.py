#!/usr/bin/env python3
"""Übung wählen: stellt das SubApp „Control“ im System (sys/**/*.sys) auf eine
andere Übung um – statt Rechtsklick → „Change Type“ in der 4diac IDE.

Die Nummer steht auf der Einzelkarte (Uebung_161_AX_single.pdf → „161“):
Nummer eintippen, Enter. Führende Nullen sind egal („1c2“ = „001c2“).
Oder im Suchfeld einen Begriff aus dem Titel tippen und doppelklicken.

Unter den Übungen stehen auch die eigenen Subapps aus dem Ordner Meins ohne Ein- und Ausgänge,
z. B. die InputOutputTester – Teil des Namens oder Kommentars tippen („DIDO“).

Geändert wird nur das Attribut Type des SubApps „Control“ in der .sys-Datei;
die 4diac IDE liest die Datei danach neu ein (Launch mit Refresh ${project}).

Aufruf:
    python uebung_waehlen.py <Projektordner>            (Fenster)
    python uebung_waehlen.py <Projektordner> 161        (ohne Fenster)
    python uebung_waehlen.py <Projektordner> --liste
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

CONTROL = "Control"
_CONTROL_TAG = re.compile(r'<SubApp\b[^>]*\bName="' + CONTROL + r'"[^>]*>')
_TYPE_ATTR = re.compile(r'\bType="([^"]*)"')


MEINS = "Meins"


@dataclass
class Uebung:
    key: str        # wie auf der Karte, ohne Projekt-Endung: "161", "001c2", "028a2_AR";
                    # bei eigenen Subapps aus Meins\ der Name: "InputOutputTesterButton_DIDO_OPC_UA"
    type: str       # voller Typname: "Uebungen::Uebung_161_AX"
    title: str
    meins: bool = False

    @property
    def label(self) -> str:
        text = f"{self.key} – {self.title}" if self.title else self.key
        return f"[{MEINS}] {text}" if self.meins else text


class Fehler(Exception):
    pass


def _norm(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"^(übung|uebung)[\s_:-]*", "", s)
    s = s.replace("_single.pdf", "").replace(".pdf", "").replace(".sub", "")
    return s.lstrip("0") or "0"


def find_sys(project: Path) -> Path:
    hits = [p for p in sorted((project / "sys").rglob("*.sys"))
            if _CONTROL_TAG.search(p.read_text(encoding="utf-8"))]
    if len(hits) != 1:
        raise Fehler(f"Kein eindeutiges System mit SubApp „{CONTROL}“ in {project / 'sys'} "
                     f"(gefunden: {len(hits)})")
    return hits[0]


def suffix_of(names: list[str]) -> str:
    """Endung, die die meisten Übungen tragen: test_AX → "_AX", test_B → "" (keine)."""
    ends = [n.rsplit("_", 1)[1] for n in names if n.count("_") >= 2]
    best = max(set(ends), key=ends.count, default="")
    return f"_{best}" if best and not best[0].isdigit() and ends.count(best) * 2 > len(names) else ""


def load(project: Path) -> list[Uebung]:
    roots = []
    for f in (project / "Uebungen").glob("Uebung_*.SUB"):
        try:
            roots.append((f, ET.parse(f).getroot()))
        except ET.ParseError:
            continue
    suffix = suffix_of([r.get("Name") or f.stem for f, r in roots])
    out = []
    for f, root in roots:
        name = root.get("Name") or f.stem
        key = name[len("Uebung_"):]
        if suffix and key.endswith(suffix):
            key = key[:-len(suffix)]
        out.append(_entry(key, name, root))
    return sorted(out, key=_sort_key) + load_meins(project)


def _entry(key: str, name: str, root: ET.Element, meins: bool = False) -> Uebung:
    info = root.find("CompilerInfo")
    pkg = info.get("packageName", "") if info is not None else ""
    return Uebung(key, f"{pkg}::{name}" if pkg else name,
                  " ".join((root.get("Comment") or "").split()), meins)


def load_meins(project: Path) -> list[Uebung]:
    """Eigene Subapps aus Meins\\ (z. B. die InputOutputTester), die auf „Control“ passen:
    wie die Übungen ohne eigene Ein- und Ausgänge."""
    out = []
    for f in sorted((project / MEINS).rglob("*")):
        if f.suffix.lower() != ".sub" or not f.is_file():
            continue
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        iface = root.find("SubAppInterfaceList")
        if root.tag != "SubAppType" or (iface is not None and len(iface)):
            continue
        name = root.get("Name") or f.stem
        out.append(_entry(name, name, root, meins=True))
    return sorted(out, key=lambda u: u.key.lower())


def _sort_key(u: Uebung):
    m = re.match(r"(\d+)(.*)", u.key)
    return (int(m.group(1)), m.group(2).lower()) if m else (10 ** 6, u.key.lower())


def current(sys_file: Path) -> str:
    tag = _CONTROL_TAG.search(sys_file.read_text(encoding="utf-8")).group(0)
    return _TYPE_ATTR.search(tag).group(1)


def exact(uebungen: list[Uebung], text: str) -> Uebung | None:
    n = _norm(text)
    hits = [u for u in uebungen if _norm(u.key) == n]
    return hits[0] if len(hits) == 1 else None


def search(uebungen: list[Uebung], text: str) -> list[Uebung]:
    if not text.strip():
        return uebungen
    n, low = _norm(text), text.strip().lower()
    return [u for u in uebungen if _norm(u.key).startswith(n) or low in u.title.lower()
            or (u.meins and low in u.key.lower())]


def set_type(sys_file: Path, type_name: str) -> None:
    raw = sys_file.read_bytes()
    text = raw.decode("utf-8")
    m = _CONTROL_TAG.search(text)
    tag = _TYPE_ATTR.sub(lambda _: f'Type="{type_name}"', m.group(0), count=1)
    text = text[:m.start()] + tag + text[m.end():]
    sys_file.write_bytes(text.encode("utf-8"))


# ------------------------------------------------------------------- Fenster

def gui(project: Path, sys_file: Path, uebungen: list[Uebung]) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk

    by_type = {u.type: u for u in uebungen}
    root = tk.Tk()
    root.title(f"Übung wählen – {project.name}")
    root.geometry("760x520")

    now = tk.StringVar()

    def show_now():
        t = current(sys_file)
        now.set("Aktuell: " + (by_type[t].label if t in by_type else t))

    show_now()
    ttk.Label(root, textvariable=now, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
    ttk.Label(root, text="Nummer von der Karte eintippen und Enter – oder einen Begriff suchen "
                         "und doppelklicken:").pack(anchor="w", padx=10)
    q = tk.StringVar()
    entry = ttk.Entry(root, textvariable=q, font=("Segoe UI", 14))
    entry.pack(fill="x", padx=10, pady=6)
    frame = ttk.Frame(root)
    frame.pack(fill="both", expand=True, padx=10)
    lb = tk.Listbox(frame, font=("Segoe UI", 10), activestyle="none")
    sb = ttk.Scrollbar(frame, command=lb.yview)
    lb.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    lb.pack(side="left", fill="both", expand=True)
    status = tk.StringVar()
    ttk.Label(root, textvariable=status, foreground="#2e7d32").pack(anchor="w", padx=10, pady=6)
    shown: list[Uebung] = []

    def refresh(*_):
        shown[:] = search(uebungen, q.get())
        lb.delete(0, "end")
        for u in shown:
            lb.insert("end", u.label)
        cur = current(sys_file)
        for i, u in enumerate(shown):
            if u.type == cur:
                lb.itemconfigure(i, background="#e3f2fd")
        if shown:
            lb.selection_clear(0, "end")
            lb.selection_set(0)
            lb.see(0)
        status.set("" if shown else "Keine Übung gefunden")

    def choose(u: Uebung):
        try:
            set_type(sys_file, u.type)
        except OSError as e:
            messagebox.showerror("Übung wählen", f"{sys_file} nicht geschrieben:\n{e}")
            return
        show_now()
        status.set(f"Übung {u.key} eingestellt – die 4diac IDE lädt das System neu.")
        refresh()
        root.after(1500, root.destroy)

    def on_enter(_=None):
        u = exact(uebungen, q.get()) or (shown[0] if len(shown) == 1 else None)
        if u is None:
            status.set("Mehrere passen – bitte in der Liste doppelklicken" if len(shown) > 1
                       else "Keine Übung mit dieser Nummer")
            return
        choose(u)

    def on_double(_=None):
        if lb.curselection():
            choose(shown[lb.curselection()[0]])

    def to_list(_=None):
        if shown:
            lb.focus_set()
            return "break"

    q.trace_add("write", refresh)
    entry.bind("<Return>", on_enter)
    entry.bind("<Down>", to_list)
    lb.bind("<Double-Button-1>", on_double)
    lb.bind("<Return>", on_double)
    root.bind("<Escape>", lambda _: root.destroy())
    refresh()
    entry.focus_set()
    root.mainloop()


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    project = Path(argv[0]).resolve()
    try:
        sys_file = find_sys(project)
        uebungen = load(project)
        if not uebungen:
            raise Fehler(f"Keine Übungen in {project / 'Uebungen'}")
        if len(argv) == 1:
            gui(project, sys_file, uebungen)
            return 0
        if argv[1] == "--liste":
            for u in uebungen:
                print(u.label)
            return 0
        u = exact(uebungen, argv[1])
        if u is None:
            raise Fehler(f"Keine eindeutige Übung „{argv[1]}“ – passend: "
                         + ", ".join(x.key for x in search(uebungen, argv[1])[:10]))
        set_type(sys_file, u.type)
        print(f"{sys_file.name}: {CONTROL} = {u.type}")
        return 0
    except Fehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        if len(argv) == 1:   # aus der IDE ohne Konsole gestartet
            try:
                from tkinter import messagebox
                messagebox.showerror("Übung wählen", str(e))
            except Exception:  # noqa: BLE001
                pass
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
