"""MileIQClient — the public facade."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from types import TracebackType
from typing import Any

import httpx

from . import _queries
from ._dates import to_iso_z
from .auth import Authenticator
from .config import ClientConfig
from .enums import DriveCategory
from .exceptions import AuthenticationError
from .models import Drive, DriveSummary, DriveTotals, Me, SubscriptionData


class MileIQClient:
    """Synchronous MileIQ API client.

    Construct with username/password (the client logs in lazily on first call) or
    with an existing ``token``. All GraphQL calls auto-refresh on UNAUTHENTICATED
    by re-running the Login mutation when credentials are available.
    """

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
        config: ClientConfig | None = None,
        http_client: httpx.Client | None = None,
    ):
        self._config = config or ClientConfig()
        self._owns_client = http_client is None
        self._http = http_client or httpx.Client()
        self._auth = Authenticator(self._config, username=username, password=password, token=token)
        # Wire transport into auth so login() can issue requests, and so the
        # token_provider always reflects the latest token.
        from .transport import GraphQLTransport, RestTransport

        self._gql = GraphQLTransport(
            self._http, self._config, token_provider=lambda: self._auth.token
        )
        self._rest = RestTransport(
            self._http, self._config, token_provider=lambda: self._auth.token
        )
        self._auth.transport = self._gql

    @classmethod
    def from_env(
        cls, config: ClientConfig | None = None, http_client: httpx.Client | None = None
    ) -> MileIQClient:
        """Build a client from MILEIQ_USERNAME/MILEIQ_PASSWORD (or MILEIQ_TOKEN).

        Reads environment variables and a local `.env` file via MileIQSettings.
        """
        from .config import MileIQSettings

        s = MileIQSettings()
        if not (s.token or (s.username and s.password)):
            raise AuthenticationError(
                "no credentials found: set MILEIQ_USERNAME/MILEIQ_PASSWORD (or MILEIQ_TOKEN) "
                "in the environment or a .env file",
                code="NO_CREDENTIALS",
            )
        return cls(
            username=s.username, password=s.password, token=s.token,
            config=config, http_client=http_client,
        )

    # ---- lifecycle -------------------------------------------------------
    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def __enter__(self) -> MileIQClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ---- internal call helper -------------------------------------------
    # AIDEV-NOTE: _call ensures a valid token then runs the op; on AuthenticationError
    # it re-logs-in once (token may be revoked server-side) before giving up.
    def _call(self, query: str, variables: dict[str, Any], operation: str) -> dict[str, Any]:
        """Run a GraphQL op, ensuring auth and retrying once after re-login."""
        if self._auth.token is not None or (self._auth._username and self._auth._password):
            self._auth.ensure_token()
        try:
            return self._gql.execute(query, variables, operation)
        except AuthenticationError:
            # Token may have been revoked server-side; try a fresh login once.
            if self._auth._username and self._auth._password:
                self._auth.login()
                return self._gql.execute(query, variables, operation)
            raise

    # ---- auth passthroughs ----------------------------------------------
    def validate_email(self, email: str) -> dict[str, Any]:
        return self._auth.validate_email(email)

    def login(self) -> None:
        self._auth.login()

    @property
    def token(self) -> str | None:
        return self._auth.token

    # ---- account ---------------------------------------------------------
    def get_me(self) -> Me:
        data = self._call(_queries.GET_ME, {}, "getMe")
        return Me.model_validate(data["me"])

    def get_user_data(self) -> dict[str, Any]:
        """Full account profile (purposes, vehicles, named locations). Returns raw dict."""
        return self._call(_queries.GET_USER_DATA, {}, "getUserData")["userData"]

    def get_subscription_data(self) -> SubscriptionData:
        data = self._call(_queries.GET_SUBSCRIPTION_DATA, {}, "GetSubscriptionData")
        return SubscriptionData.model_validate(data["getSubscriptionData"])

    def get_analytics_opt_out_status(self) -> bool:
        data = self._call(_queries.GET_ANALYTICS_OPT_OUT_STATUS, {}, "GetAnalyticsOptOutStatus")
        return bool(data["analyticsOptOutStatus"]["optedOut"])

    def analytics_opt_out(self) -> bool:
        data = self._call(_queries.ANALYTICS_OPT_OUT, {}, "AnalyticsOptOut")
        return bool(data["analyticsOptOut"]["ok"])

    # ---- drives (read) ---------------------------------------------------
    # AIDEV-NOTE: drive read ops share _drive_filters defaults reverse-engineered
    # from the packet capture; categories default [0,1,2] = all classifications.
    @staticmethod
    def _drive_filters(
        *,
        categories: list[int] | None,
        purposes: list[str] | None,
        vehicles: list[str] | None,
        is_frequent: bool,
        is_work_hours: bool,
        is_manual: bool,
        without_notes: bool,
    ) -> dict[str, Any]:
        return {
            "categories": categories if categories is not None else [0, 1, 2],
            "purposes": purposes or [],
            "vehicles": vehicles or [],
            "isFrequent": is_frequent,
            "isWorkHours": is_work_hours,
            "isManual": is_manual,
            "withoutNotes": without_notes,
            "search": None,
            "withRoundTripStop": True,
            "userMetric": True,
        }

    def get_drives(
        self,
        start: datetime,
        end: datetime,
        *,
        offset: int = 0,
        limit: int = 100,
        categories: list[int] | None = None,
        purposes: list[str] | None = None,
        vehicles: list[str] | None = None,
        is_frequent: bool = False,
        is_work_hours: bool = False,
        is_manual: bool = False,
        without_notes: bool = False,
    ) -> list[Drive]:
        """Fetch one page of drives between start and end (inclusive of filters)."""
        variables = {
            "startDate": to_iso_z(start),
            "endDate": to_iso_z(end),
            "offset": offset,
            "limit": limit,
            "withRoutes": True,
            **self._drive_filters(
                categories=categories, purposes=purposes, vehicles=vehicles,
                is_frequent=is_frequent, is_work_hours=is_work_hours,
                is_manual=is_manual, without_notes=without_notes,
            ),
        }
        data = self._call(_queries.GET_USER_DRIVES, variables, "getUserDrives")
        return [Drive.model_validate(d) for d in data["drives"]]

    def iter_drives(
        self,
        start: datetime,
        end: datetime,
        *,
        page_size: int = 100,
        **filters: Any,
    ) -> Iterator[Drive]:
        """Yield every drive in the range, auto-paginating by page_size."""
        offset = 0
        while True:
            page = self.get_drives(start, end, offset=offset, limit=page_size, **filters)
            yield from page
            if len(page) < page_size:
                return
            offset += page_size

    def get_drives_summary(
        self, start: datetime, end: datetime, *, user_metric: bool = True
    ) -> DriveSummary:
        variables = {
            "startDate": to_iso_z(start),
            "endDate": to_iso_z(end),
            "userMetric": user_metric,
        }
        data = self._call(_queries.GET_DRIVES_SUMMARY, variables, "getDrivesSummary")
        return DriveSummary.model_validate(data["drivesSummary"])

    def get_drives_totals(self, start: datetime, end: datetime) -> DriveTotals:
        variables = {
            "startDate": to_iso_z(start),
            "endDate": to_iso_z(end),
            **self._drive_filters(
                categories=None, purposes=None, vehicles=None,
                is_frequent=False, is_work_hours=False, is_manual=False, without_notes=False,
            ),
        }
        variables.pop("categories")  # totals query does not accept categories
        data = self._call(_queries.GET_DRIVES_TOTALS, variables, "getDrivesTotals")
        return DriveTotals.model_validate(data["drivesSummary"]["totals"])

    def edit_drives(self, edits: list[dict[str, Any]]) -> list[Drive]:
        """Bulk-edit drives. Each edit: {"objectId": str, "category": int, "purpose": str}."""
        data = self._call(_queries.EDIT_DRIVES, {"editDrivesInput": edits}, "EditDrives")
        return [Drive.model_validate(d) for d in data["editDrives"]]

    def classify_drive(
        self, drive_id: str, category: DriveCategory | int, *, purpose: str = ""
    ) -> Drive:
        """Reclassify a single drive. Convenience wrapper over edit_drives."""
        edits = [{"objectId": drive_id, "category": int(category), "purpose": purpose}]
        return self.edit_drives(edits)[0]

    # ---- Misc operations -------------------------------------------------
    def get_contacts(self) -> list[dict[str, Any]]:
        return self._call(_queries.GET_CONTACTS, {}, "getContacts")["getContacts"]

    def get_contact_types(self) -> list[str]:
        rows = self._call(_queries.GET_CONTACT_TYPES, {}, "getContactTypes")["getContactTypes"]
        return [row["label"] for row in rows]

    def get_notifications(self) -> list[dict[str, Any]]:
        return self._call(_queries.GET_NOTIFICATIONS, {}, "GetNotifications")["getNotifications"]

    def get_default_rate(self, name: str, year: str | None = None) -> dict[str, Any]:
        """Default mileage rate, e.g. name='country_us', year='2026'."""
        return self._call(_queries.DEFAULT_RATE, {"name": name, "year": year}, "DefaultRate")[
            "defaultRate"
        ]

    def search_suggestions(self, query: str) -> list[dict[str, Any]]:
        data = self._call(_queries.SEARCH_SUGGESTIONS, {"query": query}, "SearchSuggestions")
        return data["searchSuggestions"]["locations"]

    # ---- REST satellites -------------------------------------------------
    # AIDEV-NOTE: REST endpoints (teams/reports) return 404 when absent (e.g. individual
    # accounts have no team); _rest_get normalizes that to None instead of raising.
    def _rest_get(self, url: str) -> Any:
        """GET helper: 404 -> None (common for absent team/reports), else parsed JSON."""
        if self._auth._username and self._auth._password:
            self._auth.ensure_token()
        status, data = self._rest.get(url)
        if status == 404:
            return None
        return data

    def get_team(self) -> dict[str, Any] | None:
        """Team this account belongs to, or None (most individual accounts -> 404)."""
        return self._rest_get(f"{self._config.teams_base}/teams/me")

    def get_team_membership(self) -> dict[str, Any] | None:
        return self._rest_get(f"{self._config.teams_base}/teams/members/me")

    def list_contact_reports(self) -> list[dict[str, Any]] | None:
        return self._rest_get(f"{self._config.reports_base}/api/1/contact/reports")
