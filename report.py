
import csv
from pathlib import Path
from summarize import count_frequency, most_frequent
from quality_check import (
    find_duplicated_url,
    find_malformed_urls,
    find_invalid_datetime
)


def write_reports(records, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    total = len(records)

    summary = {
        'status': count_frequency(
            r.url_status for r in records
        ),
        'tags': count_frequency(
            str(tag).strip().lower()
            for r in records
            for tag in (r.tags or [])
            if str(tag).strip()
        ),
        'hosts': count_frequency(
            r.hostname.lower() for r in records
        ),
        'schemes': count_frequency(
            r.scheme.lower() for r in records
        ),
        'dates': count_frequency(
            str(r.date) for r in records if r.date
        )
    }

    def percentage(count):
        return count / total * 100 if total else 0

    # SUMMARY CSV
    with (out / 'summary.csv').open(
        'w', newline='', encoding='utf-8-sig'
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            'category', 'value', 'count', 'percentage'
        ])
        writer.writerow([
            'overview', 'total', total, 100 if total else 0
        ])

        for category, counts in summary.items():
            for name, count in most_frequent(counts, None):
                writer.writerow([
                    category, name, count, round(percentage(count), 2)
                ])

    # SUMMARY TXT
    with (out / 'summary.txt').open(
        'w', encoding='utf-8'
    ) as f:
        f.write('URLHAUS FREQUENCY REPORT: TAGS AND HOSTS\n')
        f.write('=' * 65 + '\n')
        f.write(f'Total records: {total:,}\n\n')

        f.write('IMPORTANT: FREQUENCY IS NOT RISK SEVERITY\n')
        f.write('=' * 65 + '\n')
        f.write(
            'The counts below describe how often tags and hosts\n'
            'appear in this dataset, not how dangerous they are.\n\n'
            'High frequency does not necessarily mean greater risk.\n'
            'Low frequency does not imply safety.\n'
            'A frequently appearing host is not necessarily malicious.\n\n'
        )

        for category, title in (
            ('tags', 'TOP 15 TAGS'),
            ('hosts', 'TOP 15 HOSTS')
        ):
            f.write(title + '\n')
            f.write('-' * 65 + '\n')
            f.write(
                f"{'Name':<35} {'Count':>12} {'Percentage':>12}\n"
            )

            for name, count in most_frequent(
                summary[category], 15
            ):
                safe_name = str(name).replace('.', '[.]')
                f.write(
                    f'{safe_name:<35} '
                    f'{count:>12,} '
                    f'{percentage(count):>11.1f}%\n'
                )

            f.write('\n')

        f.write('NOTES\n')
        f.write('-' * 65 + '\n')
        f.write(
            '- One URL may contain multiple tags.\n'
            '- Tag percentages may exceed 100% in total.\n'
            '- This report represents one feed snapshot.\n'
            '- Counts do not measure actual risk severity.\n'
            '- No live URLs were accessed.\n\n'
        )

        f.write('DATA QUALITY\n')
        f.write('-' * 65 + '\n')

        duplicated = find_duplicated_url(records)
        malformed = find_malformed_urls(records)
        invalid_dates = find_invalid_datetime(records)

        f.write(f'Duplicate URL groups: {len(duplicated)}\n')
        f.write(f'Malformed URLs: {len(malformed)}\n')
        f.write(f'Invalid timestamps: {len(invalid_dates)}\n')

    # VALIDATION CSV
    with (out / 'validation_30.csv').open(
        'w', newline='', encoding='utf-8-sig'
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            'id', 'raw_url_checked', 'raw_status_checked',
            'raw_tags_checked', 'raw_date_checked',
            'notes', 'reviewer', 'review_date'
        ])

        for r in records[:30]:
            writer.writerow([
                r.id, '', '', '', '', '', '', ''
            ])

    return out / 'summary.txt'
