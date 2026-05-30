"""Export the current month's drives to CSV. Run: python examples/export_month.py

Reads credentials from the environment or a local .env (MILEIQ_USERNAME / MILEIQ_PASSWORD).
"""

import csv
import sys
from datetime import datetime, timezone

from mileiq import MileIQClient
from mileiq.exceptions import AuthenticationError


def main() -> int:
    now = datetime.now(timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    try:
        client = MileIQClient.from_env()
    except AuthenticationError as exc:
        print(exc, file=sys.stderr)
        return 1
    with client as miq:
        writer = csv.writer(sys.stdout)
        writer.writerow(["id", "start", "end", "miles", "value", "category"])
        for d in miq.iter_drives(start, now):
            cat = d.purpose.category if d.purpose else None
            writer.writerow([d.id, d.start_date, d.end_date, d.google_distance, d.value, cat])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
