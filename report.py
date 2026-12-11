
import csv
from pathlib import Path
from .analytics import summarize
from .quality import check_quality


def write_reports(entries, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    s, q = summarize(entries), check_quality(entries)
    total = s['total']

    with (out / 'summary.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['category', 'value', 'count'])
        writer.writerow(['overview', 'total', total])

        for category in ('status', 'tags', 'hosts', 'schemes', 'dates'):
            for value, count in s[category].most_common():
                writer.writerow([category, value, count])

    with (out / 'summary.txt').open('w', encoding='utf-8') as f:
        f.write('URLHAUS FREQUENCY REPORT: TAGS AND HOSTS\n')
        f.write('=' * 65 + '\n')
        f.write(f'Total records: {total:,}\n')
        f.write(f"Mean URL length: {s['mean_url_length']:.2f}\n\n")

        f.write('IMPORTANT: FREQUENCY IS NOT RISK SEVERITY\n')
        f.write('=' * 65 + '\n')
        f.write(
            'The counts below show how often tags and hosts appear in\n'
            'this dataset, not how dangerous they are.\n\n'
            'A higher frequency does not necessarily indicate greater\n'
            'risk severity, and a lower frequency does not imply safety.\n'
            'A hosting platform appearing frequently is not necessarily\n'
            'malicious itself.\n\n'
        )

        for category, title in (
            ('tags', 'TOP 15 TAGS'),
            ('hosts', 'TOP 15 HOSTS')
        ):
            f.write(title + '\n')
            f.write('-' * 65 + '\n')
            f.write(f"{'Name':<35} {'Count':>12} {'Percentage':>12}\n")

            for name, count in s[category].most_common(15):
                percentage = count / total * 100 if total else 0
                safe_name = str(name).replace('.', '[.]')
                f.write(
                    f'{safe_name:<35} {count:>12,} {percentage:>11.1f}%\n'
                )

            f.write('\n')

        f.write('NOTES\n')
        f.write('-' * 65 + '\n')
        f.write(
            '- One URL may contain multiple tags, so tag percentages\n'
            '  may add up to more than 100%.\n'
            '- This report represents one snapshot of the dataset.\n'
            '- Counts do not measure actual risk severity.\n'
            '- No live URLs were accessed during this analysis.\n\n'
        )

        f.write('DATA QUALITY\n')
        f.write('-' * 65 + '\n')
        for key, values in q.items():
            f.write(f'{key}: {len(values)}; record IDs: {values[:30]}\n')

    with (out / 'validation_30.csv').open(
        'w', newline='', encoding='utf-8'
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            'id', 'raw_url_checked', 'raw_status_checked',
            'raw_tags_checked', 'raw_date_checked',
            'notes', 'reviewer', 'review_date'
        ])

        for e in entries[:30]:
            writer.writerow([e.id, '', '', '', '', '', '', ''])
