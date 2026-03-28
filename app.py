import gradio as gr
import pandas as pd
import tempfile
import os
import time

from constants import REQUIRED_FIELDS
from conversion import convert
from parser import parse_turboveg
from summaries import build_preview
from validation import validate_releves, validate_recorded_by, validate_orcid

REQUIRED_FIELDS_DF = pd.DataFrame(REQUIRED_FIELDS)

# ── Gradio callbacks ──────────────────────────────────────────────────────────

def on_upload(file):
    hidden = gr.update(visible=False)
    if file is None:
        return hidden, gr.update(value=None), hidden, hidden, None

    try:
        releves, species_rows = parse_turboveg(file)
        errors_per_releve = validate_releves(releves, species_rows)
        preview = build_preview(releves, errors_per_releve, species_rows)
        file_valid = all(len(e) == 0 for e in errors_per_releve)

        return (
            gr.update(visible=True),              # section2
            gr.update(value=preview),              # preview_table
            gr.update(visible=file_valid),         # valid_controls
            hidden,                                # section3 — reset on new upload
            (releves, species_rows),               # parsed_state
        )
    except Exception as e:
        raise gr.Error(f"Błąd wczytywania pliku: {e}")


def on_convert(parsed, recorded_by, orcid, with_occurrence):
    print(f"[on_convert] parsed={'None' if parsed is None else 'OK'}, recorded_by={repr(recorded_by)}")
    time.sleep(1)
    if parsed is None:
        raise gr.Error("Najpierw wgraj poprawny plik XLSX.")

    if not validate_recorded_by(recorded_by):
        raise gr.Error(
            "Podaj imię i nazwisko"
        )

    if not validate_orcid(orcid):
        raise gr.Error(
            "Nieprawidłowy format ORCID. "
            "Podaj sam numer w formacie 0000-0001-2345-6789."
        )

    releves, species_rows = parsed
    event_df, occurrence_df, releve_df = convert(releves, species_rows, recorded_by, with_occurrence, orcid)

    tmp = tempfile.mkdtemp()
    event_path      = os.path.join(tmp, "event.csv")
    occurrence_path = os.path.join(tmp, "occurrence.csv")
    releve_path     = os.path.join(tmp, "releve.csv")

    event_df.to_csv(event_path, index=False)
    occurrence_df.to_csv(occurrence_path, index=False)
    releve_df.to_csv(releve_path, index=False)

    return (
        gr.update(visible=True),
        gr.update(value=event_path),
        gr.update(value=occurrence_path),
        gr.update(value=releve_path),
    )


# ─�� UI ───���────────────────────────────────────────────────────────────────────

with gr.Blocks(title="TurboVeg → Darwin Core") as demo:
    gr.Markdown("# Konwerter TurboVeg → Darwin Core")
    gr.Markdown(
        "Wgraj plik XLSX z eksportu TurboVeg, aby przekonwertować go do formatu "
        "kompatybilnego z GBIF: [Darwin Core](https://dwc.tdwg.org/terms/) "
        "[Event Core](https://www.gbif.org/data-quality-requirements-sampling-events) "
        "z rozszerzeniem [GBIF Relevé](https://rs.gbif.org/extension/gbif/1.0/releve_2016-05-10.xml)."
    )

    # ── Section 1: always visible ─────────────────────────────────────────────
    with gr.Accordion("Wymagane pola TurboVeg", open=False):
        gr.Markdown(
            "Poniższe pola muszą być wypełnione w każdym zdjęciu fitosocjologicznym, "
            "aby konwersja była możliwa."
        )
        gr.DataFrame(value=REQUIRED_FIELDS_DF, interactive=False)

    file_input   = gr.File(label="Wgraj plik XLSX z TurboVeg", file_types=[".xlsx"])
    parsed_state = gr.State(value=None)

    # ── Section 2: shown after upload ─────────────────────────────────────────
    with gr.Column(visible=False) as section2:
        gr.Markdown("## Wczytane zdjęcia fitosocjologiczne – podsumowanie")
        preview_table = gr.DataFrame(label="")

    with gr.Column(visible=False) as valid_controls:
        gr.Markdown("## Dodatkowe informacje")
        with gr.Group():
            with gr.Row():
                recorded_by_input = gr.Textbox(
                    label="Imię i nazwisko autora/autorki (do pól recordedBY i identifiedBy) *",
                    placeholder="Janina Kowalska",
                )
                orcid_input = gr.Textbox(
                    label="Numer ORCID (opcjonalnie)",
                    placeholder="0000-0001-2345-6789",
                )
        with gr.Group():
            occurrence_checkbox = gr.Checkbox(
                label="Uwzględnij nieobecności gatunków (rekordy z occurrenceStatus = absent)",
                value=True,
            )
        convert_btn = gr.Button("Konwertuj do Darwin Core", variant="primary")

    # ── Section 3: shown after conversion ─────────────────────────────────────
    with gr.Column(visible=False) as section3:
        gr.Markdown("## Pobierz wyniki – są gotowe do publikacji przez IPT")
        with gr.Row():
            event_out      = gr.File(label="event.csv")
            occurrence_out = gr.File(label="occurrence.csv")
            releve_out     = gr.File(label="releve.csv")

    file_input.change(
        on_upload,
        inputs=[file_input],
        outputs=[section2, preview_table, valid_controls, section3, parsed_state],
    )
    convert_btn.click(
        fn=lambda: gr.update(value="Konwertowanie...", interactive=False),
        inputs=None,
        outputs=convert_btn,
        queue=False,
    ).then(
        fn=on_convert,
        inputs=[parsed_state, recorded_by_input, orcid_input, occurrence_checkbox],
        outputs=[section3, event_out, occurrence_out, releve_out],
    ).then(
        fn=lambda: gr.update(value="Konwertuj do Darwin Core", interactive=True),
        inputs=None,
        outputs=convert_btn,
    )

demo.launch()