import requests

headers = {"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"}

test_points = [
    ("Urban House / Building", 16.5085, 80.6475),
    ("City Commercial Complex", 12.9716, 77.5946),
    ("Agricultural Basin (Farmland)", 16.4500, 80.7200),
]

def check_overpass_building(lat, lon):
    query = f"""[out:json][timeout:3];
    (
      way["building"](around:25, {lat}, {lon});
      relation["building"](around:25, {lat}, {lon});
    );
    out tags 1;"""
    try:
        r = requests.post("https://overpass-api.de/api/interpreter", data=query, timeout=4)
        if r.status_code == 200:
            elems = r.json().get("elements", [])
            if elems:
                return True, elems[0].get("tags", {})
    except Exception as e:
        print("Overpass query error:", e)
    return False, {}

for name, lat, lon in test_points:
    is_b, b_tags = check_overpass_building(lat, lon)
    print(f"Overpass for {name} ({lat}, {lon}): is_building={is_b}, tags={b_tags}")
