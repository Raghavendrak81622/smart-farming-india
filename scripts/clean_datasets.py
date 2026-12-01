"""Apply the documented cleaning/build transformations to local originals."""
from build_crop_catalog import rebuild_extended_tables
import json

if __name__ == "__main__":
    print(json.dumps(rebuild_extended_tables(), indent=2))
