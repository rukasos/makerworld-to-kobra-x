"""Run with python verify_translations.py outside OrcaSlicer."""
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
from unittest.mock import patch


if __name__ == "__main__":
    orca = SimpleNamespace(
        pages=SimpleNamespace(PagesPluginCapabilityBase=object),
        base=object,
        plugin=lambda cls: cls,
    )
    with patch.dict("sys.modules", {"orca": orca}):
        plugin = run_path(str(Path(__file__).with_name("makerworld_kobra_x_any.py")))
    plugin["verify_process_translations"]()
    print(f"OK: {len(plugin['PROCESS_KEYS'])} process settings in 9 languages")
