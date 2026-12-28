"""Baut ein Pool-Projekt mit Pool Maker statt mit dem ISO-Designer und GcfScript.py.

    python build_pool.py --pool-dir ISO-DesignerProjects/Workspace_Servo/DefaultPool

--pool-dir ist relativ zu Ventilsteuerung/, wie bei den anderen Skripten hier. Geschrieben
werden Output/<Projekt>.iop, Output/<Projekt>.iop.h und die .gcf-Dateien laut poolmaker.toml
im Projektordner. Bei Fehlern im Pool wird nichts geschrieben.

Pool Maker ist ein eigenes Repo (ms-pool-maker). Gesucht wird es im Ordner aus der
Umgebungsvariable POOL_MAKER, sonst neben diesem Repo.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("-d", "--pool-dir", required=True)
args = parser.parse_args()

tool = Path(os.environ.get("POOL_MAKER") or BASE.parent.parent / "ms-pool-maker")
if not (tool / "poolmaker" / "__main__.py").is_file():
    sys.exit(f"Pool Maker nicht gefunden: {tool}\nRepo ms-pool-maker dorthin klonen oder POOL_MAKER auf den Ordner setzen.")
pool_dir = (BASE / args.pool_dir.replace("\\", "/")).resolve()
projects = list(pool_dir.glob("*.jvp"))
if len(projects) != 1:
    sys.exit(f"{pool_dir}: genau eine .jvp erwartet, gefunden: {len(projects)}")
output = pool_dir / "Output" / f"{projects[0].stem}.iop"
sys.exit(subprocess.run([sys.executable, "-m", "poolmaker", str(projects[0]), "-o", str(output)], cwd=tool).returncode)
