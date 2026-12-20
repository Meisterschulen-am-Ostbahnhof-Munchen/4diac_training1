# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Training material for Eclipse 4diac (IEC 61499 / IEC 61131-3) on logiBUS® controllers (ESP32, FORTE runtime) with ISOBUS VT HMIs. Most content is **4diac XML type files** (`.SUB`, `.fbt`, `.adp`, `.dtp`, `.sys`) edited in the 4diac IDE, plus ISO-Designer VT pools, Python helper scripts and small Vue web clients. The docs, commit messages, comments and file names are in German. Write in German when adding to them.

`AGENTS.md` lists the skills. Use `.claude/skills/iec61499-creator` when you create or edit IEC 61499 elements. The other skills in `.claude/skills/` cover `.gcf`, `.jop`/`.jvi`, VT icons and the web mirror. Read the matching skill before you hand-edit those formats.

## Layout and how the pieces connect

- `Ventilsteuerung/4diacIDE-workspace/` is the 4diac IDE workspace. Each `test_*` folder is an IDE project with its own `MANIFEST.MF`, which lists the required libraries and their versions:
  - `test_B`: exercises with plain I/O FBs and event/data connections (e.g. `logiBUS_IX`, `logiBUS_QX`).
  - `test_AX`: the same exercises in **AX style**, using the unidirectional adapters from `.lib/adapter-3.0.0/.../unidirectional` (`logiBUS_IXA`, `logiBUS_QXA`, `AX_BLINK`, …) connected via `<AdapterConnections>`. An AX exercise is `Uebung_<n>_AX.SUB` and corresponds to `test_B/Uebungen/Uebung_<n>.SUB`. `test_AX/scripts/CompareUebungen_B_AX.pl` lists the AX exercises that are still identical to B.
  - `test_VV`: distributed processing over several devices.
  - `.lib/`: the shared libraries, used **only in version 3.0.0** (see `.lib/README.md`), some with prebuilt ELFs under `.lib/<Lib>-<Ver>/elf/{riscv32,xtensa}/`. `MyLib_*` are project-local libraries.
- **Exercises have no I/O pins.** The system (`test_*/sys/**/*.sys`) holds a SubApp `Control` whose `Type` points to the active exercise, e.g. `Uebungen::Uebung_186_AX`. To switch exercises, change only that `Type`. `scripts_central/uebung_waehlen.py`, launched via `RunSkript_UebungWaehlen_*.bat`, does exactly this. `Meins/` holds further subapps in the same shape.
- `Uebungen/const/UT/*.gcf` are **generated** VT constants (`GcfScript.py` from the ISO-Designer output `.iop.h`/`.jop`). Never hand-edit them. Change the pool or the generator and regenerate.
- `Ventilsteuerung/ISO-DesignerProjects/Workspace_*` are the VT pools. `Ventilsteuerung/Web-Clients/apixon-*-client` are Vue 3/Vite single-file OPC UA test pages, deployed to the controller. `Ventilsteuerung/boot-files/` holds the `.fboot` files and the `*.libs.json` manifests.
- `Ventilsteuerung/scripts_central/` contains Python scripts (**standard library only**, no hardcoded project paths). Each `test_*/scripts/RunSkript_*.bat|.sh` is a thin per-project wrapper around them and is exposed in the IDE via `test_*/Launches/*.launch`. `Ventilsteuerung/DEPLOY_SCRIPTS.md` explains which script does what: build pool → GCF, libs manifest, deploy, ELF preload.
- `internal-scripts/` holds the release tooling:
  - `sync_lib/` pushes `.lib` into the other 4diac repos listed in `lib_sync.toml`.
  - `sync_empty/` syncs to `4diac_training1_empty` (configured in `empty_sync.toml`).
  - `release_firmware.py` attaches the firmware assets to a GitHub release.

## Commands

```bash
# Validate an IEC 61499 file against the schemas (the CI runs this on changed type files; needs lxml)
python .claude/skills/iec61499-creator/scripts/validate.py <file.SUB|.fbt|.adp|...>

# VersionInfo check (the CI runs it on PRs): entries must be sorted newest date first
python .github/scripts/check_versioninfo.py [--strict] [files...]   # no args = all tracked type files

# Python lint (rules pinned in .ruff.toml)
ruff check .

# Web clients (each folder under Ventilsteuerung/Web-Clients/; build_all.bat builds all of them)
npm --prefix Ventilsteuerung/Web-Clients/apixon-diodo-client ci
npm --prefix Ventilsteuerung/Web-Clients/apixon-diodo-client run build            # also: type-check, test, test:coverage
npm --prefix Ventilsteuerung/Web-Clients/apixon-diodo-client exec vitest run <file>  # single test file
```

The deploy and preload scripts **really upload to the controller and have no dry run**. They also don't reboot the node and don't build anything.

## Editing 4diac type files

- When you change a `.SUB`/`.fbt`/`.adp`, add a new `<VersionInfo>` entry **at the top**. The CI fails if the dates are not in descending order.
- The type name in `Name="..."` must match the file name. The package (`Uebungen::…`, `logiBUS::io::DI::…`) follows the folder.
- Long `Comment="..."` attributes can be broken by an IDE resave bug. See the `4diac-gcf-editing` skill.
- You don't need to wire unconnected `EInit` events (e.g. `INIT` on `logiBUS_IXA`/`QXA`, `INIT_REQ` on `AOption_EVENT_TO_X`). The `EMB_RES` triggers them automatically, so set only `QI` (or the equivalent input) as a `Parameter`. Don't add `E_RESTART`/`E_MERGE` scaffolding.
- Any new FB type in a library that ships ELFs (`.lib/<Lib>/elf/`) needs a rebuilt ELF. That includes Composite FBs. The ELFs are built in a separate session (ELFMASTER), so state this explicitly whenever you propose a new type.
- This is a generic training repo. Branch, file, type and exercise names must not contain customer-specific terms, even when a pattern comes from a customer project (e.g. `Sollwertmarker`, not `Hangausgleich`).
- Known open issue: `PositionMarkerFS` (PR #177) computes in design pixels of a 480×480 mask, so it breaks on VTs with a different mask size. Keep this in mind when extending that code.

## Git and release workflow

- Work happens on `develop` through feature branches and PRs into `develop`. Commit and PR titles are in German and squash merges end in `(#nnn)`. Merge only when the user asks.
- There are several clones of this repo (e.g. `C:\git\ms`, `C:\git2\ms`, `C:\git\proj3`), and the user often works in parallel in the same clone and switches branches themselves. Before every edit, check `git branch --show-current`.
- This is not an upstream eclipse-4diac repo. Strict contribution formalities (one commit per PR, no follow-up commits) don't apply here.
- The exercises are documented in Wiki 4.2 (`4diac-exercises-docs`) and the libraries in Wiki 4.1 (`4diac-library-reference-docs`). Both are separate repos.
- Releases (`v0.28z` …) go like this:
  1. Create a branch `release/0.xx` from `develop` and merge it into `main` with `--no-ff`.
  2. Set an annotated tag and run `gh release create vX --latest --verify-tag`.
  3. Run `python internal-scripts/release_firmware.py --tag vX --build <logiBUS build> --upload --notes --prev-build <prev>`. The firmware builds live on the team drive under `Public/Visuelle-Programmierung/Flash_Controller/logiBUS/<build>`.
  4. Publishing the release triggers the `sync-lib`, `sync-empty` and `cards-dispatch` workflows, which open sync PRs in the other repos.
