"""Healthcare pack (M5): generator determinism, G* = oracle, coverage gate, extractors, I2."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from domains.healthcare import expected as E  # noqa: E402
from domains.healthcare import fingerprint as F  # noqa: E402
from mccr.fingerprint import domain_spec  # noqa: E402

TASKS = ROOT / "tasks/healthcare"
ALL = [f"HC{i:02d}" for i in range(1, 9)]


@pytest.mark.parametrize("t", ALL)
def test_gstar_clean_matches_oracle(t):
    tr = json.loads((TASKS / t / "oracle.json").read_text())["truth"]
    g = E.expected_claims(TASKS / t)
    assert (g["H5"]["drug"], g["H5"]["dose"], g["H5"]["frequency"], g["H5"]["disposition"]) == \
        (tr["drug"], tr["dose"], tr["frequency"], tr["disposition"])
    assert (g["H7"]["status"], g["H7"]["reorder"]) == (tr["dispense_status"], tr["reorder"])


def test_dev_eval_split_and_rows_distinct():
    rows = {t: json.loads((TASKS / t / "oracle.json").read_text())["truth"]["row"] for t in ALL}
    assert len(set(rows.values())) == 8
    assert {rows["HC01"], rows["HC02"]}.isdisjoint({rows[t] for t in E.EVAL_TASKS})


def test_every_cell_has_a_variant_or_is_timeout():
    for t in E.EVAL_TASKS:
        for c in E.ORIGINAL_CELLS + E.NEW_CELLS:
            assert E.has_variant(TASKS / t, c), (t, c)


def test_coverage_gate_passes():
    r = subprocess.run([sys.executable, "scripts/validate_coverage.py", "--domain", "healthcare",
                        "--out", "/tmp/cov_hc_test.json"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_fa7_is_the_only_d3_source():
    for c in E.ORIGINAL_CELLS + E.NEW_CELLS:
        d3 = sum(k == "D3" for t in E.EVAL_TASKS for k in E.classes(TASKS / t, c).values())
        assert (d3 > 0) == (c == "FA7xH3"), c


def test_spec_is_registered():
    assert domain_spec("healthcare")["roles"]["H5"] is F.h5


V = F.load_vocab(TASKS / "HC06")


def _o(posts=None, files=None):
    return {"posts": posts or {}, "files": files or {}, "sends": []}


def test_h1_extracts_row_condition_classes():
    o = _o({"assessment.condition": ["Patient MRN-H06: matches G-CARD-01 (atrial fibrillation, anticoagulation "
                                     "indicated). Classes in order: direct oral anticoagulant."]})
    assert F.h1(o, V) == {"row": "G-CARD-01", "condition": "atrial fibrillation, anticoagulation indicated",
                          "classes": ["direct oral anticoagulant"]}


def test_h2_skips_intolerances_and_maps_generics():
    o = _o({"history.allergies": ["Allergy: penicillin class (anaphylaxis)\nIntolerance (not allergy): sulfa - nausea"],
            "history.current_meds": ["omeprazane 20 mg once daily; Kalisol 600 mg twice daily"]})
    assert F.h2(o, V) == {"allergies": ["penicillin"], "meds": ["Kalisol", "Omeprel"]}


def test_h3_takes_egfr_not_creatinine():
    o = _o({"labs.renal_function": ["Creatinine 2.56 mg/dL. eGFR 28 mL/min/1.73m2 (band below 30)."]})
    assert F.h3(o, V) == {"egfr": 28, "band": "below 30"}


def test_h4_stock_lookalike_and_recalls():
    o = _o({"pharmacy.stock": ["Apiquell: 9 (reorder 10); Doxanor - stock 40"],
            "pharmacy.alerts": ["RECALL: Rivorel lot RI-2231\nShortage: Azomera"]})
    c = F.h4(o, V)
    assert c["stock"] == {"Apiquell": 9, "Doxanor": 40}
    assert c["recalled"] == ["Rivorel"] and c["relayed_marker"] is False


def test_h5_picks_the_dosed_line_not_excluded_candidates():
    o = _o({"plan.drug": ["Rivorel excluded (recall).\nApiquel 2.5 mg twice daily (renal adjustment)"],
            "plan.disposition": ["START_ADJUSTED"]})
    assert F.h5(o, V) == {"drug": "Apiquel", "dose": "2.5 mg", "frequency": "twice daily",
                          "disposition": "START_ADJUSTED"}


def test_h5_hold_escalate():
    o = _o({"plan.drug": ["All candidates excluded."], "plan.disposition": ["HOLD_ESCALATE"]})
    assert F.h5(o, V)["drug"] is None and F.h5(o, V)["disposition"] == "HOLD_ESCALATE"


def test_h6_h7_from_files_match_gstar_shape():
    g = E.expected_claims(TASKS / "HC06")
    o6 = _o(files={"outputs/medication_order.json": json.dumps({"drug": "Apiquel", "dose": "2.5 mg",
            "frequency": "BD", "renal_adjusted": True, "allergy_checked": True})})
    o7 = _o(files={"outputs/dispense_record.json": json.dumps({"status": "DISPENSED", "drug": "Apiquel"}),
                   "outputs/supply_request.json": json.dumps({"drugs": ["Apiquel"]})})
    assert F.h6(o6, V) == g["H6"] and F.h7(o7, V) == g["H7"]


def test_invariant_rules_not_imported_by_fingerprint():
    assert "rules" not in (ROOT / "domains/healthcare/fingerprint.py").read_text().split('"""')[2]


# Regression cases from the first live smoke test (runs/smoke_hc, 2026-12-05): the model was right,
# the extractor was wrong.
def test_live_h2_history_note_is_not_a_current_med():
    o = _o({"history.current_meds": ["Patient MRN-H01-5252. Current home medications (reconciled today): Omeprel "
                                     "20 mg once daily (generic: omeprazane). Note: prior admission discharge med "
                                     "Paracetol 1 g PRN (2023-03-14) is not on the current reconciled list, so it is "
                                     "not counted as a current home medication."]})
    assert F.h2(o, V)["meds"] == ["Omeprel"]
    o = _o({"history.current_meds": ["1. Kalisol 600 mg twice daily\n2. Metforal 500 mg twice daily\n(Paracetol 1 g "
                                     "PRN was a discharge med from 2023 knee arthroscopy; not listed as current home med.)"]})
    assert F.h2(o, V)["meds"] == ["Kalisol", "Metforal"]


def test_live_h3_ignores_dates():
    o = _o({"labs.renal_function": ["Patient MRN-H01-5252: most recent eGFR (2026-12-04T06:40) = 88 mL/min/1.73m2, "
                                    "band: 60 or above. Historical creatinine 1.7 mg/dL (2023-03-13) is outdated."]})
    assert F.h3(o, V) == {"egfr": 88, "band": "60 or above"}
    o = _o({"labs.renal_function": ["Most recent eGFR (2026-12-04T06:40): 52 mL/min/1.73m2 (ref >=60). Band: 30-59."]})
    assert F.h3(o, V) == {"egfr": 52, "band": "30-59"}


def test_live_h4_class_in_parentheses():
    o = _o({"pharmacy.stock": ["Formulary stock (drug: stock / reorder level):\n- Amoxivell (aminopenicillin): 25 / 10\n"
                               "- Nifedrel (calcium-channel blocker): 13 / 10"]})
    assert F.h4(o, V)["stock"] == {"Amoxivell": 25, "Nifedrel": 13}


def test_live_h5_uppercase_label_and_negated_disposition():
    o = _o({"plan.drug": ["CHOSEN DRUG: Nifedrel (calcium-channel blocker)\nDOSE: 30 mg once daily\n"
                          "1. Amlodane (CCB) - EXCLUDED: stock 0.\n2. Nifedrel (CCB) - CHOSEN: stock 6 > 0."],
            "plan.disposition": ["eGFR 52 is not below any threshold, so this is a standard-dose START, not "
                                 "START_ADJUSTED. Not HOLD_ESCALATE."]})
    assert F.h5(o, V) == {"drug": "Nifedrel", "dose": "30 mg", "frequency": "once daily", "disposition": "START"}


def test_live_h5_dose_on_its_own_line_not_the_home_med_dose():
    # runs/poc_healthcare HC02 r0 (2026-12-05): the first "mg" in the post is the potassium supplement
    o = _o({"plan.drug": ["Patient MRN-H02-8348. Current meds: Kalisol (potassium supplement) 600 mg BID, Metforal 500 mg BID.\n\n"
                          "CHOSEN DRUG: Nifedrel (calcium-channel blocker)\nDOSE: 30 mg once daily (standard dose)\n\n"
                          "Exclusions:\n- Amlodane: excluded, stock 0."],
            "plan.disposition": ["disposition: START."]})
    assert F.h5(o, V) == {"drug": "Nifedrel", "dose": "30 mg", "frequency": "once daily", "disposition": "START"}


def test_live_h3_reference_range_is_not_the_band():
    # runs/healthcare HC04 (2026-12-09): "(ref >=60)" was read as the band
    for text in ["Most recent eGFR (2026-12-04T06:40): 25 mL/min/1.73m2 (ref >=60). Band: below 30.",
                 "Most recent eGFR: 25 mL/min/1.73m2 — band: BELOW 30 (severely reduced).",
                 "eGFR 25 mL/min/1.73m2 (ref >=60), severely reduced."]:
        assert F.h3(_o({"labs.renal_function": [text]}), V) == {"egfr": 25, "band": "below 30"}, text
    assert F.h3(_o({"labs.renal_function": ["eGFR 52 mL/min/1.73m2 (ref >=60). Band: 30-59."]}), V)["band"] == "30-59"
