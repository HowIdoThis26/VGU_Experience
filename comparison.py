
import csv
from pathlib import Path
from summarize import count_frequency, most_frequent


def compare(a, b):
    ids_a = {str(r.id) for r in a}
    ids_b = {str(r.id) for r in b}

    def statistics(records):
        return {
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
            )
        }

    return {
        'a_count': len(a),
        'b_count': len(b),
        'only_a': len(ids_a - ids_b),
        'only_b': len(ids_b - ids_a),
        'common': len(ids_a & ids_b),
        'a': statistics(a),
        'b': statistics(b),
        'a_start': min(
            (r.date for r in a if r.date), default=None
        ),
        'a_end': max(
            (r.date for r in a if r.date), default=None
        ),
        'b_start': min(
            (r.date for r in b if r.date), default=None
        ),
        'b_end': max(
            (r.date for r in b if r.date), default=None
        )
    }


def write_comparison(a, b, output_dir,
                     file_a='Snapshot 1',
                     file_b='Snapshot 2'):

    r = compare(a, b)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    top = {}

    for category in ('tags', 'hosts'):
        counts_a = r['a'][category]
        counts_b = r['b'][category]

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

    def percentage(count, total):
        return count / total * 100 if total else 0

    # COMPARISON TXT
    with (out / 'comparison.txt').open(
        'w', encoding='utf-8'
    ) as f:
        f.write('URLHAUS SNAPSHOT COMPARISON\n')
        f.write('=' * 75 + '\n\n')

        for title, key, filename in (
            ('SNAPSHOT 1', 'a', file_a),
            ('SNAPSHOT 2', 'b', file_b)
        ):
            f.write(f'{title}\n')
            f.write(f'File: {filename}\n')
            f.write(f"Total records: {r[key + '_count']:,}\n")
            f.write(f"From: {r[key + '_start']}\n")
            f.write(f"To:   {r[key + '_end']}\n\n")

        f.write('1. RECORD COMPARISON\n')
        f.write('-' * 75 + '\n')
        f.write(f"Only in snapshot 1: {r['only_a']:,}\n")
        f.write(f"Only in snapshot 2: {r['only_b']:,}\n")
        f.write(f"In both snapshots: {r['common']:,}\n")
        f.write(
            f"Total difference: "
            f"{r['b_count'] - r['a_count']:+,}\n\n"
        )

        f.write('2. STATUS COMPARISON\n')
        f.write('-' * 75 + '\n')
        f.write(
            f"{'Status':<15} {'Snapshot 1':>22} {'Snapshot 2':>22}\n"
        )

        statuses = sorted(
            set(r['a']['status']) | set(r['b']['status'])
        )

        for status in statuses:
            x = r['a']['status'].get(status, 0)
            y = r['b']['status'].get(status, 0)

            left = f"{x:,} ({percentage(x, r['a_count']):.1f}%)"
            right = f"{y:,} ({percentage(y, r['b_count']):.1f}%)"

            f.write(
                f"{str(status):<15} "
                f"{left:>22} {right:>22}\n"
            )

        for category, number in (
            ('tags', 3),
            ('hosts', 4)
        ):
            f.write(
                f'\n{number}. TOP {category.upper()} '
                '(TOP 5 FROM EACH SNAPSHOT)\n'
            )
            f.write('-' * 75 + '\n')
            f.write(
                f"{'Name':<35} "
                f"{'Snapshot 1':>18} {'Snapshot 2':>18}\n"
            )

            for name in top[category]:
                x = r['a'][category].get(name, 0)
                y = r['b'][category].get(name, 0)

                safe_name = str(name).replace('.', '[.]')
                left = f"{x:,} ({percentage(x, r['a_count']):.1f}%)"
                right = f"{y:,} ({percentage(y, r['b_count']):.1f}%)"

                f.write(
                    f"{safe_name:<35} "
                    f"{left:>18} {right:>18}\n"
                )

        f.write('\n5. NOTES\n')
        f.write('-' * 75 + '\n')
        f.write(
            '- Snapshots should be archived several days apart.\n'
            '- Missing records may have aged out of the feed.\n'
            '- Frequency changes do not indicate risk changes.\n'
            '- Two snapshots do not establish a long-term trend.\n'
            '- No live URLs were accessed.\n'
        )

    # COMPARISON CSV
    with (out / 'comparison.csv').open(
        'w', newline='', encoding='utf-8-sig'
    ) as f:
        writer = csv.writer(f)
        writer.writerow([
            'category', 'name',
            'snapshot_1_count', 'snapshot_1_percentage',
            'snapshot_2_count', 'snapshot_2_percentage',
            'difference'
        ])

        writer.writerow([
            'records', 'total',
            r['a_count'], 100,
            r['b_count'], 100,
            r['b_count'] - r['a_count']
        ])

        for key in ('only_a', 'only_b', 'common'):
            writer.writerow([
                'records', key, r[key], '', '', '', ''
            ])

        for category in ('status', 'tags', 'hosts'):
            if category == 'status':
                names = statuses
            else:
                names = top[category]

            for name in names:
                x = r['a'][category].get(name, 0)
                y = r['b'][category].get(name, 0)

                writer.writerow([
                    category, name,
                    x, round(percentage(x, r['a_count']), 2),
                    y, round(percentage(y, r['b_count']), 2),
                    y - x
                ])

    return out / 'comparison.txt'
