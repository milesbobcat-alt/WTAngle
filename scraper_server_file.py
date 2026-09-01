import json
import re
from pathlib import Path
from urllib.parse import unquote_plus, urlparse


DATA_FILE = Path(__file__).with_name("ground_units_with_armor.txt")
ENTRY_RE = re.compile(r"^(?P<name>.+?)\s*:\s*(?P<front>\S+)\s+(?P<side>\S+)\s+(?P<rear>\S+)\s*\((?P<url>https?://[^)]+)\)")


def _normalize_lookup(value):
    value = unquote_plus(value).strip()
    if not value:
        return ""

    parsed = urlparse(value)
    if parsed.netloc and parsed.path:
        return parsed.path.rstrip("/").split("/")[-1]

    return value


def load_units():
    units = {}
    url_index = {}

    if not DATA_FILE.exists():
        return units, url_index

    for raw_line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = ENTRY_RE.match(line)
        if match:
            name = match.group("name").strip()
            armor_values = [match.group("front"), match.group("side"), match.group("rear")]
            url = match.group("url")
        else:
            if ":" not in line:
                continue
            name, armor_text = line.split(":", 1)
            name = name.strip()
            armor_values = [part.strip() for part in armor_text.split() if part.strip()]
            url = ""

        if len(armor_values) >= 3:
            units[name] = {
                "name": name,
                "armor": {
                    "front": armor_values[0],
                    "side": armor_values[1],
                    "rear": armor_values[2],
                },
            }
        else:
            units[name] = {"name": name, "armor": {"front": "", "side": "", "rear": ""}}

        if url:
            url_index[_normalize_lookup(url)] = name

    return units, url_index


UNIT_CACHE, URL_INDEX = load_units()


def lookup_unit_data(unit_name):
    normalized_name = _normalize_lookup(unit_name)
    if normalized_name in UNIT_CACHE:
        return UNIT_CACHE[normalized_name]

    if normalized_name in URL_INDEX:
        return UNIT_CACHE[URL_INDEX[normalized_name]]

    for key in UNIT_CACHE:
        if normalized_name.lower() == key.lower():
            return UNIT_CACHE[key]

    return {"error": "Unit not found"}


if __name__ == "__main__":
    print(json.dumps(lookup_unit_data("M13 MGMC"), indent=2))
