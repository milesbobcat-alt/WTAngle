"""Build ground_units_with_armor.txt from the War Thunder ground vehicle list."""

import re
from pathlib import Path

import requests
from lxml import html


GROUND_URL = "https://wiki.warthunder.com/ground?v=l&t_c=usa"
OUTPUT_FILE = Path(__file__).with_name("ground_units_with_armor.txt")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def scrape_armor(unit_url):
    response = requests.get(unit_url, headers=HEADERS, timeout=15)
    response.raise_for_status()
    tree = html.fromstring(response.content)

    name_nodes = tree.xpath('//*[contains(@class, "game-unit_name")]/text()')
    name = name_nodes[0].replace("\xa0", " ").strip() if name_nodes else "Unknown"

    armor = ["", "", ""]
    armor_nodes = tree.xpath('//span[@class="game-unit_chars-value"]/text()')
    if armor_nodes:
        values = re.findall(r"\d+(?:\.\d+)?", armor_nodes[0])
        armor[:len(values[:3])] = values[:3]

    return name, armor


def get_unit_links():
    response = requests.get(GROUND_URL, headers=HEADERS, timeout=15)
    response.raise_for_status()
    tree = html.fromstring(response.content)
    return [
        f"https://wiki.warthunder.com{link}"
        for link in tree.xpath('//a[@class="wt-tree_item-link"]/@href')
        if link.startswith("/unit/")
    ]


def main():
    try:
        unit_links = get_unit_links()
    except requests.RequestException as exc:
        print(f"Error fetching vehicle list: {exc}")
        return

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for unit_url in unit_links:
            print(f"Scraping: {unit_url}")
            try:
                name, armor = scrape_armor(unit_url)
                output.write(f"{name}: {armor[0]} {armor[1]} {armor[2]} ({unit_url})\n")
            except requests.RequestException as exc:
                print(f"Skipping {unit_url}: {exc}")

    print(f"Done! Results saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()