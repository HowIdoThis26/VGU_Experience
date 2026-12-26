import csv
import random
from pathlib import Path

import numpy as np

from summarize import count_frequency, most_frequent
from quality_check import (
    find_duplicated_url,
    find_malformed_urls,
    find_invalid_datetime,
)


def _clean(value):
    if value is None or not str(value).strip():
        return "unknown"

    return str(value).strip().lower()


def _csv_text(value):
    # Prevent CSV formula injection
    value = str(value)

    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value

    return value


def _display_text(value, width=35):
    value = str(value).replace(".", "[.]")
    value = value.replace("\n", " ").replace("\r", " ")

    if len(value) > width:
        return value[:width - 3] + "..."

    return value


def write_reports(
    records,
    output_dir,
    source_file="urlhaus_snapshot.json"
):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    total = len(records)

    summary = {
        "status": count_frequency(
            _clean(r.url_status) for r in records
        ),
        "tags": count_frequency(
            str(tag).strip().lower()
            for r in records
            for tag in (r.tags or [])
            if str(tag).strip()
        ),
        "hosts": count_frequency(
            _clean(r.hostname) for r in records
        ),
        "schemes": count_frequency(
            _clean(r.scheme) for r in records
        ),
        "dates": count_frequency(
            str(r.date) for r in records if r.date
        )
    }

    def percentage(count):
        return count / total * 100 if total else 0.0

    # ===== SUMMARY CSV =====

    with (out / "summary.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "category", "value", "count", "percentage"
        ])

        writer.writerow([
            "overview", "total", total,
            100 if total else 0
        ])

        for category, counts in summary.items():
            pairs = most_frequent(counts, None)
            values = np.array([c for _, c in pairs], dtype=float)
            percents = np.round(values / max(total, 1) * 100, 2)

            for (name, count), pct in zip(pairs, percents.tolist()):
                if category == "hosts":
                    name = name.replace(".", "[.]")

                writer.writerow([category, _csv_text(name), count, pct])

    # ===== DATA QUALITY =====

    duplicated = find_duplicated_url(records)
    malformed = find_malformed_urls(records)
    invalid_dates = find_invalid_datetime(records)

    observed_dates = [
        r.date for r in records if r.date
    ]

    # ===== SUMMARY TXT =====

    txt_path = out / "summary.txt"

    with txt_path.open("w", encoding="utf-8") as f:

        f.write("URLHAUS FREQUENCY REPORT: TAGS AND HOSTS\n")
        f.write("=" * 72 + "\n")

        f.write(f"Source file: {source_file}\n")
        f.write(f"Total records: {total:,}\n")

        f.write(
            f"First dateadded: "
            f"{min(observed_dates) if observed_dates else 'N/A'}\n"
        )

        f.write(
            f"Last dateadded:  "
            f"{max(observed_dates) if observed_dates else 'N/A'}\n\n"
        )

        f.write("IMPORTANT: FREQUENCY IS NOT RISK SEVERITY\n")
        f.write("-" * 72 + "\n")

        f.write(
            "These are frequencies in this file, "
            "not measures of danger.\n"
        )

        f.write(
            "A frequently observed host is not "
            "necessarily malicious.\n"
        )

        f.write("Low frequency does not imply safety.\n\n")

        for category, title in (
            ("tags", "TOP 15 TAGS"),
            ("hosts", "TOP 15 HOSTS")
        ):
            f.write(title + "\n")
            f.write("-" * 72 + "\n")

            f.write(
                f"{'Name':<35} "
                f"{'Count':>14} "
                f"{'% of records':>17}\n"
            )

            for name, count in most_frequent(
                summary[category], 15
            ):
                f.write(
                    f"{_display_text(name):<35} "
                    f"{count:>14,} "
                    f"{percentage(count):>16.1f}%\n"
                )

            f.write("\n")

        f.write("DATA QUALITY\n")
        f.write("-" * 72 + "\n")

        f.write(
            f"Duplicate URL groups: {len(duplicated):,}\n"
        )

        f.write(
            f"Malformed URLs:       {len(malformed):,}\n"
        )

        f.write(
            f"Invalid timestamps:  {len(invalid_dates):,}\n\n"
        )

        f.write("NOTES\n")
        f.write("-" * 72 + "\n")

        f.write(
            "- One record may contain multiple tags.\n"
        )

        f.write(
            "- Tag counts are occurrences; their "
            "percentages may sum above 100%.\n"
        )

        f.write(
            "- Date range is based on dateadded, "
            "not snapshot capture time.\n"
        )

        f.write(
            "- validation_30.csv contains up to 30 randomly "
            "sampled records (seed 13) for manual review.\n"
        )

        f.write("- No live URLs were accessed.\n")

    # ===== VALIDATION CSV =====

    validation_path = out / "validation_30.csv"

    # Never overwrite manual review work
    if not validation_path.exists():
        sample = random.Random(13).sample(records, min(30, total))

        with validation_path.open(
            "w", newline="", encoding="utf-8-sig"
        ) as f:

            writer = csv.writer(f)

            writer.writerow([
                "id", "url_defanged", "status", "tags", "dateadded",
                "url_ok", "status_ok", "tags_ok", "date_ok",
                "notes", "reviewer", "review_date"
            ])

            for r in sample:
                url = r.url.replace("http", "hxxp", 1).replace(".", "[.]")

                writer.writerow([
                    _csv_text(r.id),
                    _csv_text(url),
                    _csv_text(r.url_status),
                    _csv_text(";".join(r.tags or [])),
                    r.dateadded,
                    "", "", "", "", "", "", ""
                ])

    return txt_path
