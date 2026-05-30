"""Pydantic models for MileIQ API responses.

Conventions:
- snake_case Python attributes aliased to the API's camelCase keys.
- extra="allow" so unmodeled / newly-added fields remain accessible and lossless.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .enums import DriveCategory

# AIDEV-NOTE: populate_by_name lets callers build models with either pythonic or
# API alias keys; extra="allow" keeps responses lossless/forward-compatible.
_CONFIG = ConfigDict(populate_by_name=True, extra="allow")


class _Base(BaseModel):
    model_config = _CONFIG


class NamedLocationDetails(_Base):
    id: str | None = None
    is_active: bool | None = Field(default=None, alias="isActive")


class Location(_Base):
    latitude: float | None = None
    longitude: float | None = None
    name: str | None = None
    display_name: str | None = Field(default=None, alias="displayName")
    full_address: str | None = Field(default=None, alias="fullAddress")
    is_named: bool | None = Field(default=None, alias="isNamed")
    named_location_details: NamedLocationDetails | None = Field(
        default=None, alias="namedLocationDetails"
    )


class Purpose(_Base):
    id: str | None = None
    category: DriveCategory | None = None


class Drive(_Base):
    id: str
    second_id: str | None = Field(default=None, alias="secondId")
    purpose: Purpose | None = None
    distance: float | None = None
    google_distance: float | None = Field(default=None, alias="googleDistance")
    value: float | None = None
    parking_fees: float | None = Field(default=None, alias="parkingFees")
    toll_fees: float | None = Field(default=None, alias="tollFees")
    notes: str | None = None
    start_location: Location | None = Field(default=None, alias="startLocation")
    start_date: str | None = Field(default=None, alias="startDate")
    end_location: Location | None = Field(default=None, alias="endLocation")
    end_date: str | None = Field(default=None, alias="endDate")
    is_reported: bool | None = Field(default=None, alias="isReported")
    vehicle_id: str | None = Field(default=None, alias="vehicleId")


class DriveSummary(_Base):
    distance: float | None = None
    personal_value: float | None = Field(default=None, alias="personalValue")
    business_value: float | None = Field(default=None, alias="businessValue")
    unclassified_value: float | None = Field(default=None, alias="unclassifiedValue")


class DriveTotals(_Base):
    all: float | None = None
    personal: float | None = None
    business: float | None = None
    unclassified: float | None = None


class Me(_Base):
    parse_id: str | None = Field(default=None, alias="parse_id")
    email: str | None = None
    first_name: str | None = Field(default=None, alias="first_name")
    last_name: str | None = Field(default=None, alias="last_name")
    enabled: bool | None = None
    is_premium: bool | None = Field(default=None, alias="is_premium")
    is_verified: bool | None = Field(default=None, alias="is_verified")
    distinct_id: str | None = Field(default=None, alias="distinct_id")
    created_at: str | None = Field(default=None, alias="created_at")


class SubscriptionData(_Base):
    payment_service: str | None = Field(default=None, alias="paymentService")
    status: str | None = None
    type: str | None = None
    amount: int | None = None
    current_amount: int | None = Field(default=None, alias="currentAmount")
    next_payment_date: str | None = Field(default=None, alias="nextPaymentDate")
    end_date: str | None = Field(default=None, alias="endDate")
