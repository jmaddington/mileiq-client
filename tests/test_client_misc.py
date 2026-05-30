
from mileiq import MileIQClient


def _client(monkeypatch, payload):
    c = MileIQClient(token="pretend")
    monkeypatch.setattr(c, "_call", lambda q, v, op: payload)
    return c


def test_get_contacts(monkeypatch):
    c = _client(monkeypatch, {"getContacts": [
        {"id": "c1", "firstName": "Ada", "lastName": "L", "email": "a@x.com", "relationship": "client"}]})
    assert c.get_contacts()[0]["firstName"] == "Ada"


def test_get_contact_types(monkeypatch):
    c = _client(monkeypatch, {"getContactTypes": [{"label": "Client"}, {"label": "Employee"}]})
    assert c.get_contact_types() == ["Client", "Employee"]


def test_get_notifications(monkeypatch):
    c = _client(monkeypatch, {"getNotifications": [{"code": "X", "status": "PENDING"}]})
    assert c.get_notifications()[0]["status"] == "PENDING"


def test_default_rate(monkeypatch):
    c = _client(monkeypatch, {"defaultRate": {"name": "country_us", "year": "2026", "currency": "USD"}})
    rate = c.get_default_rate("country_us", "2026")
    assert rate["currency"] == "USD"


def test_search_suggestions(monkeypatch):
    c = _client(monkeypatch, {"searchSuggestions": {"locations": [{"name": "Home", "city": "Knoxville"}]}})
    locs = c.search_suggestions("Ho")
    assert locs[0]["city"] == "Knoxville"
