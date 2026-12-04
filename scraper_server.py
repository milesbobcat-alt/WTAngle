# scraper_server.py
import json
import math
import threading
import time
from collections import defaultdict, deque
from urllib.parse import unquote_plus
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from lxml import html

# --- your existing parsing logic adapted slightly ---
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def parse_unit_data(html_content): 
    tree = html.fromstring(html_content) #creates an lxml tree from the html content so I can use xpath
    name = ""
    name_nodes = tree.xpath('//*[contains(@class, "game-unit_name")]/text()') #looks for name 
    if name_nodes:
        name = name_nodes[0].replace("\xa0", " ").strip()

    armor = {"front": "", "side": "", "rear": ""}

    # attempts to extract the armor values from the first matching span
    matches = tree.xpath('//span[@class="game-unit_chars-value"]/text()')
    if matches:
        testArmor = matches[0]
        cleaned_armor = testArmor.replace('\n', '').replace('\t', '').replace('\u00a0mm', '').strip()
        parts = cleaned_armor.split()
        if len(parts) >= 5:
            armor["front"] = parts[0]
            armor["side"] = parts[2]
            armor["rear"] = parts[4]
    return {"name": name, "armor": armor}

def fetch_unit_data(unit_url): #wraps the HTTP request
    resp = requests.get(unit_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return parse_unit_data(resp.text)

# --- Flask app with CORS ---
app = Flask(__name__)
CORS(app)  # adds Access-Control-Allow-Origin: *
app.config.setdefault("RATE_LIMIT_MAX_REQUESTS", 30)
app.config.setdefault("RATE_LIMIT_WINDOW_SECONDS", 60)

_request_times = defaultdict(deque)
_rate_limit_lock = threading.Lock()
_last_rate_limit_cleanup = 0.0


@app.before_request
def limit_scraper_requests():
    global _last_rate_limit_cleanup
    if request.endpoint != "scraper_endpoint":
        return None

    now = time.monotonic()
    window = app.config["RATE_LIMIT_WINDOW_SECONDS"]
    limit = app.config["RATE_LIMIT_MAX_REQUESTS"]
    client = request.remote_addr or "unknown"

    with _rate_limit_lock:
        if now - _last_rate_limit_cleanup >= window:
            for address, timestamps in list(_request_times.items()):
                while timestamps and now - timestamps[0] >= window:
                    timestamps.popleft()
                if not timestamps:
                    del _request_times[address]
            _last_rate_limit_cleanup = now

        timestamps = _request_times[client]
        while timestamps and now - timestamps[0] >= window:
            timestamps.popleft()

        if len(timestamps) >= limit:
            retry_after = math.ceil(window - (now - timestamps[0]))
            response = jsonify(error="Rate limit exceeded")
            response.status_code = 429
            response.headers["Retry-After"] = str(max(1, retry_after))
            return response

        timestamps.append(now)

@app.route('/scraper.py')
def scraper_endpoint():
    raw = request.args.get('url', '')
    if not raw:
        return jsonify(error='Missing url parameter'), 400
    unit_url = unquote_plus(raw)
    try:
        data = fetch_unit_data(unit_url)
        return jsonify(data)
    except requests.exceptions.RequestException as exc:
        return jsonify(error=str(exc)), 500
    except Exception as exc:
        return jsonify(error='Parsing error: ' + str(exc)), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5500)