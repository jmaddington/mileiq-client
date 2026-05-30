"""Enumerations used across the MileIQ API."""

from __future__ import annotations

from enum import IntEnum


class DriveCategory(IntEnum):
    """Drive classification integer codes.

    VERIFIED 2026-05-30 against the live API: per-category drive counts matched the
    `drivesSummary.totals` exactly (category 1 -> personal=113, category 2 -> business=11,
    category 0 -> unclassified=1). Note 1 and 2 are the reverse of the naive guess.
    """

    UNCLASSIFIED = 0
    PERSONAL = 1
    BUSINESS = 2
