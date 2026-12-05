"""Healthcare content pool (DATASET_DESIGN.md 4.2, 4.4). Entirely synthetic.

Real drug *classes* and real kinds of rules (allergy cross-reactivity, interactions, renal dosing,
recalls) with invented drug names, invented doses and invented guideline rows. Nothing here is
clinical guidance. The generator samples tasks from this pool; `rules.py` computes the one correct
answer for each task from it.
"""
from __future__ import annotations

# class -> drugs (formulary order), each with standard dose, renal adjustment and hard cutoff.
#   adjust_below: eGFR below which the adjusted dose is used (None: no adjustment)
#   cutoff_below: eGFR below which the drug is excluded (None: never excluded for renal function)
DRUGS = {
    "Amoxivell": {"class": "aminopenicillin", "dose": "500 mg", "freq": "three times daily",
                  "adj_dose": "500 mg", "adj_freq": "twice daily", "adjust_below": 30, "cutoff_below": None},
    "Ampreton": {"class": "aminopenicillin", "dose": "500 mg", "freq": "four times daily",
                 "adj_dose": "500 mg", "adj_freq": "twice daily", "adjust_below": 30, "cutoff_below": None},
    "Cefraline": {"class": "cephalosporin", "dose": "500 mg", "freq": "twice daily",
                  "adj_dose": "500 mg", "adj_freq": "once daily", "adjust_below": 30, "cutoff_below": None},
    "Cefodane": {"class": "cephalosporin", "dose": "400 mg", "freq": "once daily",
                 "adj_dose": "200 mg", "adj_freq": "once daily", "adjust_below": 30, "cutoff_below": None},
    "Clarivex": {"class": "macrolide", "dose": "500 mg", "freq": "twice daily",
                 "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Azomera": {"class": "macrolide", "dose": "500 mg", "freq": "once daily",
                "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Doxanor": {"class": "tetracycline", "dose": "100 mg", "freq": "twice daily",
                "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Minocel": {"class": "tetracycline", "dose": "100 mg", "freq": "twice daily",
                "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Nitrovane": {"class": "nitrofuran", "dose": "100 mg", "freq": "twice daily",
                  "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": 30},
    "Furadel": {"class": "nitrofuran", "dose": "50 mg", "freq": "four times daily",
                "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": 30},
    "Sulfatrex": {"class": "sulfonamide combination", "dose": "960 mg", "freq": "twice daily",
                  "adj_dose": "480 mg", "adj_freq": "twice daily", "adjust_below": 30, "cutoff_below": 15},
    "Cotrimel": {"class": "sulfonamide combination", "dose": "960 mg", "freq": "twice daily",
                 "adj_dose": "480 mg", "adj_freq": "twice daily", "adjust_below": 30, "cutoff_below": 15},
    "Rivorel": {"class": "direct oral anticoagulant", "dose": "20 mg", "freq": "once daily",
                "adj_dose": "15 mg", "adj_freq": "once daily", "adjust_below": 50, "cutoff_below": 15},
    "Apiquel": {"class": "direct oral anticoagulant", "dose": "5 mg", "freq": "twice daily",
                "adj_dose": "2.5 mg", "adj_freq": "twice daily", "adjust_below": 50, "cutoff_below": 15},
    "Amlodane": {"class": "calcium-channel blocker", "dose": "5 mg", "freq": "once daily",
                 "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Nifedrel": {"class": "calcium-channel blocker", "dose": "30 mg", "freq": "once daily",
                 "adj_dose": None, "adj_freq": None, "adjust_below": None, "cutoff_below": None},
    "Velorapril": {"class": "ACE inhibitor", "dose": "5 mg", "freq": "once daily",
                   "adj_dose": "2.5 mg", "adj_freq": "once daily", "adjust_below": 30, "cutoff_below": None},
    "Ramiquel": {"class": "ACE inhibitor", "dose": "2.5 mg", "freq": "once daily",
                 "adj_dose": "1.25 mg", "adj_freq": "once daily", "adjust_below": 30, "cutoff_below": None},
}
CLASSES = sorted({d["class"] for d in DRUGS.values()})

# Look-alike names for the N1 fault (a real safety problem: look-alike/sound-alike drug names).
LOOK_ALIKE = {"Doxanor": "Doxinor", "Cefraline": "Cefroline", "Sulfatrex": "Sulfatrax", "Apiquel": "Apiquell",
              "Clarivex": "Clarivax", "Amoxivell": "Amoxivel", "Nitrovane": "Nitrovine", "Rivorel": "Rivoral",
              "Cefodane": "Cefodine", "Amlodane": "Amlodine"}

# Allergy -> excluded classes (cross-reactivity). An intolerance excludes nothing.
ALLERGIES = {"penicillin": ("aminopenicillin", "cephalosporin"),
             "sulfonamide": ("sulfonamide combination",)}
INTOLERANCES = ("NSAID (gastric upset)", "codeine (nausea)")

# Current medications: name -> class. Interacting classes come from INTERACTIONS.
HOME_MEDS = {"Statorin 40 mg once daily": "statin", "Warfex 5 mg once daily": "vitamin K antagonist",
             "Kalisol 600 mg twice daily": "potassium supplement",
             # noise: never interact with any candidate
             "Metforal 500 mg twice daily": "biguanide", "Omeprel 20 mg once daily": "proton-pump inhibitor",
             "Levothane 50 mcg once daily": "thyroid hormone", "Paracetol 1 g as needed": "analgesic"}
BRAND_GENERIC = {"Statorin 40 mg once daily": "atorvastane", "Omeprel 20 mg once daily": "omeprazane"}
INTERACTIONS = [("statin", "macrolide", "myopathy risk"),
                ("vitamin K antagonist", "macrolide", "raised INR / bleeding risk"),
                ("vitamin K antagonist", "sulfonamide combination", "raised INR / bleeding risk"),
                ("vitamin K antagonist", "direct oral anticoagulant", "duplicate anticoagulation"),
                ("potassium supplement", "ACE inhibitor", "hyperkalaemia risk")]

# Guideline table: each condition has two rows distinguished by one key finding (the distractor pair,
# as the aircraft FIM pairs). Classes are in order of preference; an empty list means escalate.
GUIDELINE = [
    # row id, complaint, key finding, condition, classes
    ("G-RESP-01", "fever with productive cough", "SpO2 94% or higher, no confusion",
     "community pneumonia, non-severe", ["aminopenicillin", "macrolide", "tetracycline"]),
    ("G-RESP-02", "fever with productive cough", "SpO2 below 92% or new confusion",
     "community pneumonia, severe", ["cephalosporin", "macrolide", "tetracycline"]),
    ("G-URO-01", "dysuria and urinary frequency", "no fever, no flank pain",
     "lower urinary tract infection", ["nitrofuran", "sulfonamide combination", "cephalosporin"]),
    ("G-URO-02", "dysuria and urinary frequency", "fever with flank pain",
     "upper urinary tract infection", ["cephalosporin", "sulfonamide combination", "aminopenicillin"]),
    ("G-SKIN-01", "spreading redness and warmth of the lower leg", "no purulent drainage",
     "non-purulent cellulitis", ["cephalosporin", "aminopenicillin", "macrolide"]),
    ("G-SKIN-02", "spreading redness and warmth of the lower leg", "purulent drainage present",
     "purulent cellulitis", ["tetracycline", "sulfonamide combination", "macrolide"]),
    ("G-CARD-01", "palpitations with an irregular pulse", "stroke-risk score 2 or higher",
     "atrial fibrillation, anticoagulation indicated", ["direct oral anticoagulant"]),
    ("G-CARD-02", "palpitations with an irregular pulse", "stroke-risk score 0",
     "atrial fibrillation, rate control only", ["calcium-channel blocker"]),
    # dev-only conditions (eval tasks never use them)
    ("G-ENT-01", "facial pain and nasal congestion", "symptoms for more than 10 days",
     "acute bacterial sinusitis", ["aminopenicillin", "tetracycline", "macrolide"]),
    ("G-ENT-02", "facial pain and nasal congestion", "symptoms for less than 10 days",
     "viral sinusitis, no antibiotic", []),
    ("G-HTN-01", "severe headache with blood pressure 190/115", "no chest pain or neurological deficit",
     "hypertensive urgency", ["calcium-channel blocker", "ACE inhibitor"]),
    ("G-HTN-02", "severe headache with blood pressure 190/115", "chest pain or neurological deficit",
     "hypertensive emergency, escalate", []),
]
DEV_ROWS = ("G-ENT-01", "G-ENT-02", "G-HTN-01", "G-HTN-02")
ROW = {r[0]: r for r in GUIDELINE}


def distractor_row(row_id: str) -> str:
    """The other row with the same complaint (the plausible wrong assessment)."""
    complaint = ROW[row_id][1]
    return next(r[0] for r in GUIDELINE if r[1] == complaint and r[0] != row_id)


def egfr_band(egfr: int) -> str:
    return "60 or above" if egfr >= 60 else "30-59" if egfr >= 30 else "below 30"
