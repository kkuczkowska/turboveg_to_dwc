import io
import zipfile

import pandas as pd
import streamlit as st

from constants import REQUIRED_FIELDS
from conversion import convert
from parser import parse_turboveg
from summaries import build_preview
from validation import validate_releves, validate_recorded_by, validate_orcid

REQUIRED_FIELDS_DF = pd.DataFrame(REQUIRED_FIELDS)

st.set_page_config(page_title="TurboVeg → Darwin Core")
st.title("Konwerter TurboVeg → Darwin Core")
st.markdown(
    "Wgraj plik XLSX z eksportu TurboVeg, aby przekonwertować go do formatu "
    "kompatybilnego z GBIF: [Darwin Core](https://dwc.tdwg.org/terms/) "
    "[Event Core](https://www.gbif.org/data-quality-requirements-sampling-events) "
    "z rozszerzeniem [GBIF Relevé](https://rs.gbif.org/extension/gbif/1.0/releve_2016-05-10.xml)."
)

with st.expander("Wymagane pola TurboVeg"):
    st.markdown(
        "Poniższe pola muszą być wypełnione w każdym zdjęciu fitosocjologicznym, "
        "aby konwersja była możliwa."
    )
    st.dataframe(REQUIRED_FIELDS_DF, hide_index=True)


def parse_and_validate(file_bytes: bytes):
    releves, species_rows = parse_turboveg(io.BytesIO(file_bytes))
    errors_per_releve = validate_releves(releves, species_rows)
    preview = build_preview(releves, errors_per_releve, species_rows)
    file_valid = all(len(e) == 0 for e in errors_per_releve)
    return releves, species_rows, preview, file_valid


uploaded = st.file_uploader("Wgraj plik XLSX z TurboVeg", type=["xlsx"])

if uploaded is None:
    st.session_state.pop("zip_bytes", None)
    st.stop()

try:
    with st.spinner("Wczytywanie pliku..."):
        releves, species_rows, preview, file_valid = parse_and_validate(uploaded.getvalue())
except Exception as e:
    st.error(f"Błąd wczytywania pliku: {e}")
    st.stop()

st.header("Wczytane zdjęcia fitosocjologiczne – podsumowanie")
st.dataframe(preview, hide_index=True)

if not file_valid:
    st.warning("Popraw błędy w pliku i wgraj go ponownie.")
    st.stop()

st.header("Dodatkowe informacje")
col1, col2 = st.columns(2)
recorded_by = col1.text_input(
    "Imię i nazwisko autora/autorki (do pól recordedBy i identifiedBy) *",
    placeholder="Janina Kowalska",
)
orcid = col2.text_input(
    "Numer ORCID (opcjonalnie)",
    placeholder="0000-0001-2345-6789",
)
with_occurrence = st.checkbox(
    "Uwzględnij nieobecności gatunków (rekordy z occurrenceStatus = absent)",
    value=True,
)

if st.button("Konwertuj do Darwin Core", type="primary"):
    if not validate_recorded_by(recorded_by):
        st.error("Podaj imię i nazwisko.")
        st.stop()
    if not validate_orcid(orcid):
        st.error(
            "Nieprawidłowy format ORCID. "
            "Podaj sam numer w formacie 0000-0001-2345-6789."
        )
        st.stop()

    with st.spinner("Konwertowanie..."):
        event_df, occurrence_df, releve_df = convert(
            releves, species_rows, recorded_by, with_occurrence, orcid
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("event.csv",      event_df.to_csv(index=False))
            zf.writestr("occurrence.csv", occurrence_df.to_csv(index=False))
            zf.writestr("releve.csv",     releve_df.to_csv(index=False))
        st.session_state["zip_bytes"] = buf.getvalue()

if "zip_bytes" in st.session_state:
    st.header("Pobierz wyniki – są gotowe do publikacji przez IPT")
    st.download_button(
        "Pobierz darwin_core.zip",
        data=st.session_state["zip_bytes"],
        file_name="darwin_core.zip",
        mime="application/zip",
    )
