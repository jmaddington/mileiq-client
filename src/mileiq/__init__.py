"""Unofficial Python client for the MileIQ web API."""

from .client import MileIQClient
from .config import ClientConfig
from .enums import DriveCategory
from .exceptions import (
    APIError,
    AuthenticationError,
    MileIQError,
    TransportError,
)
from .models import (
    Drive,
    DriveSummary,
    DriveTotals,
    Location,
    Me,
    SubscriptionData,
)

__version__ = "0.1.0"

__all__ = [
    "MileIQClient",
    "ClientConfig",
    "DriveCategory",
    "MileIQError",
    "APIError",
    "AuthenticationError",
    "TransportError",
    "Drive",
    "DriveSummary",
    "DriveTotals",
    "Location",
    "Me",
    "SubscriptionData",
    "__version__",
]
