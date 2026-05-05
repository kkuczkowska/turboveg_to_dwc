import re

from constants import REQUIRED_FIELD_NAMES, DATE_FIELDS_INDIVIDUAL, DATE_FIELD_COMBINED


COORDINATE_FIELDS = {"Latitude", "Longitude"}
NONZERO_FIELDS = {"Relevé area (m2)"}

_ORCID_RE = re.compile(r'^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$')


def validate_orcid(orcid):
    """Return True if orcid is empty/None or matches the ORCID number format (XXXX-XXXX-XXXX-XXXX)."""
    if not orcid or not orcid.strip():
        return True
    return bool(_ORCID_RE.match(orcid.strip()))


def _is_missing(field, value):
    """A value counts as missing if it is None, if it's a coordinate equal to 0,
    or if it's a field that must be strictly positive (e.g. relevé area) and is <= 0."""
    if value is None:
        return True
    if field in COORDINATE_FIELDS:
        try:
            return float(value) == 0.0
        except (TypeError, ValueError):
            return True
    if field in NONZERO_FIELDS:
        try:
            return float(value) <= 0.0
        except (TypeError, ValueError):
            return True
    return False


def validate_releves(releves, species_rows):
    """Check each releve for missing/invalid required fields and duplicate releve numbers.

    Returns a list of sets, one per releve: each set contains error strings.
    """
    # Check for duplicate releve numbers first
    seen_numbers = {}
    for i, r in enumerate(releves):
        nr = r.get("Releve number")
        if nr is not None:
            seen_numbers.setdefault(nr, []).append(i)
    duplicates = {nr for nr, indices in seen_numbers.items() if len(indices) > 1}

    n = len(releves)

    # Which releves have at least one species
    has_species = [False] * n
    for sp in species_rows:
        for i, cover in enumerate(sp["covers"]):
            if cover is not None:
                has_species[i] = True

    errors_per_releve = []
    for i, r in enumerate(releves):
        errors = {
            f for f in REQUIRED_FIELD_NAMES
            if _is_missing(f, r.get(f))
        }

        # Date: require Year+Month+Day or the combined date field
        individual_ok = all(
            not _is_missing(f, r.get(f)) for f in DATE_FIELDS_INDIVIDUAL
        )
        combined_ok = not _is_missing(DATE_FIELD_COMBINED, r.get(DATE_FIELD_COMBINED))
        if not individual_ok and not combined_ok:
            errors.add("Brak daty (Year/Month/Day lub Date)")

        # Coordinates (not in REQUIRED_FIELD_NAMES because of the zero check)
        if _is_missing("Latitude", r.get("Latitude")):
            errors.add("Latitude")
        if _is_missing("Longitude", r.get("Longitude")):
            errors.add("Longitude")

        # At least one species
        if not has_species[i]:
            errors.add("Brak gatunków")

        # Duplicate releve number
        nr = r.get("Releve number")
        if nr in duplicates:
            errors.add(f"Releve number {nr} (duplikat)")

        errors_per_releve.append(errors)

    return errors_per_releve


def validate_recorded_by(name):
    """Return True if name looks like a real full name: at least two words, first capitalised."""
    if not name or not name.strip():
        return False
    parts = name.strip().split()
    return len(parts) >= 2 and parts[0][0].isupper()