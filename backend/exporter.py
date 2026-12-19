import csv
import io
from datetime import datetime
from fpdf import FPDF


def _safe_ascii(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")


def generate_boq_csv(result: dict) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Site_ID", "Funded_In_Budget", "Hazard_Category", "Latitude", "Longitude",
        "Engineering_Metric", "IRC_Standard", "Prescribed_Countermeasure",
        "Indicative_Cost_INR", "Risk_Score", "Expected_Risk_Reduction",
    ])
    for site in result["optimization"]["sites"]:
        writer.writerow([
            site["id"],
            "YES" if site["selected"] else "NO",
            site["label"],
            site["lat"],
            site["lon"],
            site["metric"],
            site["irc_code"],
            site["treatment"],
            site["cost_inr"],
            site["risk_score"],
            site["risk_reduction"],
        ])
    return output.getvalue()


def generate_audit_pdf(result: dict) -> bytes:
    opt = result["optimization"]
    counts = result["counts"]
    selected = [s for s in opt["sites"] if s["selected"]]

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(12, 7)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 7, "MargDrishti - IRC Rural Road Pre-Audit & Indicative BoQ", ln=True)
    pdf.set_x(12)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(
        0, 6,
        f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M IST')} | IRC:73 / IRC:67 / IRC:35 / IRC:99 + Exact 0/1 Knapsack",
        ln=True,
    )

    pdf.set_text_color(15, 23, 42)
    pdf.set_y(34)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, _safe_ascii(f"Corridor: {result['corridor_name']}"), ln=True)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(
        0, 5.5,
        f"Audited Length: {result['total_km']} km | Runtime: {result['runtime_seconds']} s | "
        f"UTM Zone: {result['utm_epsg']} | Source: {_safe_ascii(result['data_source'])}",
        ln=True,
    )
    pdf.cell(
        0, 5.5,
        f"Hazards Detected: {counts['sharp_curves']} Sharp Curves, {counts['village_entries']} Village/School Shocks, "
        f"{counts['junctions']} Uncontrolled Junctions, {counts['narrow_bridges']} Narrow Bridges",
        ln=True,
    )
    pdf.cell(
        0, 5.5,
        f"Budget: INR {opt['budget_inr']:,} | Allocated: INR {opt['spent_inr']:,} ({opt['utilization_pct']}%) | "
        f"Funded Sites: {opt['selected_count']}/{opt['total_sites']} | Reducible Risk Covered: {opt['risk_covered_pct']}%",
        ln=True,
    )
    pdf.ln(2)

    pdf.set_fill_color(241, 245, 249)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.multi_cell(
        0, 4.8,
        _safe_ascii(
            f"Data Quality & Disclaimer: {result['data_quality']['note']} "
            "Unit rates are indicative State PWD SoR estimates for IRC:SP:88 pre-audit screening. "
            "Junior engineers must verify existing signage, pavement condition, and encroachments on site before tender issue."
        ),
        fill=True,
    )
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.cell(0, 6, f"Selected Priority Interventions ({len(selected)} Sites)", ln=True)
    pdf.ln(1)

    for site in selected:
        pdf.set_font("Helvetica", "B", 9)
        header = (
            f"{site['id']} | {site['label']} | GPS: ({site['lat']}, {site['lon']}) | "
            f"Indicative Cost: INR {site['cost_inr']:,}"
        )
        pdf.cell(0, 5, _safe_ascii(header), ln=True)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.multi_cell(
            0, 4.5,
            _safe_ascii(
                f"   Finding: {site['metric']}\n"
                f"   Prescription ({site['irc_code']}): {site['treatment']} | Risk Reduction Weight: {site['risk_reduction']}"
            ),
        )
        pdf.ln(1.5)

    return bytes(pdf.output())