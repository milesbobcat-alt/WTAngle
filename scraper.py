import json
import os
import re
import sys
from typing import Any, Dict
from urllib.parse import unquote_plus

import requests
from lxml import html

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def parse_unit_data(html_content: str) -> Dict[str, Any]:
    tree = html.fromstring(html_content)

    name = ""
    name_nodes = tree.xpath('//*[contains(@class, "game-unit_name")]/text()')
    if name_nodes:
        name = name_nodes[0].replace("\xa0", " ").strip()

    armor = {"front": "", "side": "", "rear": ""}

    matches = tree.xpath('//span[@class="game-unit_chars-value"]/text()')
    if matches:
        testArmor = matches[0]
        cleaned_armor = testArmor.replace("\n", "").replace("\t", "").replace("\u00a0mm", "").replace(" ", "").strip()
        parts = [p.strip() for p in cleaned_armor.split('/')]
        armor["front"] = parts[0]
        armor["side"] = parts[1]
        armor["rear"] = parts[2]
    with open("full_ground_units.txt", "a") as file:
        file.write(f"{name}: {armor['front']} {armor['side']} {armor['rear']}\n")
    return {"name": name, "armor": armor}


def fetch_unit_data(unit_url: str) -> Dict[str, Any]:
    response = requests.get(unit_url, headers=HEADERS, timeout=15)
    response.raise_for_status()
    return parse_unit_data(response.text)


def get_requested_url() -> str:
    if os.environ.get("QUERY_STRING"):
        query = os.environ.get("QUERY_STRING", "")
        for pair in query.split("&"):
            if pair.startswith("url="):
                return unquote_plus(pair.split("=", 1)[1])
    if len(sys.argv) > 1:
        return sys.argv[1]
    return "https://wiki.warthunder.com/unit/us_halftrack_m13"


if __name__ == "__main__":
    unit_url = get_requested_url()
    try:
        data = fetch_unit_data(unit_url)
        print("Content-Type: application/json; charset=utf-8")
        print("Access-Control-Allow-Origin: *")
        print()
        print(json.dumps(data))
    except requests.exceptions.RequestException as exc:
        print("Content-Type: application/json; charset=utf-8")
        print("Access-Control-Allow-Origin: *")
        print()
        print(json.dumps({"error": str(exc)}))