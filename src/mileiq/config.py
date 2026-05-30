"""Endpoints and client configuration."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic_settings import BaseSettings, SettingsConfigDict

GQL_ENDPOINT = "https://gql-gateway.mileiq.com/"
TEAMS_BASE = "https://teams.mileiq.com"
REPORTS_BASE = "https://reports-api.mileiq.com"
DASHBOARD_ORIGIN = "https://dashboard.mileiq.com"

# A desktop browser UA — the API is fronted by Cloudflare; mimic the captured client.
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0"
)


@dataclass(slots=True)
class ClientConfig:
    gql_endpoint: str = GQL_ENDPOINT
    teams_base: str = TEAMS_BASE
    reports_base: str = REPORTS_BASE
    origin: str = DASHBOARD_ORIGIN
    user_agent: str = DEFAULT_USER_AGENT
    timeout: float = 30.0


class MileIQSettings(BaseSettings):
    """Credentials from environment variables or a local `.env` file.

    Env vars: MILEIQ_USERNAME, MILEIQ_PASSWORD (also MILEIQ_TOKEN to skip login).
    `.env` is git-ignored; never commit real credentials.
    """

    model_config = SettingsConfigDict(env_prefix="MILEIQ_", env_file=".env", extra="ignore")

    username: str | None = None
    password: str | None = None
    token: str | None = None
