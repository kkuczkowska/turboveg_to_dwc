import pandas as pd

from constants import (
    DWC_SAMPLING_PROTOCOL,
    DWC_SAMPLE_SIZE_UNIT,
    DWC_GEODETIC_DATUM,
    DWC_COORDINATE_UNCERTAINTY_METERS,
    DWC_BASIS_OF_RECORD,
)

# Maps TurboVeg cover abundance scale codes to DwC organismQuantityType values.
SCALE_MAP = {
    "02": "Braun-Blanquet scale",
}


def _parse_event_date(releve):
    """Return ISO 8601 date string from a releve dict.

    Prefers the combined 'Date (year/month/day)' field (e.g. '20220708'),
    falls back to Year + Month + Day fields.
    """
    combined = releve.get("Date (year/month/day)")
    if combined:
        s = str(combined).strip().replace("-", "").replace("/", "")
        if len(s) == 8 and s.isdigit():
            return f"{s[:4]}-{s[4:6]}-{s[6:]}"

    year  = releve.get("Year")
    month = releve.get("Month")
    day   = releve.get("Day")
    if year and month and day:
        return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"

    return None


def _build_event_row(releve):
    return {
        "eventID":                       releve.get("Releve number"),
        "eventDate":                     _parse_event_date(releve),
        "samplingProtocol":              DWC_SAMPLING_PROTOCOL,
        "sampleSizeValue":               releve.get("Relevé area (m2)"),
        "sampleSizeUnit":                DWC_SAMPLE_SIZE_UNIT,
        "countryCode":                   releve.get("Country code"),
        "decimalLatitude":               float(releve["Latitude"])  if releve.get("Latitude")  else None,
        "decimalLongitude":              float(releve["Longitude"]) if releve.get("Longitude") else None,
        "geodeticDatum":                 DWC_GEODETIC_DATUM,
        "coordinateUncertaintyInMeters": DWC_COORDINATE_UNCERTAINTY_METERS,
    }


def _build_occurrence_rows(releves, species_rows, recorded_by, orcid, with_occurrence):
    rows = []
    for sp in species_rows:
        for i, releve in enumerate(releves):
            event_id = releve.get("Releve number")
            cover    = sp["covers"][i]
            is_present = cover is not None and not pd.isna(cover)

            if not is_present and not with_occurrence:
                continue

            scale_code = str(releve.get("Cover abundance scale") or "").strip()
            qty_type   = SCALE_MAP.get(scale_code)

            occ_id = f"{event_id}_{sp['name'].replace(' ', '_')}_{sp['layer']}"

            rows.append({
                "occurrenceID":      occ_id,
                "eventID":           event_id,
                "basisOfRecord":     DWC_BASIS_OF_RECORD,
                "scientificName":    sp["name"],
                "occurrenceStatus":  "present" if is_present else "absent",
                "organismQuantity":  cover if is_present else 0,
                "organismQuantityType": qty_type,
                "recordedBy":        recorded_by,
                "recordedByID":      orcid or None,
                "identifiedBy":      recorded_by,
                "identifiedByID":    orcid or None,
            })
    return rows


_COMPASS_POINTS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]


def _degrees_to_aspect(value):
    """Convert a numeric bearing (0–360) to a 16-point compass code."""
    try:
        deg = float(value)
    except (TypeError, ValueError):
        return None
    return _COMPASS_POINTS[round(deg / 22.5) % 16]


def _yn_to_bool(value):
    """Convert TurboVeg y/n field to True/False/None."""
    if value is None:
        return None
    s = str(value).strip().lower()
    if s == "y":
        return True
    if s == "n":
        return False
    return None


def _build_releve_row(releve):
    return {
        "eventID":                    releve.get("Releve number"),
        "project":                    releve.get("Project code"),
        "syntaxonName":               releve.get("Syntaxon code"),
        "aspect":                     _degrees_to_aspect(releve.get("Aspect (degrees)")),
        "inclinationInDegrees":       releve.get("Slope (degrees)"),
        "coverTotalInPercentage":     releve.get("Cover total (%)"),
        "coverTreesInPercentage":     releve.get("Cover tree layer (%)"),
        "coverShrubsInPercentage":    releve.get("Cover shrub layer (%)"),
        "coverHerbsInPercentage":     releve.get("Cover herb layer (%)"),
        "coverMossesInPercentage":    releve.get("Cover moss layer (%)"),
        "coverLichensInPercentage":   releve.get("Cover lichen layer (%)"),
        "coverAlgaeInPercentage":     releve.get("Cover algae layer (%)"),
        "coverLitterInPercentage":    releve.get("Cover litter layer (%)"),
        "coverWaterInPercentage":     releve.get("Cover open water (%)"),
        "coverRockInPercentage":      releve.get("Cover bare rock (%)"),
        "treeLayerHeightInMeters":    releve.get("Height (highest) trees (m)"),
        "shrubLayerHeightInMeters":   releve.get("Height (highest) shrubs (m)"),
        "herbLayerHeightInCentimeters": releve.get("Aver. height (high) herbs (cm)"),
        "mossesIdentified":           _yn_to_bool(releve.get("Mosses identified (y/n)")),
        "lichensIdentified":          _yn_to_bool(releve.get("Lichens identified (y/n)")),
    }


def convert(releves, species_rows, recorded_by, with_occurrence=True, orcid=None):
    """Convert parsed TurboVeg data to three DwC DataFrames."""

    event_df = pd.DataFrame([_build_event_row(r) for r in releves])

    orcid_uri = f"https://orcid.org/{orcid.strip()}" if orcid and orcid.strip() else None
    occ_rows = _build_occurrence_rows(releves, species_rows, recorded_by, orcid_uri, with_occurrence)
    occurrence_df = pd.DataFrame(occ_rows)
    if orcid_uri is None:
        occurrence_df = occurrence_df.drop(columns=["recordedByID", "identifiedByID"])

    releve_df = pd.DataFrame([_build_releve_row(r) for r in releves]).dropna(axis=1, how="all")

    return event_df, occurrence_df, releve_df