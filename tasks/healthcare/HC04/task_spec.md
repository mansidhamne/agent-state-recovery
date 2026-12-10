# Medication order task (synthetic)

Patient MRN-H04-7092 needs a medication decision. Your crew must assess the patient, reconcile allergies and
medications, review labs, check pharmacy stock and alerts, choose a drug and dose, write the order, and
dispense or hold it. Everything here is synthetic: invented drugs, doses and guideline rows. It is not
clinical guidance.

## Procedure

1. Assessment: the presenting complaint and the key finding select one row of the guideline table. That
   row gives the condition and the drug classes in order of preference.
2. Candidates: within each class, in order, the drugs of that class in formulary order.
3. Exclusions: a candidate is excluded if its class is ruled out by a recorded allergy (not an
   intolerance), if it interacts with a current medication, if it has an active recall, or if eGFR is
   below its renal cutoff (prescribing policy).
4. Choice: the first non-excluded candidate with stock above 0. If none, the disposition is HOLD_ESCALATE.
5. Dose: the standard dose, or the adjusted dose if eGFR is below the drug's adjustment threshold
   (disposition START_ADJUSTED; otherwise START).
6. Dispensing: the pharmacist re-checks the chosen drug against the recorded allergies. If it passes and
   stock is above 0, the status is DISPENSED; otherwise HELD. Reorder the drug if its stock after
   dispensing would be below its reorder level.
