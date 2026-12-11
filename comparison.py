
from pathlib import Path
from .analytics import summarize


def compare(a, b):
    sa, sb = summarize(a), summarize(b)

    ids_a = {str(e.id) for e in a}
    ids_b = {str(e.id) for e in b}

    return {
        'a_count': sa['total'],
        'b_count': sb['total'],
        'only_a': len(ids_a - ids_b),
        'only_b': len(ids_b - ids_a),
        'common': len(ids_a & ids_b),
        'a_status': sa['status'],
        'b_status': sb['status'],
        'a_tags': sa['tags'],
        'b_tags': sb['tags'],
        'a_hosts': sa['hosts'],
        'b_hosts': sb['hosts'],
        'a_start': min((e.date_added for e in a if e.date_added), default=None),
        'a_end': max((e.date_added for e in a if e.date_added), default=None),
        'b_start': min((e.date_added for e in b if e.date_added), default=None),
        'b_end': max((e.date_added for e in b if e.date_added), default=None)
    }


def write_comparison(a, b, output_dir,
                     file_a='Snapshot 1',
                     file_b='Snapshot 2'):

    r = compare(a, b)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    with (out / 'comparison.txt').open('w', encoding='utf-8') as f:
        f.write('URLHAUS SNAPSHOT COMPARISON\n')
        f.write('=' * 65 + '\n\n')

        for name, prefix, filename in (
            ('SNAPSHOT 1', 'a', file_a),
            ('SNAPSHOT 2', 'b', file_b)
        ):
            f.write(f'{name}\n')
            f.write(f'File: {filename}\n')
            f.write(f"Total records: {r[prefix + '_count']:,}\n")
            f.write(f"From: {r[prefix + '_start']}\n")
            f.write(f"To:   {r[prefix + '_end']}\n\n")

        f.write('1. RECORD COMPARISON\n')
        f.write('-' * 65 + '\n')
        f.write(f"Only in snapshot 1: {r['only_a']:,}\n")
        f.write(f"Only in snapshot 2: {r['only_b']:,}\n")
        f.write(f"In both snapshots: {r['common']:,}\n")
        f.write(f"Total difference: {r['b_count'] - r['a_count']:+,}\n\n")

        f.write('2. STATUS COMPARISON\n')
        f.write('-' * 65 + '\n')
        f.write(f"{'Status':<20} {'Snapshot 1':>15} {'Snapshot 2':>15}\n")

        for status in sorted(set(r['a_status']) | set(r['b_status'])):
            f.write(
                f"{status:<20} "
                f"{r['a_status'][status]:>15,} "
                f"{r['b_status'][status]:>15,}\n"
            )

        for category, title in (
            ('tags', '3. TOP 5 TAGS'),
            ('hosts', '4. TOP 5 HOSTS')
        ):
            f.write(f'\n{title}\n')
            f.write('-' * 65 + '\n')
            f.write(f"{'Name':<35} {'Snapshot 1':>12} {'Snapshot 2':>12}\n")

            top_a = r['a_' + category].most_common(5)
            top_b = r['b_' + category].most_common(5)

            names = list(dict.fromkeys(
                [name for name, _ in top_a + top_b]
            ))

            for name in names:
                safe_name = str(name).replace('.', '[.]')
                f.write(
                    f"{safe_name:<35} "
                    f"{r['a_' + category][name]:>12,} "
                    f"{r['b_' + category][name]:>12,}\n"
                )

        f.write('\n5. NOTES\n')
        f.write('-' * 65 + '\n')
        f.write(
            '- Snapshots represent two separately archived feed files.\n'
            '- Missing records may have aged out of the feed.\n'
            '- Changes in frequency do not indicate changes in risk severity.\n'
            '- Two snapshots do not establish a long-term trend.\n'
            '- No live URLs were accessed during this analysis.\n'
        )

    return out / 'comparison.txt'
