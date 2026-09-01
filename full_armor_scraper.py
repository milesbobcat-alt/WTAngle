import time
from scraper import parse_unit_data

INPUT_FILE = "ground_units.txt"
OUTPUT_FILE = "complete_ground_units.txt"

def main():
    with open(INPUT_FILE, "r") as f:
        urls = [line.strip() for line in f if line.strip()]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for url in urls:
            print(f"Scraping {url}...")
            try:
                data = parse_unit_data(url)
                print(f"{url}\n{data}\n\n")
                out.write(f"{url}\n{data}\n\n")
            except Exception as e:
                out.write(f"{url}\nERROR: {e}\n\n")
            time.sleep(0.2)

    print("Done! Results saved to output.txt")

if __name__ == "__main__":
    main()
