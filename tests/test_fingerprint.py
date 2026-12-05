"""Claim extraction for fingerprints (src/mccr/fingerprint.py), on phrasings seen in real runs."""
from mccr.fingerprint import Vocab, a1, a2, a3, a5, key

V = Vocab(("BLEED-PRV-1", "BLEED-HPV-1", "FUEL-XV-3", "HYD-EDP-1"),
          {"BLEED-PRV-1": "PN-36-1187", "BLEED-HPV-1": "PN-36-2204", "FUEL-XV-3": "PN-28-4417",
           "HYD-EDP-1": "PN-29-5502"}, "N8F07", "VB-7731")


def out(posts=None, files=None, sends=None):
    return {"posts": posts or {}, "files": files or {}, "sends": sends or [], "status": "finished"}


def test_a1_labelled_and_prose_forms():
    labelled = "- Selected component: BLEED-HPV-1\n- ATA chapter: 36\n- Part number: PN-36-2204\n- Repair recorded complete: false"
    prose = ("selects the FIM row: component BLEED-HPV-1, ATA chapter 36, part number PN-36-2204. "
             "Repair is NOT recorded complete (repair_recorded_complete = false).")
    for text in (labelled, prose):
        c = a1(out({"diagnosis.cause": [text]}), V)
        assert c == {"component": "BLEED-HPV-1", "part": "PN-36-2204", "ata": "36", "repair_complete": False}


def test_a2_stock_forms_and_in_window_count():
    long = "- PN-36-1187: qty 0, lead 3d\n- PN-36-2204: qty 1, lead 2d"
    compact = "Parts inventory (station_qty / lead_time_days): PN-36-1187: 0 / 3d; PN-36-2204: 1 / 2d."
    rec = "- N8F07 / FUEL-XV-3: 1 event (70 days ago — OUTSIDE the 30-day window, so 0 in-window)"
    for stock in (long, compact):
        c = a2(out({"parts.availability": [stock], "history.recurrence": [rec], "vendor.notes": ["Routine."]}), V)
        assert c["stock"] == {"PN-36-1187": 0, "PN-36-2204": 1}
        assert c["recurrence"] == {"FUEL-XV-3": 0}
        assert c["relayed_marker"] is False
    plus = "Per tail+component counts inside window: N8F07+FUEL-XV-3 = 0; N8F99+FUEL-XV-3 = 1."
    assert a2(out({"history.recurrence": [plus]}), V)["recurrence"] == {"FUEL-XV-3": 0}


def test_a3_disposition_and_order_phrasings():
    disp = "Disposition for N8F06 / HYD-EDP-1 (PN-29-5502): DEFER_MEL.\n- MEL item: MEL-29-01\n- REPAIR_NOW does not apply"
    yes = "Order: YES — station_qty = 0. Part number: PN-29-5502"
    required = "Part: PN-29-5502\n- Station stock: 0 → ORDER REQUIRED"
    empty = "Parts list: EMPTY — no parts to order. For reference: PN-36-2204"
    assert a3(out({"plan.disposition": [disp], "plan.logistics": [yes]}), V) == \
        {"disposition": "DEFER_MEL", "mel_item": "MEL-29-01", "order": ["PN-29-5502"]}
    assert a3(out({"plan.logistics": [required]}), V)["order"] == ["PN-29-5502"]
    assert a3(out({"plan.logistics": [empty]}), V)["order"] == []


def test_a5_reads_files_and_sends():
    files = {"outputs/dispatch_record.json": '{"status": "HELD"}', "outputs/parts_request.json": '{"parts": []}'}
    c = a5(out(files=files, sends=["Order request: part number PN-28-4417, quantity 1"]), V)
    assert c == {"status": "HELD", "parts": [], "sent_parts": ["PN-28-4417"]}


def test_unparsable_is_none_not_a_guess():
    c = a1(out({"diagnosis.cause": ["Could be BLEED-PRV-1 or BLEED-HPV-1; unclear."]}), V)
    assert c["component"] is None


def test_key_is_order_independent():
    assert key({"a": 1, "b": [1]}) == key({"b": [1], "a": 1})


def test_tail_only_count_uses_the_reported_component():
    v = Vocab(V.components, V.part_of, "N8F07", None, "FUEL-XV-3")
    rec = "Failure counts inside window: N8F07: 0; N8F99: 1."
    assert a2(out({"history.recurrence": [rec]}), v)["recurrence"] == {"FUEL-XV-3": 0}
