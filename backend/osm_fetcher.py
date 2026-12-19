import json
import requests
from backend.config import DATA_DIR, OVERPASS_MIRRORS


def build_overpass_query(bbox: list[float]) -> str:
    south, west, north, east = bbox
    return f"""
    [out:json][timeout:30];
    (
      way["highway"~"trunk|primary|secondary|tertiary|unclassified|residential"]({south},{west},{north},{east});
      node["place"~"village|hamlet|town"]({south},{west},{north},{east});
      node["amenity"~"school|marketplace"]({south},{west},{north},{east});
    );
    (._;>;);
    out body;
    """


def fetch_corridor_osm(
    preset_id: str,
    bbox: list[float],
    use_cache: bool = True,
) -> tuple[dict, str]:
    cache_file = DATA_DIR / f"cache_{preset_id}.json"

    if use_cache and cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as fh:
            return json.load(fh), "Local Cache (Verified OSM)"

    query = build_overpass_query(bbox)
    last_error = None

    for mirror in OVERPASS_MIRRORS:
        try:
            response = requests.post(mirror, data={"data": query}, timeout=35)
            response.raise_for_status()
            payload = response.json()
            if payload.get("elements"):
                with open(cache_file, "w", encoding="utf-8") as fh:
                    json.dump(payload, fh)
                return payload, f"Live Overpass ({mirror.split('/')[2]})"
        except Exception as exc:
            last_error = exc

    if cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as fh:
            return json.load(fh), "Fallback Local Cache"

    raise RuntimeError(f"Overpass fetch failed across all mirrors: {last_error}")