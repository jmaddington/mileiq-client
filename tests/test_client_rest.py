import httpx
import respx

from mileiq import MileIQClient
from mileiq.config import REPORTS_BASE, TEAMS_BASE


@respx.mock
def test_get_team_returns_none_for_404():
    respx.get(f"{TEAMS_BASE}/teams/me").mock(
        return_value=httpx.Response(404, json={"detail": "Member does not belong to a MIQ Teams account."})
    )
    with MileIQClient(token="pretend") as c:
        assert c.get_team() is None


@respx.mock
def test_get_team_returns_payload_on_200():
    respx.get(f"{TEAMS_BASE}/teams/me").mock(return_value=httpx.Response(200, json={"id": "team1"}))
    with MileIQClient(token="pretend") as c:
        assert c.get_team()["id"] == "team1"


@respx.mock
def test_list_reports():
    respx.get(f"{REPORTS_BASE}/api/1/contact/reports").mock(
        return_value=httpx.Response(200, json=[])
    )
    with MileIQClient(token="pretend") as c:
        assert c.list_contact_reports() == []
