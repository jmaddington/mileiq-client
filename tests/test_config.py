import pytest

from mileiq import MileIQClient
from mileiq.config import MileIQSettings
from mileiq.exceptions import AuthenticationError


def test_settings_read_from_env(monkeypatch):
    monkeypatch.setenv("MILEIQ_USERNAME", "u@example.com")
    monkeypatch.setenv("MILEIQ_PASSWORD", "secret")
    # Point env_file at a nonexistent path so a stray real .env can't influence the test.
    s = MileIQSettings(_env_file=None)
    assert s.username == "u@example.com"
    assert s.password == "secret"


def test_settings_read_from_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("MILEIQ_USERNAME", raising=False)
    monkeypatch.delenv("MILEIQ_PASSWORD", raising=False)
    env = tmp_path / ".env"
    env.write_text("MILEIQ_USERNAME=file@example.com\nMILEIQ_PASSWORD=filepw\n")
    s = MileIQSettings(_env_file=str(env))
    assert s.username == "file@example.com"
    assert s.password == "filepw"


def test_from_env_builds_client(monkeypatch):
    monkeypatch.setenv("MILEIQ_USERNAME", "u@example.com")
    monkeypatch.setenv("MILEIQ_PASSWORD", "secret")
    monkeypatch.delenv("MILEIQ_TOKEN", raising=False)
    with MileIQClient.from_env() as client:
        assert client._auth._username == "u@example.com"


def test_from_env_raises_without_credentials(tmp_path, monkeypatch):
    for var in ("MILEIQ_USERNAME", "MILEIQ_PASSWORD", "MILEIQ_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(tmp_path)  # run in empty dir so no real .env is discovered
    with pytest.raises(AuthenticationError) as exc:
        MileIQClient.from_env()
    assert exc.value.code == "NO_CREDENTIALS"
