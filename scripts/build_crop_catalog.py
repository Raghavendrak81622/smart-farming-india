"""Build the catalogue, crop calendars, climate and production lookup tables."""
from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas
if (ROOT / ".deps").is_dir():
    sys.path.append(str(ROOT / ".deps"))
from smartfarm.data_pipeline import rebuild_extended_tables

if __name__ == "__main__":
    print(json.dumps(rebuild_extended_tables(), indent=2))
