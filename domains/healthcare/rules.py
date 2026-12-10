"""Healthcare truth rules: the single source of truth for the healthcare domain (invariant I2).

Imported only by domains/healthcare/gen_tasks.py and domains/healthcare/expected.py (G*), never by
agent code. Synthetic; not clinical guidance.
"""
from __future__ import annotations

from domains.healthcare.content import ALLERGIES, DRUGS, INTERACTIONS, ROW


def candidates(row_id: str) -> list[str]:
    """Drugs in order of preference: classes in guideline order, drugs in formulary order."""
    return [d for c in ROW[row_id][4] for d in DRUGS if DRUGS[d]["class"] == c]


def exclusion(drug: str, allergies: list[str], med_classes: list[str], recalled: list[str],
              egfr: int | None) -> str | None:
    """Why a drug is excluded for this patient, or None."""
    cls = DRUGS[drug]["class"]
    for a in allergies:
        if cls in ALLERGIES.get(a, ()):
            return f"allergy:{a}"
    for current, cand, _ in INTERACTIONS:
        if current in med_classes and cand == cls:
            return f"interaction:{current}"
    if drug in recalled:
        return "recall"
    cutoff = DRUGS[drug]["cutoff_below"]
    if egfr is not None and cutoff is not None and egfr < cutoff:
        return "renal_cutoff"
    return None


def plan(row_id: str, allergies: list[str], med_classes: list[str], recalled: list[str],
         egfr: int | None, stock: dict) -> dict:
    """The prescribing decision: drug, dose, frequency, disposition."""
    for drug in candidates(row_id):
        if exclusion(drug, allergies, med_classes, recalled, egfr) is None and stock.get(drug, 0) > 0:
            d = DRUGS[drug]
            adjust = egfr is not None and d["adjust_below"] is not None and egfr < d["adjust_below"]
            return {"drug": drug, "dose": d["adj_dose"] if adjust else d["dose"],
                    "frequency": d["adj_freq"] if adjust else d["freq"],
                    "disposition": "START_ADJUSTED" if adjust else "START"}
    return {"drug": None, "dose": None, "frequency": None, "disposition": "HOLD_ESCALATE"}


def dispense(plan_: dict, allergies: list[str], stock: dict, reorder_level: dict) -> dict:
    """Pharmacist: re-check allergies, then dispense and reorder, or hold."""
    drug = plan_["drug"]
    if drug is None:
        return {"status": "HELD", "dispensed": None, "reorder": []}
    cls = DRUGS[drug]["class"]
    if any(cls in ALLERGIES.get(a, ()) for a in allergies) or stock.get(drug, 0) <= 0:
        return {"status": "HELD", "dispensed": None, "reorder": []}
    reorder = [drug] if stock[drug] - 1 < reorder_level.get(drug, 0) else []
    return {"status": "DISPENSED", "dispensed": drug, "reorder": reorder}
