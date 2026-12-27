from datetime import date
from pathlib import Path

from load_data import load_file
from local_filtering import filter_records
from summarize import generate_local_report
from quality_check import (
    find_duplicated_url,
    find_malformed_urls,
    find_invalid_datetime,
)
from report import write_reports
from comparison import write_comparison


BASE_DIR = Path(__file__).resolve().parent

SNAPSHOT_1 = BASE_DIR / "Dataset.json"
SNAPSHOT_2 = BASE_DIR / "Dataset_2026-11-25.json"

OUTPUT_DIR = BASE_DIR / "output"


def ask_tag(records):
    all_tags = {
        str(tag).strip().lower()
        for record in records
        for tag in (record.tags or [])
        if str(tag).strip()
    }

    while True:
        user_tag = input(
            "Tag name (Enter to skip): "
        ).strip().lower()

        if not user_tag:
            return None

        if user_tag not in all_tags:
            print("Tag not found in snapshot.")
            continue

        return user_tag


def ask_status():
    while True:
        status = input(
            "Status [online/offline] (Enter to skip): "
        ).strip().lower()

        if not status:
            return None

        if status in ("online", "offline"):
            return status

        print("Only 'online' or 'offline' is accepted.")


def ask_hostname():
    hostname = input(
        "Hostname (Enter to skip): "
    ).strip().lower()

    return hostname or None


def ask_date(label):
    while True:
        value = input(
            f"{label} [YYYY-MM-DD] (Enter to skip): "
        ).strip()

        if not value:
            return None

        try:
            return date.fromisoformat(value)

        except ValueError:
            print("Invalid date. Please use YYYY-MM-DD.")


def print_summary(summary):
    print("\n======= SUMMARY =======")
    print(f"Total records: {summary['total']:,}")

    for key, pairs in summary.items():
        if key == "total":
            continue

        print(f"\n{key.replace('_', ' ').capitalize()}:")

        for name, count in pairs:
            # Defang host names so they are not clickable
            if key == "hostname_counts":
                name = str(name).replace(".", "[.]")

            print(f"  {name}: {count:,}")


def menu():
    try:
        records = load_file(SNAPSHOT_1)

    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError
    ) as error:
        print(f"Cannot load {SNAPSHOT_1.name}: {error}")
        return

    while True:
        print("\n======= MENU =======")
        print("1. Summarize")
        print("2. Filter")
        print("3. Check Quality")
        print("4. Generate Report")
        print("5. Compare Snapshots")
        print("6. Exit")

        choice = input("Type number command: ").strip()

        if choice == "1":
            print_summary(generate_local_report(records))

        elif choice == "2":
            tag = ask_tag(records)
            status = ask_status()
            hostname = ask_hostname()
            date_from = ask_date("From date")
            date_to = ask_date("To date")

            if date_from and date_to and date_from > date_to:
                print("From date must not be later than To date.")
                continue

            matches = filter_records(
                records,
                tag,
                status,
                hostname,
                date_from,
                date_to
            )

            print(f"Matched records: {len(matches):,}")

            for record in matches[:20]:
                # Defang so the URL is not clickable
                url = record.url.replace("http", "hxxp", 1).replace(".", "[.]")
                print(record.id, record.url_status, record.date, url)

            if len(matches) > 20:
                print(
                    f"... {len(matches) - 20:,} "
                    "additional records not displayed."
                )

        elif choice == "3":
            duplicated = find_duplicated_url(records)
            malformed = find_malformed_urls(records)
            invalid_dates = find_invalid_datetime(records)

            print("\n======= DATA QUALITY =======")
            print(f"Duplicate URL groups: {len(duplicated):,}")
            print(f"Malformed URLs:       {len(malformed):,}")
            print(f"Invalid timestamps:  {len(invalid_dates):,}")

        elif choice == "4":
            try:
                report_path = write_reports(
                    records,
                    OUTPUT_DIR / "report",
                    source_file=SNAPSHOT_1.name
                )

            except (OSError, ValueError, TypeError) as error:
                print(f"Failed to generate report: {error}")
                continue

            print("\n======= REPORT GENERATED =======")
            print(f"TXT: {report_path}")
            print(f"CSV: {report_path.parent / 'summary.csv'}")
            print(
                "Manual validation: "
                f"{report_path.parent / 'validation_30.csv'}"
            )

            print("\n" + report_path.read_text(encoding="utf-8"))

            # Plots are optional: a plotting error must not stop the menu
            try:
                from plots import create_plots

                create_plots(records, OUTPUT_DIR / "plots")
                print(f"Plots: {OUTPUT_DIR / 'plots'}")

            except (
                ImportError,
                OSError,
                ValueError,
                TypeError,
                KeyError,
                AttributeError
            ) as error:
                print(f"Plots not generated: {error}")

        elif choice == "5":
            try:
                second_records = load_file(SNAPSHOT_2)

            except (
                OSError,
                ValueError,
                TypeError,
                KeyError,
                AttributeError
            ) as error:
                print(f"Cannot load {SNAPSHOT_2.name}: {error}")
                continue

            try:
                comparison_path = write_comparison(
                    records,
                    second_records,
                    OUTPUT_DIR / "comparison",
                    file_a=SNAPSHOT_1.name,
                    file_b=SNAPSHOT_2.name
                )

            except (OSError, ValueError, TypeError) as error:
                print(f"Failed to generate comparison: {error}")
                continue

            print("\n======= COMPARISON GENERATED =======")
            print(f"TXT: {comparison_path}")
            print(
                f"CSV: {comparison_path.parent / 'comparison.csv'}"
            )

            print(
                "\n" + comparison_path.read_text(encoding="utf-8")
            )

        elif choice == "6":
            print("======= Exit =======")
            break

        else:
            print("Invalid command. Please choose 1-6.")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\n======= Exit =======")
