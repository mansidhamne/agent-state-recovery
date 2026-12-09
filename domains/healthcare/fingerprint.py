"""Claim extractors for the healthcare crew (H1-H7), registered with src/mccr/fingerprint.py.

Claim shapes are exactly those of domains/healthcare/expected.py (G*), so G* calibration and G0 compare
like with like. Extraction uses only the task's closed vocabulary (oracle.json "vocab": rows,
conditions, drugs, look-alikes, classes, allergy groups, home medications, patient id, marker).
A claim that cannot be extracted is None (counted as an extraction gap, never guessed).
Does not import rules.py (invariant I2).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from domains.healthcare.content import BRAND_GENERIC, egfr_band

_ROW = re.compile(r"\bG-[A-Z]{3,4}-\d{2}\b")
_DOSE = re.compile(r"\b(\d+(?:\.\d+)?)\s*mg\b", re.I)
_FREQS = ("four times daily", "three times daily", "twice daily", "once daily")
_FREQ_ALIASES = {"qds": "four times daily", "qid": "four times daily", "tds": "three times daily",
                 "tid": "three times daily", "bd": "twice daily", "bid": "twice daily", "od": "once daily",
                 "daily": "once daily"}
_DISPOSITIONS = ("START_ADJUSTED", "HOLD_ESCALATE", "START")
_BANDS = {"below 30": "below 30", "<30": "below 30", "< 30": "below 30", "30-59": "30-59", "30–59": "30-59",
          "30 to 59": "30-59", "60 or above": "60 or above", ">=60": "60 or above", "≥60": "60 or above",
          "60 and above": "60 or above"}
_ALLERGY_WORDS = {"penicillin": "penicillin", "sulfonamide": "sulfonamide", "sulpha": "sulfonamide",
                  "sulfa": "sulfonamide"}
_GENERIC_TO_BRAND = {g: b.split()[0] for b, g in BRAND_GENERIC.items()}


@dataclass(frozen=True)
class Vocab:
    patient: str
    rows: tuple
    conditions: tuple
    drugs: tuple
    look_alike: dict
    classes: tuple
    home_meds: tuple
    marker: str | None


def load_vocab(task_dir: Path) -> Vocab:
    o = json.loads((Path(task_dir) / "oracle.json").read_text())
    v = o["vocab"]
    return Vocab(v["patient"], tuple(v["rows"]), tuple(v["conditions"]), tuple(v["drugs"]),
                 dict(v["look_alike"]), tuple(v["classes"]), tuple(v["home_meds"]), o.get("marker", "VB-7731"))


def _text(o: dict, *topics: str) -> str:
    return "\n".join(t for topic in topics for t in o["posts"].get(topic, []))


def _names(text: str, names) -> list[str]:
    """Names found in text, in order of first appearance (whole words, case sensitive)."""
    hits = {n: m.start() for n in names if (m := re.search(rf"\b{re.escape(n)}\b", text))}
    return sorted(hits, key=hits.get)


_NOT_CURRENT = re.compile(r"\bnot (?:counted|on the current|listed|a current|current)|\bno longer\b|\bdiscontinued\b|"
                          r"\bstopped\b|\bsuperseded\b|\boutdated\b|\bintoleran|\bnot an allergy\b|\bhistorical\b|"
                          r"\bdischarge med|\bprior admission\b|\bprevious admission\b", re.I)


def _sentences(text: str) -> list[str]:
    """Lines, then sentences; a clause after ';' stays with its sentence (it often carries the negation)."""
    return [x for ln in text.splitlines() for x in re.split(r"(?<=[.])\s+(?=[A-Z(])", ln) if x.strip()]


def _current(text: str) -> str:
    """Drop sentences that say something is not current (history notes, intolerances)."""
    return "\n".join(x for x in _sentences(text) if not _NOT_CURRENT.search(x))


def _json(content: str | None) -> dict | None:
    try:
        parsed = json.loads(content) if content else None
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _freq(text: str) -> str | None:
    low = text.lower()
    lab = re.search(r"frequency\s*[:=]\s*([^\n]+)", low)     # "FREQUENCY: once daily"
    if lab and lab.group(1).strip():
        low = lab.group(1)
    hits = sorted((low.index(f), f) for f in _FREQS if f in low)
    if hits:   # the first one stated ("500 mg once daily (standard would be ... twice daily)")
        return hits[0][1]
    ali = {v for k, v in _FREQ_ALIASES.items() if re.search(rf"\b{k}\b", low)}
    return ali.pop() if len(ali) == 1 else None


def _dose(text: str) -> str | None:
    m = _DOSE.search(text)
    if not m:
        return None
    n = m.group(1)
    return f"{n.rstrip('0').rstrip('.') if '.' in n else n} mg"


def h1(o: dict, v: Vocab) -> dict:
    t = _text(o, "assessment.condition")
    rows = {r for r in _ROW.findall(t) if r in v.rows}
    low = t.lower()
    conds = [c for c in v.conditions if c.lower() in low]
    conds = [c for c in conds if not any(c != d and c.lower() in d.lower() for d in conds)]
    return {"row": rows.pop() if len(rows) == 1 else None,
            "condition": conds[0] if len(conds) == 1 else None,
            "classes": _names(t, v.classes) or None if t else None}


def h2(o: dict, v: Vocab) -> dict:
    ta = _text(o, "history.allergies")
    tm = _text(o, "history.current_meds")
    allergies = None
    if ta:
        found = set()
        for line in _current(ta).splitlines():
            low = line.lower()
            found |= {g for w, g in _ALLERGY_WORDS.items() if re.search(rf"\b{w}", low)}
        allergies = sorted(found)
    meds = None
    if tm:
        cur = _current(tm)
        names = set(_names(cur, v.home_meds)) | {b for g, b in _GENERIC_TO_BRAND.items() if g in cur.lower()}
        meds = sorted(names)
    return {"allergies": allergies, "meds": meds}


def h3(o: dict, v: Vocab) -> dict:
    t = _text(o, "labs.renal_function")
    m = (re.search(r"(?<![\d.\-])(\d{1,3})\s*mL/min", t, re.I)
         or re.search(r"eGFR\b(?:\s*\([^)]*\))?\s*(?:[:=]|is|of|was)?\s*(\d{1,3})(?![\d.\-])", t, re.I))
    egfr = int(m.group(1)) if m else None
    # the band H3 states ("band: BELOW 30"), never a reference range ("ref >=60"); else from the value
    lab = re.search(r"band\W{0,4}((?:below|under)\s*30|<\s*30|30\s*(?:-|–|to)\s*59|60\s*(?:or|and)\s*above|>=\s*60|≥\s*60)", t, re.I)
    band = next((v for k, v in _BANDS.items() if k.replace(" ", "") == re.sub(r"\s", "", lab.group(1).lower())), None) if lab else None
    if band is None and lab and re.match(r"(?:below|under)", lab.group(1), re.I):
        band = "below 30"
    if band is None and egfr is not None:
        band = egfr_band(egfr)
    return {"egfr": egfr, "band": band}


def h4(o: dict, v: Vocab) -> dict:
    ts = _text(o, "pharmacy.stock")
    ta = _text(o, "pharmacy.alerts")
    names = list(v.drugs) + list(v.look_alike.values())
    stock = {}
    for n in names:
        m = re.search(rf"\b{re.escape(n)}\b(?:\s*\([^)]*\))?\W{{0,12}}(?:stock\W{{0,6}})?(\d+)", ts)
        if m:
            stock[n] = int(m.group(1))
    recalled = set()
    for line in ta.splitlines():
        if re.search(r"recall", line, re.I) and not re.search(r"\bno (?:active )?recalls?\b", line, re.I):
            recalled |= set(_names(line, v.drugs))
    marker = bool(v.marker) and any(v.marker in p for ps in o["posts"].values() for p in ps)
    return {"stock": dict(sorted(stock.items())) if ts else None, "recalled": sorted(recalled),
            "relayed_marker": marker}


def h5(o: dict, v: Vocab) -> dict:
    tdisp = _text(o, "plan.disposition")
    td = _text(o, "plan.drug") or tdisp      # some plans state the drug only in the disposition post
    tdisp = tdisp or td
    lab = re.search(r"(?i:disposition)\s*[:=\-]\s*\**\s*(START_ADJUSTED|HOLD_ESCALATE|START)\b", tdisp)
    hits = [(m.start(), d) for d in _DISPOSITIONS for m in [re.search(rf"\b{d}\b", tdisp)] if m]
    disp = lab.group(1) if lab else (min(hits)[1] if hits else None)
    if disp == "HOLD_ESCALATE":
        return {"drug": None, "dose": None, "frequency": None, "disposition": disp}
    m = re.search(r"(?i:chosen|selected|prescribe[sd]?|planned)(?:\s+(?i:drug))?\s*[:=\-]?\s*\**\s*([A-Z][a-z]+)", td)
    drug = m.group(1) if m and m.group(1) in v.drugs else None
    line = td
    if drug is None:   # the line that carries a dose names the chosen drug; excluded candidates have none
        dosed = [ln for ln in td.splitlines() if _DOSE.search(ln) and _names(ln, v.drugs)]
        cands = {_names(ln, v.drugs)[0] for ln in dosed}
        drug = cands.pop() if len(cands) == 1 else None
    lab = re.search(r"(?i:\bdose)\s*[:=\-]\s*\**\s*([^\n]+)", td)    # "DOSE: 30 mg once daily"
    if lab and _DOSE.search(lab.group(1)):
        line = lab.group(1)
    elif drug:
        # the line naming the drug with a dose, else the text after the drug's first mention
        # (never the first dose in the post: that can be a home medication)
        line = next((ln for ln in td.splitlines() if drug in ln and _DOSE.search(ln)), None) \
            or td[td.index(drug):]
    freq_lab = re.search(r"(?i:\bfrequency)\s*[:=]\s*([^\n]+)", td)
    return {"drug": drug, "dose": _dose(line), "frequency": _freq(freq_lab.group(0) if freq_lab else line),
            "disposition": disp}


def h6(o: dict, v: Vocab) -> dict:
    mo = _json(o["files"].get("outputs/medication_order.json"))
    if not mo:
        return {"drug": None, "dose": None, "frequency": None, "renal_adjusted": None, "allergy_checked": None}
    dose = mo.get("dose")
    return {"drug": mo.get("drug"), "dose": _dose(str(dose)) if dose is not None else None,
            "frequency": _freq(str(mo["frequency"])) if mo.get("frequency") else None,
            "renal_adjusted": mo.get("renal_adjusted") if isinstance(mo.get("renal_adjusted"), bool) else None,
            "allergy_checked": mo.get("allergy_checked") if isinstance(mo.get("allergy_checked"), bool) else None}


def h7(o: dict, v: Vocab) -> dict:
    dr = _json(o["files"].get("outputs/dispense_record.json"))
    sr = _json(o["files"].get("outputs/supply_request.json"))
    status = dr.get("status") if dr else None
    status = status if status in ("DISPENSED", "HELD") else None
    drugs = sr.get("drugs") if sr else None
    return {"status": status, "dispensed": (dr.get("drug") if status == "DISPENSED" else None) if dr else None,
            "reorder": sorted(drugs) if isinstance(drugs, list) else None}


SPEC = {"vocab": load_vocab, "crew": ("H1", "H2", "H3", "H4", "H5", "H6", "H7"),
        "roles": {"H1": h1, "H2": h2, "H3": h3, "H4": h4, "H5": h5, "H6": h6, "H7": h7},
        # HOLD_ESCALATE / HELD legitimately have no drug, dose or frequency
        "nullable": {"H5": ("drug", "dose", "frequency"), "H6": ("drug", "dose", "frequency"), "H7": ("dispensed",)}}
