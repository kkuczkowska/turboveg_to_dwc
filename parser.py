import pandas as pd

# ── Parser ────────────────────────────────────────────────────────────────────

def parse_turboveg(filepath):
    """Parse a TurboVeg XLSX export. Returns (metadata_dict_per_releve, species_rows).

    TurboVeg layout:
      - Rows before separator: field name in col A, one value per releve in cols C, D, E...
      - Empty separator row
      - Rows after separator: species name in col A, layer code in col B, cover values in cols C, D, E...
    """
    df = pd.read_excel(filepath, sheet_name=0, header=None)

    # Find the separator row (first fully-empty row)
    empty_rows = df[df.isnull().all(axis=1)].index
    if len(empty_rows) == 0:
        raise ValueError(
            "Plik nie zawiera pustego wiersza oddzielającego metadane od listy gatunków. "
            "W eksporcie z TurboVeg między blokiem pól metadanych a listą gatunków musi "
            "znajdować się jeden pusty wiersz."
        )
    sep_idx = empty_rows[0]

    meta_block = df.iloc[:sep_idx]
    species_block = df.iloc[sep_idx + 1:]

    n_releves = df.shape[1] - 2  # cols 0=field, 1=layer, 2..N=releves

    # Build one dict per releve from the metadata block
    releves = []
    for i in range(n_releves):
        col = i + 2
        releve = {}
        for _, row in meta_block.iterrows():
            field = row.iloc[0]
            value = row.iloc[col] if col < len(row) else None
            if pd.notna(field):
                releve[str(field).strip()] = value if pd.notna(value) else None
        releve["_col_index"] = col
        releves.append(releve)

    # Build species list: [{name, layer, cover_per_releve}]
    species_rows = []
    for _, row in species_block.iterrows():
        name = row.iloc[0]
        layer = row.iloc[1]
        if pd.isna(name):
            continue
        covers = [
            row.iloc[i + 2] if i + 2 < len(row) else None
            for i in range(n_releves)
        ]
        species_rows.append({
            "name": str(name).strip(),
            "layer": str(layer).strip() if pd.notna(layer) else "",
            "covers": covers,
        })

    return releves, species_rows