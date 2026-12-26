import csv
from pathlib import Path

import numpy as np

from summarize import count_frequency, most_frequent


def _clean(value):
    if value is None or not str(value).strip():
        return "unknown"

    return str(value).strip().lower()


def _csv_text(value):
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


def compare(a, b):
    # Unique IDs
    ids_a = {str(r.id) for r in a}
    ids_b = {str(r.id) for r in b}

    # Unique ID + URL pairs
    entries_a = {
        (str(r.id), str(r.url)) for r in a
    }

    entries_b = {
        (str(r.id), str(r.url)) for r in b
    }

    def statistics(records):
        return {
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
            )
        }

    dates_a = [r.date for r in a if r.date]
    dates_b = [r.date for r in b if r.date]

    return {
        "a_count": len(a),
        "b_count": len(b),

        "a_unique_ids": len(ids_a),
        "b_unique_ids": len(ids_b),

        "a_unique_entries": len(entries_a),
        "b_unique_entries": len(entries_b),

        "entry_only_a": len(entries_a - entries_b),
        "entry_only_b": len(entries_b - entries_a),
        "entry_common": len(entries_a & entries_b),

        "only_a": len(ids_a - ids_b),
        "only_b": len(ids_b - ids_a),
        "common": len(ids_a & ids_b),

        "a": statistics(a),
        "b": statistics(b),

        "a_start": min(dates_a) if dates_a else None,
        "a_end": max(dates_a) if dates_a else None,

        "b_start": min(dates_b) if dates_b else None,
        "b_end": max(dates_b) if dates_b else None
    }


def write_comparison(
    a,
    b,
    output_dir,
    file_a="urlhaus_snapshot.json",
    file_b="urlhaus_snapshot2.json"
):

    result = compare(a, b)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    def percentage(count, total):
        return count / total * 100 if total else 0.0

    # ===== TOP TAGS AND HOSTS =====

    top = {}

    for category in ("tags", "hosts"):
        counts_a = result["a"][category]
        counts_b = result["b"][category]

        names = {
            name for name, _ in most_frequent(counts_a, 5)
        } | {
            name for name, _ in most_frequent(counts_b, 5)
        }

        top[category] = sorted(
            names,
            key=lambda name: (
                -(counts_a.get(name, 0) + counts_b.get(name, 0)),
                str(name)
            )
        )

    statuses = sorted(
        set(result["a"]["status"]) |
        set(result["b"]["status"])
    )

    # ===== COMPARISON TXT =====

    txt_path = out / "comparison.txt"

    with txt_path.open("w", encoding="utf-8") as f:

        f.write("URLHAUS SNAPSHOT COMPARISON\n")
        f.write("=" * 78 + "\n\n")

        for title, key, filename in (
            ("SNAPSHOT 1", "a", file_a),
            ("SNAPSHOT 2", "b", file_b)
        ):
            f.write(f"{title}\n")
            f.write(f"File: {filename}\n")

            f.write(
                f"Total records: {result[key + '_count']:,}\n"
            )

            f.write(
                f"Unique IDs:     "
                f"{result[key + '_unique_ids']:,}\n"
            )

            f.write(
                f"Unique ID+URL pairs: "
                f"{result[key + '_unique_entries']:,}\n"
            )

            f.write(
                f"First dateadded: "
                f"{result[key + '_start'] or 'N/A'}\n"
            )

            f.write(
                f"Last dateadded:  "
                f"{result[key + '_end'] or 'N/A'}\n\n"
            )

        f.write(
            "1. RECORD COMPARISON (DISTINCT ID + URL PAIRS)\n"
        )

        f.write("-" * 78 + "\n")

        f.write(
            f"Only in snapshot 1: {result['entry_only_a']:,}\n"
        )

        f.write(
            f"Only in snapshot 2: {result['entry_only_b']:,}\n"
        )

        f.write(
            f"In both snapshots:  {result['entry_common']:,}\n"
        )

        f.write("\nDISTINCT ID OVERLAP\n")

        f.write(
            f"Only in snapshot 1: {result['only_a']:,}\n"
        )

        f.write(
            f"Only in snapshot 2: {result['only_b']:,}\n"
        )

        f.write(
            f"In both snapshots:  {result['common']:,}\n"
        )

        f.write(
            f"Difference in row counts (2 - 1): "
            f"{result['b_count'] - result['a_count']:+,}\n\n"
        )

        # ===== STATUS COMPARISON =====

        f.write("2. STATUS COMPARISON\n")
        f.write("-" * 78 + "\n")

        f.write(
            f"{'Status':<15} "
            f"{'Snapshot 1':>23} "
            f"{'Snapshot 2':>23}\n"
        )

        for status in statuses:
            x = result["a"]["status"].get(status, 0)
            y = result["b"]["status"].get(status, 0)

            left = (
                f"{x:,} "
                f"({percentage(x, result['a_count']):.1f}%)"
            )

            right = (
                f"{y:,} "
                f"({percentage(y, result['b_count']):.1f}%)"
            )

            f.write(
                f"{status:<15} "
                f"{left:>23} "
                f"{right:>23}\n"
            )

        # ===== TAGS AND HOSTS COMPARISON =====

        for category, number in (
            ("tags", 3),
            ("hosts", 4)
        ):
            f.write(
                f"\n{number}. TOP {category.upper()} "
                "(TOP 5 FROM EACH SNAPSHOT)\n"
            )

            f.write("-" * 78 + "\n")

            f.write(
                f"{'Name':<35} "
                f"{'Snapshot 1':>20} "
                f"{'Snapshot 2':>20}\n"
            )

            for name in top[category]:
                x = result["a"][category].get(name, 0)
                y = result["b"][category].get(name, 0)

                left = (
                    f"{x:,} "
                    f"({percentage(x, result['a_count']):.1f}%)"
                )

                right = (
                    f"{y:,} "
                    f"({percentage(y, result['b_count']):.1f}%)"
                )

                f.write(
                    f"{_display_text(name):<35} "
                    f"{left:>20} "
                    f"{right:>20}\n"
                )

        # ===== NOTES =====

        f.write("\n5. NOTES\n")
        f.write("-" * 78 + "\n")

        f.write(
            "- Entry overlap uses (ID, URL) pairs; "
            "ID overlap is reported separately.\n"
        )

        f.write(
            "- Overlap uses distinct values and may "
            "differ from total row counts.\n"
        )

        f.write(
            "- Frequencies are aggregated independently "
            "for each snapshot.\n"
        )

        f.write(
            "- Tag counts may exceed record counts "
            "because records can have multiple tags.\n"
        )

        f.write(
            "- First/last dates use dateadded, "
            "not snapshot capture time.\n"
        )

        f.write(
            "- Two snapshots alone do not establish "
            "a long-term trend.\n"
        )

        f.write(
            "- Frequency changes are not evidence "
            "of a change in risk severity.\n"
        )

        f.write("- No live URLs were accessed.\n")

    # ===== COMPARISON CSV =====

    with (out / "comparison.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "category",
            "name",
            "snapshot_1_count",
            "snapshot_1_percentage",
            "snapshot_2_count",
            "snapshot_2_percentage",
            "difference",
            "difference_pct_points"
        ])

        writer.writerow([
            "records",
            "total",
            result["a_count"],
            100 if result["a_count"] else 0,
            result["b_count"],
            100 if result["b_count"] else 0,
            result["b_count"] - result["a_count"],
            ""
        ])

        writer.writerow([
            "records",
            "unique_ids",
            result["a_unique_ids"],
            "",
            result["b_unique_ids"],
            "",
            result["b_unique_ids"] - result["a_unique_ids"],
            ""
        ])

        writer.writerow([
            "records",
            "unique_id_url_pairs",
            result["a_unique_entries"],
            "",
            result["b_unique_entries"],
            "",
            result["b_unique_entries"] - result["a_unique_entries"],
            ""
        ])

        for key in (
            "entry_only_a",
            "entry_only_b",
            "entry_common"
        ):
            writer.writerow([
                "entry_overlap", key,
                result[key], "", "", "", "", ""
            ])

        for key in ("only_a", "only_b", "common"):
            writer.writerow([
                "id_overlap", key,
                result[key], "", "", "", "", ""
            ])

        for category in ("status", "tags", "hosts"):
            names = statuses if category == "status" else top[category]

            x = np.array([result["a"][category].get(n, 0) for n in names])
            y = np.array([result["b"][category].get(n, 0) for n in names])
            px = x / max(result["a_count"], 1) * 100
            py = y / max(result["b_count"], 1) * 100

            for name, a_n, a_p, b_n, b_p in zip(
                names, x.tolist(), px.tolist(), y.tolist(), py.tolist()
            ):
                if category == "hosts":
                    name = name.replace(".", "[.]")

                writer.writerow([
                    category,
                    _csv_text(name),
                    a_n, round(a_p, 2),
                    b_n, round(b_p, 2),
                    b_n - a_n, round(b_p - a_p, 2)
                ])

    return txt_path
