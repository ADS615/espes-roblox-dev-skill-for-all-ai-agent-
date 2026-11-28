#!/usr/bin/env python3
"""
install_importer.py — one-click setup for the Roblox Importer Bridge.

What it does:
  1. Creates the bridge home directory (~/.roblox_importer_bridge or --bridge-dir):
       <bridge>/pending/     queue of converted assets waiting for Studio
       <bridge>/completed/   imported payloads + results
       <bridge>/logs/        bridge.log
       <bridge>/config.json  port + paths consumed by the Studio plugin
  2. Copies the Studio plugin (roblox_plugin/ImporterPlugin.server.luau + plugin.json)
     into the Roblox Studio plugins folder for the current OS:
       Windows: %LOCALAPPDATA%/Roblox/Plugins
       macOS:   ~/Documents/Roblox/Plugins
       Linux:   Roblox Studio does not run; --dry-run only, plugin staged to <bridge>/plugin/
  3. Prints next steps (enable HTTP requests in Studio, start the bridge server).

Use --dry-run to see every action without touching the filesystem.
"""
import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PLUGIN_SRC = Path(__file__).resolve().parent / "roblox_plugin"
DEFAULT_PORT = 45771


class Installer:
    def __init__(self, bridge_dir: Path, dry_run: bool, port: int):
        self.bridge_dir = bridge_dir
        self.dry_run = dry_run
        self.port = port
        self.actions: list[str] = []

    def _mkdir(self, path: Path) -> None:
        self.actions.append(f"mkdir -p {path}")
        if not self.dry_run:
            path.mkdir(parents=True, exist_ok=True)

    def _copy(self, src: Path, dst: Path) -> None:
        self.actions.append(f"copy {src} -> {dst}")
        if not self.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    def _write_json(self, path: Path, payload: dict) -> None:
        self.actions.append(f"write {path}")
        if not self.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def studio_plugins_dir() -> Path | None:
        system = platform.system()
        if system == "Windows":
            base = os.environ.get("LOCALAPPDATA")
            return Path(base) / "Roblox" / "Plugins" if base else None
        if system == "Darwin":
            return Path.home() / "Documents" / "Roblox" / "Plugins"
        return None  # Linux / other: Studio not supported

    def run(self) -> int:
        print("== Roblox Importer Bridge installer ==")
        print(f"Bridge home : {self.bridge_dir}")
        print(f"Port        : {self.port}")
        print(f"Dry run     : {self.dry_run}\n")

        # 1. Bridge layout
        for sub in ("pending", "completed", "logs", "staging"):
            self._mkdir(self.bridge_dir / sub)

        config = {
            "version": 1,
            "port": self.port,
            "bridgeDir": str(self.bridge_dir),
            "pendingDir": str(self.bridge_dir / "pending"),
            "completedDir": str(self.bridge_dir / "completed"),
            "logFile": str(self.bridge_dir / "logs" / "bridge.log"),
            "pluginPollIntervalSeconds": 2,
        }
        self._write_json(self.bridge_dir / "config.json", config)

        # 2. Plugin install (or stage for manual install)
        plugin_target_dir = self.studio_plugins_dir()
        plugin_files = ["ImporterPlugin.server.luau", "plugin.json"]
        for fname in plugin_files:
            src = PLUGIN_SRC / fname
            if not src.exists():
                print(f"warning: missing plugin file {src}", file=sys.stderr)
                continue
            if plugin_target_dir is None:
                # Stage into bridge dir for manual copy
                self._copy(src, self.bridge_dir / "plugin" / fname)
            else:
                self._copy(src, plugin_target_dir / "opencode-importer-bridge" / fname)

        # 3. Manifest pointer into the repo tools dir so Studio users can find logs
        self._write_json(
            self.bridge_dir / "INSTALL_INFO.json",
            {
                "repo": str(REPO_ROOT),
                "pluginSource": str(PLUGIN_SRC),
                "installedTo": str(plugin_target_dir) if plugin_target_dir else str(self.bridge_dir / "plugin"),
                "os": platform.system(),
            },
        )

        print("\nActions" + (" (dry run — nothing was written)" if self.dry_run else "") + ":")
        for action in self.actions:
            print(f"  - {action}")

        print("\nNext steps:")
        if plugin_target_dir is not None:
            print(f"  1. Plugin installed to: {plugin_target_dir / 'opencode-importer-bridge'}")
            print("  2. Restart Roblox Studio so it picks up the plugin.")
        else:
            print(f"  1. Staged plugin to: {self.bridge_dir / 'plugin'} (Roblox Studio is not supported on this OS).")
            print("     Copy ImporterPlugin.server.luau into your Studio Plugins folder on Windows/macOS.")
        print("  3. In Studio: Game Settings → Security → enable 'Allow HTTP Requests'.")
        print(f"  4. Start the bridge:  python3 {REPO_ROOT / 'tools/importer-bridge/asset_converter.py'} serve --port {self.port}")
        print("  5. Convert an asset:  python3 tools/importer-bridge/asset_converter.py convert build/crate.obj")
        print("  6. Open Studio; the 'Importer Bridge' toolbar button shows the import queue.")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bridge-dir", type=Path,
                        default=Path(os.environ.get("ROBLOX_IMPORTER_BRIDGE", Path.home() / ".roblox_importer_bridge")))
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    return Installer(args.bridge_dir, args.dry_run, args.port).run()


if __name__ == "__main__":
    sys.exit(main())
