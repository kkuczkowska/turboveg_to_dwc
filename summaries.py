import pandas as pd

# ── Preview / summary builders ────────────────────────────────────────────────

def _cell(r, errors, error_key, field, default=""):
    """Return 'BRAK' if error_key is in errors, otherwise the field value as a string."""
    if error_key in errors:
        return "BRAK"
    return str(r.get(field) or default)


def build_preview(releves, errors_per_releve, species_rows):
    """Build a summary DataFrame for display, showing BRAK in cells with missing required fields."""
    rows = []
    for i, r in enumerate(releves):
        errors = errors_per_releve[i]

        nr = _cell(r, errors, "Releve number",    "Releve number", i + 1)

        if any("Brak daty" in e for e in errors):
            date = "BRAK"
        else:
            year, month, day = r.get("Year"), r.get("Month"), r.get("Day")
            try:
                date = f"{int(year)}-{int(month):02d}-{int(day):02d}"
            except Exception:
                date = str(r.get("Date (year/month/day)") or "")

        area    = _cell(r, errors, "Relevé area (m2)", "Relevé area (m2)")
        lat     = _cell(r, errors, "Latitude",         "Latitude")
        lon     = _cell(r, errors, "Longitude",        "Longitude")
        country = _cell(r, errors, "Country code",     "Country code")

        if "Brak gatunków" in errors:
            species = "BRAK"
        else:
            species = str(sum(
                1 for sp in species_rows
                if i < len(sp["covers"]) and pd.notna(sp["covers"][i])
            ))

        rows.append({
            "Nr zdj.":      nr,
            "Data":         date,
            "Pow. (m2)":    area,
            "Szer. geogr.": lat,
            "Dł. geogr.":   lon,
            "Kraj":         country,
            "Gat.":         species,
        })
    df = pd.DataFrame(rows)
    return df.style.map(lambda v: "border: 2px solid red;" if v == "BRAK" else "")

