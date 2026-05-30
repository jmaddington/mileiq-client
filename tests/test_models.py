import json
from pathlib import Path

from mileiq.enums import DriveCategory
from mileiq.models import Drive, DriveSummary, DriveTotals

FIXTURE = Path(__file__).parent / "fixtures" / "drive.json"


def test_drive_parses_fixture():
    drive = Drive.model_validate(json.loads(FIXTURE.read_text()))
    assert drive.id == "6955b7b09526c96cee7df0ef"
    assert drive.google_distance == 3.9327654792254516
    assert drive.purpose.category == DriveCategory.UNCLASSIFIED
    assert drive.start_location.name == "Knoxville"
    assert drive.end_location.is_named is True
    assert drive.is_reported is False


def test_drive_preserves_unmodeled_fields():
    # extra="allow": fields we didn't declare are still accessible.
    drive = Drive.model_validate({"id": "x", "purpose": {"category": 1}, "isJoinedDrive": True})
    assert drive.isJoinedDrive is True


def test_summary_and_totals_parse():
    s = DriveSummary.model_validate(
        {"distance": 10.0, "personalValue": 1.0, "businessValue": 2.0, "unclassifiedValue": 3.0}
    )
    assert s.business_value == 2.0
    t = DriveTotals.model_validate({"all": 9, "personal": 1, "business": 2, "unclassified": 6})
    assert t.business == 2
