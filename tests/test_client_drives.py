from datetime import datetime, timezone

from mileiq import MileIQClient
from mileiq._dates import to_iso_z
from mileiq.enums import DriveCategory
from mileiq.models import Drive, DriveSummary, DriveTotals


def test_to_iso_z_format():
    dt = datetime(2026, 5, 1, 4, 0, 0, tzinfo=timezone.utc)
    assert to_iso_z(dt) == "2026-05-01T04:00:00.000Z"


def _client(monkeypatch, payloads):
    """payloads: list of dicts returned by successive _call invocations."""
    client = MileIQClient(token="pretend")
    seq = iter(payloads)
    monkeypatch.setattr(client, "_call", lambda q, v, op: next(seq))
    return client


def test_get_drives_parses_models(monkeypatch):
    c = _client(monkeypatch, [{"drives": [
        {"id": "d1", "purpose": {"category": 1}, "value": 2.0},
        {"id": "d2", "purpose": {"category": 0}, "value": 0.0},
    ]}])
    drives = c.get_drives(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert [d.id for d in drives] == ["d1", "d2"]
    assert isinstance(drives[0], Drive)
    assert drives[0].purpose.category == DriveCategory.PERSONAL  # category 1 == personal


def test_iter_drives_paginates(monkeypatch):
    # page 1 full (limit=2), page 2 short -> stop.
    pages = [
        {"drives": [{"id": "a", "purpose": {"category": 0}}, {"id": "b", "purpose": {"category": 0}}]},
        {"drives": [{"id": "c", "purpose": {"category": 0}}]},
    ]
    c = _client(monkeypatch, pages)
    ids = [d.id for d in c.iter_drives(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1), page_size=2)]
    assert ids == ["a", "b", "c"]


def test_get_drives_summary(monkeypatch):
    c = _client(monkeypatch, [{"drivesSummary": {
        "distance": 5.0, "personalValue": 1.0, "businessValue": 2.0, "unclassifiedValue": 2.0}}])
    s = c.get_drives_summary(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert isinstance(s, DriveSummary)
    assert s.business_value == 2.0


def test_get_drives_totals(monkeypatch):
    c = _client(monkeypatch, [{"drivesSummary": {"totals": {
        "all": 9, "personal": 1, "business": 2, "unclassified": 6}}}])
    t = c.get_drives_totals(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert isinstance(t, DriveTotals)
    assert t.all == 9


def test_edit_drives_sends_input(monkeypatch):
    captured = {}
    c = MileIQClient(token="pretend")

    def fake_call(query, variables, op):
        captured["variables"] = variables
        captured["op"] = op
        return {"editDrives": [{"id": "d1", "purpose": {"category": 1}}]}

    monkeypatch.setattr(c, "_call", fake_call)
    out = c.edit_drives([{"objectId": "d1", "category": 1, "purpose": ""}])
    assert captured["op"] == "EditDrives"
    assert captured["variables"]["editDrivesInput"][0]["objectId"] == "d1"
    assert out[0].purpose.category == DriveCategory.PERSONAL  # category 1 == personal


def test_classify_drive_convenience(monkeypatch):
    captured = {}
    c = MileIQClient(token="pretend")
    monkeypatch.setattr(
        c, "_call",
        lambda q, v, op: captured.update(v) or {"editDrives": [{"id": "d9", "purpose": {"category": 1}}]},
    )
    out = c.classify_drive("d9", DriveCategory.PERSONAL, purpose="Visiting family")
    assert captured["editDrivesInput"] == [
        {"objectId": "d9", "category": 1, "purpose": "Visiting family"}  # PERSONAL == 1
    ]
    assert out.purpose.category == DriveCategory.PERSONAL
