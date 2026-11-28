# SecurePacket Analyzer Pro

A pre-alpha Python foundation for passive network traffic analysis, with configuration, workspace, plugin, reporting, backup, update, accessibility, diagnostics, and security modules built around Scapy and PySide6.

> **Status:** This is early scaffolding, not a finished sniffer. `securepacket` / `python -m src` initializes settings, logging, and workspaces and then prints a status summary. The `src/capture/` and `src/gui/` packages currently contain module docstrings only; live Scapy capture and the PySide6 window are not yet wired into the entry point. There are no prebuilt installers in this repository.

## What is in the repository

- **Configuration** — `src/config/defaults.toml` plus validated TOML/JSON overrides through `SettingsManager`. Telemetry and analytics default to `false`.
- **Workspaces** — `WorkspaceManager` persists named analysis workspaces under the app data directory.
- **Plugins** — `src/plugins/base.py`, `loader.py`, and `manager.py` provide a plugin API, discovery, configuration, and health monitoring; user plugins go in `plugins/`.
- **Reporting** — `ReportManager`, ten built-in report templates, and exporters for CSV, JSON, HTML, Markdown, XML, and PCAP metadata. `ExportFormat.PDF` is declared but has no exporter implementation.
- **Analysis models** — packet, host, connection, protocol, bandwidth, and reporting data classes in `src/analysis/`.
- **Backup and updates** — `src/core/backup.py` and `src/core/updater.py` implement entries/checksums and SHA-256-verified update flow with rollback support.
- **Diagnostics and accessibility** — performance snapshots, keyboard shortcuts, themes, icons, and fonts under `src/diagnostics/` and `src/accessibility/`.
- **Security and services** — safe file I/O, an event bus, service registry, notifications, and scheduler scaffolding.

Runtime dependencies declared in `pyproject.toml`: PySide6 >= 6.6, Scapy >= 2.5, SQLAlchemy >= 2.0, PyQtGraph >= 0.13. Python 3.12 or newer is required.

## Install and run

```bash
git clone https://github.com/anya12forger12-max/securepacket-analyzer-pro.git
cd securepacket-analyzer-pro
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
pip install -r requirements-dev.txt
```

`./install.sh` performs the venv creation, `pip install .`, and dev-requirements install in one step. Activate the environment afterwards with `source .venv/bin/activate`.

Launch the current entry point:

```bash
python -m src
# or, after pip install -e .
securepacket

securepacket --version
securepacket --log-level DEBUG
securepacket --config /path/to/defaults.toml
```

`--config` accepts a TOML file and uses its parent directory for settings; a missing or invalid path exits with code `2`. Startup prints the config directory, workspaces directory, workspace names, and effective log level.

## Build

```bash
pip install build pyinstaller
python scripts/build.py --platform auto
python scripts/build.py --platform linux --format package
python scripts/build.py --clean --platform auto
```

`scripts/build.py` builds a wheel/sdist and a one-file PyInstaller executable, then writes `dist/checksums.txt`. Its Windows installer, Linux package, and macOS DMG branches print informational messages only: external packaging tooling is still required. CI additionally verifies `python -m build` and importing `src.core.app:main`.

## Tests

```bash
pytest
# CI's offscreen form:
pytest -p no:pytest-qt --cov=src --cov-report=xml -v
```

The test suite mocks PySide6 where needed and focuses on the configuration, plugin, update, backup, performance, and event-bus modules.

## Project structure

```text
src/
├── core/          # app entry point, backup, updater
├── config/        # defaults.toml and SettingsManager
├── analysis/      # packet/host/connection/report data models
├── reports/       # templates, report manager, exporters
├── plugins/       # plugin base, loader, manager
├── security/      # safe file I/O and validation
├── accessibility/ # keyboard, shortcuts, manager
├── diagnostics/   # performance and diagnostics
├── workspace/     # workspace persistence
├── services/      # event bus and service registry
├── capture/       # Scapy capture namespace (scaffolding)
└── gui/           # PySide6 namespace (scaffolding)
plugins/           # directory for user-installed plugins
scripts/           # build and release helpers
tests/             # pytest suite
```

## Responsible use

This project is intended for defensive monitoring. Only capture traffic on networks you own or have explicit written authorization to analyze. Packet captures can contain personal data: store them securely, follow applicable law, and redact sensitive payloads before sharing reports.

## License and credits

GNU General Public License v3.0 (`GPL-3.0-only` in `pyproject.toml`). See [LICENSE](LICENSE) for the license text. Authored as the SecurePacket Team project (per `pyproject.toml`); no upstream fork is recorded.

- Security reports: [SECURITY.md](SECURITY.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)
- Onboarding and troubleshooting: [ONBOARDING.md](ONBOARDING.md), [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Issues: <https://github.com/anya12forger12-max/securepacket-analyzer-pro/issues>

## Quick start — 1 or 2 commands

```bash
./setup.sh          # install dependencies
./setup.sh run      # start the project (when a run target exists)
```

`setup.sh` detects this repository's build system and installs the right toolchain
dependencies. Use `./setup.sh test` to run the available checks. If a project has no
standard run target, the script prints the correct command from the sections above.
