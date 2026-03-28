# ── Required TurboVeg fields ──────────────────────────────────────────────────
# Fields that must be non-null in every releve for conversion to be possible.

REQUIRED_FIELDS = [
    {"Pole TurboVeg": "Releve number",                          "Opis": "Unikalny identyfikator zdjęcia"},
    {"Pole TurboVeg": "Year + Month + Day  lub  Date",          "Opis": "Data wykonania zdjęcia"},
    {"Pole TurboVeg": "Relevé area (m2)",                       "Opis": "Powierzchnia zdjęcia w m²"},
    {"Pole TurboVeg": "Latitude",                               "Opis": "Szerokość geograficzna (WGS84)"},
    {"Pole TurboVeg": "Longitude",                              "Opis": "Długość geograficzna (WGS84)"},
    {"Pole TurboVeg": "Country code",                           "Opis": "Dwuliterowy kod kraju (ISO 3166-1)"},
    {"Pole TurboVeg": "co najmniej 1 gatunek",                  "Opis": "Zdjęcie musi zawierać przynajmniej jeden gatunek"},
]

# Field names used by the per-field validation loop (excludes date and species,
# which have their own logic in validate_releves).
REQUIRED_FIELD_NAMES = [
    "Releve number",
    "Relevé area (m2)",
    "Country code",
]

# Date fields: valid if all three are present, OR the combined field is present.
DATE_FIELDS_INDIVIDUAL = ("Year", "Month", "Day")
DATE_FIELD_COMBINED = "Date (year/month/day)"


# ── Fixed Darwin Core values ───────────────────────────────────────────────────
# These are the same for every dataset produced by this tool.

# Event Core
DWC_SAMPLING_PROTOCOL = "vegetation relevé"
DWC_SAMPLE_SIZE_UNIT = "square meter"
DWC_GEODETIC_DATUM = "WGS84"
DWC_COORDINATE_UNCERTAINTY_METERS = 30    # handheld GPS accuracy in meters
DWC_SAMPLING_EFFORT = None                # e.g. "1 hour", "400 m2 surveyed"

# Occurrence extension
DWC_BASIS_OF_RECORD = "HumanObservation"
DWC_OCCURRENCE_STATUS = "present"
# ????? DWC_ORGANISM_QUANTITY_TYPE = "Braun-Blanquet"