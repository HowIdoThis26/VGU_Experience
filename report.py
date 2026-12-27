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


def _defang(url):
    # Make a URL impossible to click by accident
    return str(url).replace("http", "hxxp", 1).replace(".", "[.]")


def _display_text(value, width=35):
    value = str(value).replace(".", "[.]")
    value = value.replace("\n", " ").replace("\r", " ")

    if len(value) > width:
        return value[:width - 3] + "..."

    return value


class FeedReport:
    """Report of one URLhaus snapshot: counts, data quality, output files."""

    def __init__(self, records, source_file):
        self.records = records
        self.source_file = source_file
        self.total = len(records)

        # Frequency counts
        self.summary = {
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

        # Data quality results
        self.duplicated = find_duplicated_url(records)
        self.malformed = find_malformed_urls(records)
        self.invalid_dates = find_invalid_datetime(records)

    def percentage(self, count):
        return count / self.total * 100 if self.total else 0.0

    def write_summary_csv(self, path):
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["category", "value", "count", "percentage"])
            writer.writerow([
                "overview", "total", self.total,
                100 if self.total else 0
            ])

            for category, counts in self.summary.items():
                pairs = most_frequent(counts, None)
                values = np.array([c for _, c in pairs], dtype=float)
                percents = np.round(values / max(self.total, 1) * 100, 2)

                for (name, count), pct in zip(pairs, percents.tolist()):
                    if category == "hosts":
                        name = name.replace(".", "[.]")

                    writer.writerow([category, _csv_text(name), count, pct])

    def write_summary_txt(self, path):
        dates = [r.date for r in self.records if r.date]

        with path.open("w", encoding="utf-8") as f:
            f.write("URLHAUS FREQUENCY REPORT: TAGS AND HOSTS\n")
            f.write("=" * 72 + "\n")
            f.write(f"Source file: {self.source_file}\n")
            f.write(f"Total records: {self.total:,}\n")
            f.write(f"First dateadded: {min(dates) if dates else 'N/A'}\n")
            f.write(f"Last dateadded:  {max(dates) if dates else 'N/A'}\n\n")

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
                    f"{'Name':<35} {'Count':>14} {'% of records':>17}\n"
                )

                for name, count in most_frequent(self.summary[category], 15):
                    f.write(
                        f"{_display_text(name):<35} "
                        f"{count:>14,} "
                        f"{self.percentage(count):>16.1f}%\n"
                    )

                f.write("\n")

            self._write_quality(f)

            f.write("NOTES\n")
            f.write("-" * 72 + "\n")
            f.write("- One record may contain multiple tags.\n")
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

    def _write_quality(self, f):
        # Each check states its rule, its count and up to 5 examples
        f.write("DATA QUALITY\n")
        f.write("-" * 72 + "\n")

        f.write(f"Duplicate URL groups: {len(self.duplicated):,}\n")
        f.write("  Rule: the same URL appears in more than one record.\n")

        for url, ids in list(self.duplicated.items())[:5]:
            f.write(f"  - {_defang(url)} (ids: {', '.join(ids)})\n")

        f.write(f"Malformed URLs: {len(self.malformed):,}\n")
        f.write(
            "  Rule: bad scheme, missing hostname, "
            "invalid port or whitespace.\n"
        )

        for item in self.malformed[:5]:
            f.write(
                f"  - id {item['id']}: {'; '.join(item['errors'])}\n"
            )

        f.write(f"Invalid timestamps: {len(self.invalid_dates):,}\n")
        f.write("  Rule: dateadded is missing, unreadable or in the future.\n")

        for item in self.invalid_dates[:5]:
            f.write(
                f"  - id {item['id']}: {'; '.join(item['error'])}\n"
            )

        f.write("\n")

    def write_validation(self, path):
        # Never overwrite manual review work
        if path.exists():
            return

        sample = random.Random(13).sample(self.records, min(30, self.total))

        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                "id", "url_defanged", "status", "tags", "dateadded",
                "url_ok", "status_ok", "tags_ok", "date_ok",
                "notes", "reviewer", "review_date"
            ])

            for r in sample:
                writer.writerow([
                    _csv_text(r.id),
                    _csv_text(_defang(r.url)),
                    _csv_text(r.url_status),
                    _csv_text(";".join(r.tags or [])),
                    r.dateadded,
                    "", "", "", "", "", "", ""
                ])


def write_reports(
    records,
    output_dir,
    source_file="urlhaus_snapshot.json"
):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    report = FeedReport(records, source_file)

    report.write_summary_csv(out / "summary.csv")
    report.write_summary_txt(out / "summary.txt")
    report.write_validation(out / "validation_30.csv")

    return out / "summary.txt"
