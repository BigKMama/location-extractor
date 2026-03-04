# Location Extractor

A lightweight Python library for extracting location information from unstructured job descriptions. Handles city/state patterns, remote work indicators, "work location" labels, and 45+ US military/DoD installation names.

## Features

- **Label extraction**: Finds "Work Location:", "Based in:", "Position located at:" patterns
- **City, State parsing**: Matches "San Diego, CA" patterns in the first 500 chars
- **Military installations**: Recognizes 45+ DoD bases (Fort Meade, Camp Pendleton, NAVWAR, etc.)
- **Remote detection**: Catches "remote", "work from home", "distributed", etc.
- **Zero dependencies**: Pure Python stdlib (just `re` and `typing`)

## Usage

```python
from location_extractor import extract_location_from_description, location_is_missing

# Extract from job description text
location = extract_location_from_description("""
    Senior Program Analyst position based in Fort Meade, MD.
    Active TS/SCI clearance required...
""")
print(location)  # "Fort Meade, MD"

# Check if a location field is meaningful
print(location_is_missing(""))           # True
print(location_is_missing("not specified"))  # True
print(location_is_missing("San Diego, CA"))  # False
```

## Priority Order

The extractor uses a 4-level priority system:

1. **Explicit labels** — "Work Location: ..." or "Based in ..."
2. **City, State pattern** — "Austin, TX" in the first 500 characters
3. **Military installations** — "Camp Pendleton", "NAVWAR", "Pentagon"
4. **Remote indicators** — "remote", "work from home", "distributed"

## Installation

Copy `location_extractor.py` into your project — it has zero dependencies (pure stdlib).

To run the tests:

```bash
pip install pytest
pytest tests/
```

## License

MIT
