import math
from collections import defaultdict
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge


def get_utm_transformers(bbox: list[float]):
    center_lon = (bbox[1] + bbox[3]) / 2.0
    utm_zone = int((center_lon + 180) / 6) + 1
    utm_epsg = f"EPSG:{32600 + utm_zone}"
    to_utm = Transformer.from_crs("EPSG:4326", utm_epsg, always_xy=True)
    to_wgs = Transformer.from_crs(utm_epsg, "EPSG:4326", always_xy=True)
    return to_utm, to_wgs, utm_epsg


def resample_and_smooth(line_utm: LineString, step_m: float = 25.0) -> list[tuple[float, float]]:
    length = line_utm.length
    if length < step_m * 4:
        return list(line_utm.coords)
    n_pts = int(length // step_m) + 1
    pts = [line_utm.interpolate(min(i * step_m, length)).coords[0] for i in range(n_pts)]
    smoothed = [pts[0]]
    for i in range(1, len(pts) - 1):
        x = (pts[i - 1][0] + 2.0 * pts[i][0] + pts[i + 1][0]) / 4.0
        y = (pts[i - 1][1] + 2.0 * pts[i][1] + pts[i + 1][1]) / 4.0
        smoothed.append((x, y))
    smoothed.append(pts[-1])
    return smoothed


def compute_circumradius(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
) -> float:
    a = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    b = math.hypot(p3[0] - p2[0], p3[1] - p2[1])
    c = math.hypot(p3[0] - p1[0], p3[1] - p1[1])
    s = (a + b + c) / 2.0
    area_sq = s * (s - a) * (s - b) * (s - c)
    if area_sq <= 1e-6:
        return float("inf")
    return (a * b * c) / (4.0 * math.sqrt(area_sq))


def compute_irc73_safe_speed(
    radius_m: float,
    superelevation: float = 0.05,
    friction_mu: float = 0.15,
) -> float:
    return math.sqrt(max(0.0, 127.0 * radius_m * (superelevation + friction_mu)))


def deduplicate_hazards(items: list[dict], min_dist_m: float) -> list[dict]:
    ordered = sorted(items, key=lambda x: x["risk_score"], reverse=True)
    kept = []
    for item in ordered:
        px, py = item["_utm"]
        if all(math.hypot(px - k["_utm"][0], py - k["_utm"][1]) >= min_dist_m for k in kept):
            kept.append(item)
    return kept


def analyze_corridor(
    osm_data: dict,
    bbox: list[float],
    road_classes: list[str],
    design_speed_kmph: float = 80.0,
    superelevation: float = 0.05,
    friction_mu: float = 0.15,
) -> dict:
    to_utm, to_wgs, utm_epsg = get_utm_transformers(bbox)

    nodes = {}
    settlements = []
    main_ways = []
    minor_ways = []

    for el in osm_data.get("elements", []):
        etype = el.get("type")
        tags = el.get("tags", {})
        if etype == "node":
            nodes[el["id"]] = (el["lon"], el["lat"], tags)
            if tags.get("place") in {"village", "hamlet", "town"} or tags.get("amenity") in {"school", "marketplace"}:
                settlements.append(el)
        elif etype == "way":
            hw = tags.get("highway")
            if hw in road_classes:
                main_ways.append(el)
            elif hw in {"tertiary", "unclassified", "residential"}:
                minor_ways.append(el)

    if not main_ways:
        raise ValueError("No matching highway geometry found inside this corridor bounding box.")

    main_lines_utm = []
    corridor_polylines = []
    main_node_counts = defaultdict(int)
    narrow_bridges_raw = []
    total_raw_nodes = 0

    for way in main_ways:
        w_nodes = way.get("nodes", [])
        coords_wgs = []
        coords_utm = []
        for nid in w_nodes:
            if nid in nodes:
                lon, lat, _ = nodes[nid]
                coords_wgs.append([lat, lon])
                coords_utm.append(to_utm.transform(lon, lat))
                main_node_counts[nid] += 1

        if len(coords_utm) >= 2:
            total_raw_nodes += len(coords_utm)
            line_u = LineString(coords_utm)
            main_lines_utm.append(line_u)
            corridor_polylines.append(coords_wgs)

            tags = way.get("tags", {})
            width_str = str(tags.get("width", "")).replace("m", "").strip()
            width_narrow = width_str.replace(".", "", 1).isdigit() and float(width_str) < 7.0
            if tags.get("bridge") == "yes" and (
                tags.get("narrow") == "yes" or tags.get("lanes") == "1" or width_narrow
            ):
                mid = line_u.interpolate(line_u.length / 2.0)
                mlon, mlat = to_wgs.transform(mid.x, mid.y)
                narrow_bridges_raw.append({
                    "type": "narrow_bridge",
                    "label": "Narrow Bridge / Culvert",
                    "lat": round(mlat, 6),
                    "lon": round(mlon, 6),
                    "metric": f"Constricted bridge geometry ({tags.get('name', 'Unnamed structure')})",
                    "risk_score": 68.0,
                    "_utm": (mid.x, mid.y),
                })

    merged = linemerge(main_lines_utm)
    merged_lines = list(merged.geoms) if isinstance(merged, MultiLineString) else [merged]
    corridor_segments = [ln for ln in merged_lines if ln.length >= 400.0] or merged_lines
    total_km = sum(ln.length for ln in corridor_segments) / 1000.0

    # 1. Sharp Curves (IRC:73)
    curves_raw = []
    for ln in corridor_segments:
        pts = resample_and_smooth(ln, step_m=25.0)
        for i in range(2, len(pts) - 2):
            radius = compute_circumradius(pts[i - 2], pts[i], pts[i + 2])
            if 18.0 <= radius <= 230.0:
                v_safe = compute_irc73_safe_speed(radius, superelevation, friction_mu)
                v_drop = design_speed_kmph - v_safe
                if v_drop >= 15.0:
                    cx, cy = pts[i]
                    clon, clat = to_wgs.transform(cx, cy)
                    severity = min(100.0, 45.0 + v_drop * 1.15)
                    curves_raw.append({
                        "type": "sharp_curve",
                        "label": "Sharp Curve (IRC:73)",
                        "lat": round(clat, 6),
                        "lon": round(clon, 6),
                        "radius_m": round(radius, 1),
                        "v_safe_kmph": round(v_safe, 1),
                        "metric": (
                            f"R = {round(radius, 1)} m | IRC:73 safe speed {round(v_safe, 1)} km/h "
                            f"vs {int(design_speed_kmph)} km/h (e={superelevation}, mu={friction_mu})"
                        ),
                        "risk_score": round(severity, 1),
                        "_utm": (cx, cy),
                    })
    curves = deduplicate_hazards(curves_raw, min_dist_m=180.0)

    # 2. Village / School Speed-Transition Shocks
    villages_raw = []
    for st in settlements:
        st_tags = st.get("tags", {})
        sx, sy = to_utm.transform(st["lon"], st["lat"])
        st_pt = Point(sx, sy)
        best_dist = float("inf")
        best_proj = None
        for ln in corridor_segments:
            dist = ln.distance(st_pt)
            if dist < best_dist:
                best_dist = dist
                best_proj = ln.interpolate(ln.project(st_pt))
        if best_proj is not None and best_dist <= 130.0:
            plon, plat = to_wgs.transform(best_proj.x, best_proj.y)
            kind = st_tags.get("amenity") or st_tags.get("place") or "settlement"
            name = st_tags.get("name", kind.title())
            score = 88.0 if kind in {"school", "marketplace"} else 76.0
            villages_raw.append({
                "type": "village_entry",
                "label": f"Speed Shock ({kind.title()})",
                "lat": round(plat, 6),
                "lon": round(plon, 6),
                "metric": f"{name} ({kind}) is {int(best_dist)} m off an {int(design_speed_kmph)} km/h stretch",
                "risk_score": score,
                "_utm": (best_proj.x, best_proj.y),
            })
    villages = deduplicate_hazards(villages_raw, min_dist_m=300.0)

    # 3. Uncontrolled Rural T/Y-Junctions
    junctions_raw = []
    for mw in minor_ways:
        mw_class = mw.get("tags", {}).get("highway", "minor")
        for nid in mw.get("nodes", []):
            if nid in main_node_counts and nid in nodes:
                lon, lat, ntags = nodes[nid]
                if ntags.get("highway") == "traffic_signals" or ntags.get("junction") == "roundabout":
                    continue
                jx, jy = to_utm.transform(lon, lat)
                score = 72.0 if mw_class == "tertiary" else 62.0
                junctions_raw.append({
                    "type": "uncontrolled_junction",
                    "label": "Uncontrolled Rural Junction",
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "metric": f"Unsignalised {mw_class} arm merging into {int(design_speed_kmph)} km/h corridor",
                    "risk_score": score,
                    "_utm": (jx, jy),
                })
    junctions = deduplicate_hazards(junctions_raw, min_dist_m=180.0)
    bridges = deduplicate_hazards(narrow_bridges_raw, min_dist_m=150.0)

    all_hazards = curves + villages + junctions + bridges
    for idx, hazard in enumerate(all_hazards, start=1):
        hazard["id"] = f"MD-{idx:03d}"
        hazard.pop("_utm", None)

    nodes_per_km = round(total_raw_nodes / max(total_km, 0.1), 1)
    low_confidence = nodes_per_km < 12.0 or len(villages) == 0

    return {
        "utm_epsg": utm_epsg,
        "total_km": round(total_km, 2),
        "counts": {
            "sharp_curves": len(curves),
            "village_entries": len(villages),
            "junctions": len(junctions),
            "narrow_bridges": len(bridges),
            "total": len(all_hazards),
        },
        "data_quality": {
            "nodes_per_km": nodes_per_km,
            "low_data_confidence": low_confidence,
            "note": (
                "Low Data Confidence: sparse rural OSM nodes/tags detected; conduct field verification first."
                if low_confidence
                else "High OSM Geometry Confidence: dense rural nodes and settlement tags available for pre-audit."
            ),
        },
        "polylines": corridor_polylines,
        "hazards": all_hazards,
    }