from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .analytics import summarize

def create_plots(entries, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = summarize(entries)
    for filename, key, title in [('01_status.png','status','URL status'),
                                 ('02_tags.png','tags','Top tags'),
                                 ('03_hosts.png','hosts','Top hosts'),
                                 ('04_dates.png','dates','Records by date')]:
        counter = summary[key]
        pairs = sorted(counter.items()) if key == 'dates' else counter.most_common(10)
        labels, values = zip(*pairs) if pairs else (['No data'], [0])
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.bar(range(len(labels)), values)
        ax.set_xticks(range(len(labels)), labels, rotation=45, ha='right')
        ax.set_title(title + ' (frequency is not risk severity)')
        ax.set_ylabel('Record count')
        fig.tight_layout()
        fig.savefig(out / filename, dpi=150)
        plt.close(fig)
