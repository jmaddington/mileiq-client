"""Manual live verification. Requires MILEIQ_USERNAME / MILEIQ_PASSWORD (env or .env).

Confirms: (1) DriveCategory integer mapping, (2) the iso-Z date format the API expects.
Prints findings; makes NO write calls.
"""

from datetime import datetime, timezone

from mileiq import MileIQClient


def main() -> None:
    miq = MileIQClient.from_env()
    start = datetime(datetime.now().year, 1, 1, tzinfo=timezone.utc)
    end = datetime.now(timezone.utc)
    drives = miq.get_drives(start, end, limit=20)
    print(f"fetched {len(drives)} drives")
    seen = {}
    for d in drives:
        if d.purpose and d.purpose.category is not None:
            seen.setdefault(int(d.purpose.category), (d.notes, d.value))
    print("category int -> (notes, value) sample:", seen)
    print("Cross-check against the MileIQ dashboard UI: which int is business vs personal?")


if __name__ == "__main__":
    main()
