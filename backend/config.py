from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
DATA_DIR.mkdir(exist_ok=True)

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

CORRIDOR_PRESETS = {
    "odisha_sh13": {
        "name": "Odisha SH-13 Rural Corridor (Cuttack - Athagarh - Dhenkanal)",
        "state": "Odisha",
        "bbox": [20.48, 85.55, 20.66, 85.82],
        "design_speed_kmph": 80,
        "road_classes": ["trunk", "primary", "secondary"],
    },
    "odisha_nh16": {
        "name": "NH-16 Rural Stretch (Khordha - Tangi - Balugaon)",
        "state": "Odisha",
        "bbox": [19.86, 85.30, 20.14, 85.62],
        "design_speed_kmph": 80,
        "road_classes": ["trunk", "primary"],
    },
    "up_sh_rural": {
        "name": "Uttar Pradesh Rural SH Stretch (Barabanki - Ramnagar)",
        "state": "Uttar Pradesh",
        "bbox": [26.94, 81.20, 27.14, 81.46],
        "design_speed_kmph": 80,
        "road_classes": ["trunk", "primary", "secondary"],
    },
}

# Official IRC countermeasures paired with indicative State PWD SoR unit costs
IRC_COUNTERMEASURES = {
    "sharp_curve": {
        "irc_code": "IRC:67 + IRC:35",
        "treatment": "Curve Warning Sign + 6 Chevron Alignment Boards + Solar Road Studs",
        "unit_cost_inr": 55000,
        "cmf_reduction": 0.42,
    },
    "village_entry": {
        "irc_code": "IRC:99 + IRC:35 + IRC:67",
        "treatment": "2 Sets Rumble Strips + Transverse Bar Markings + Village/School Ahead Boards",
        "unit_cost_inr": 95000,
        "cmf_reduction": 0.46,
    },
    "uncontrolled_junction": {
        "irc_code": "IRC:67 + IRC:35",
        "treatment": "Side-Road Warning + STOP Sign + Give-Way & Bar Markings on Minor Arm",
        "unit_cost_inr": 50000,
        "cmf_reduction": 0.35,
    },
    "narrow_bridge": {
        "irc_code": "IRC:67 + IRC:35",
        "treatment": "Narrow Bridge Ahead Signs + Retro-Reflective Hazard Markers + Delineators",
        "unit_cost_inr": 65000,
        "cmf_reduction": 0.32,
    },
    "custom_irad": {
        "irc_code": "IRC:67 + IRC:99 (Field / iRAD Pin)",
        "treatment": "Blackspot / Weekly Haat Caution Boards + Temporary Speed Calming Strips",
        "unit_cost_inr": 75000,
        "cmf_reduction": 0.40,
    },
}