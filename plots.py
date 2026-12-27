from collections import Counter
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")  # save images only, no window
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from comparison import compare
from load_data import load_file

SNAPSHOT_2 = Path(__file__).resolve().parent / "Dataset_2026-11-25.json"
GITHUB_HOSTS = {"github.com", "raw.githubusercontent.com"}


def show(name): #khoi nhan nham vo tinh mo link
    return str(name).replace(".", "[.]")


def count_per_day(records):
    counts = Counter(r.date for r in records if r.date)
    return dict(sorted(counts.items()))


def create_plots(records, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    total = len(records)

    # plot1
    # per day for a long export, per hour if the file only covers 1-2 days
    by_day = len({e.date for e in records if e.date}) > 2
    unit = "day" if by_day else "hour"
    per_time = Counter(
        e.dateadded[:10] if by_day else e.dateadded[5:13]
        for e in records if e.date
    )
    times = sorted(per_time)
    counts = [per_time[t] for t in times]
    average = mean(counts)
    middle = median(counts)

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(times, counts, marker="o", label=f"URLs added per {unit}")
    ax.plot([times[-1]], [counts[-1]], marker="o", markersize=11,
            markerfacecolor="white", markeredgecolor="red",
            label=f"last {unit}")

    ax.axhline(average, linestyle="--", color="orange", label=f"mean: {average:,.0f} per {unit}")
    ax.axhline(middle, linestyle=":", color="green", label=f"median: {middle:,.0f} per {unit}")

    if by_day:
        ax.set_xticks(times[::2])
    ax.set_title(f"URLs added per {unit} (UTC), snapshot 1")
    ax.set_xlabel("Day (UTC)" if by_day else "Month-day and hour (UTC)")
    ax.set_ylabel("URLs added")
    ax.grid(axis="y", alpha=0.7)
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out / "plot1_urls_over_time.png", dpi=150)
    plt.close(fig)

    # plot2
    top = Counter(
        str(tag).strip().lower() for e in records for tag in (e.tags or [])
    ).most_common(10)
    names = [name for name, n in top]
    numbers = [n for name, n in top]

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.barh(names, numbers)
    ax.invert_yaxis()

    ax.set_xlim(0, max(numbers) * 1.25)
    ax.set_title(f"Top 10 tags (share of all {total:,} entries)")
    ax.set_xlabel("Entries carrying the tag\n"
                  "One entry can carry several tags, so the shares add up to more than 100%.\n"
                  "Frequency in the feed is not the same as risk severity.") # AI-used here to clarify the xlabel text
    ax.grid(axis="x", alpha=0.7)

    for i, n in enumerate(numbers): #count and share%(remember this plss)
        ax.text(n, i, f"  {n:,}  ({n / total * 100:.1f}%)", va="center")

    fig.tight_layout()
    fig.savefig(out / "plot2_top_tags.png", dpi=150)
    plt.close(fig)

    # plot3
    pairs = Counter((e.hostname in GITHUB_HOSTS, e.url_status) for e in records)

    online = [pairs[(True, "online")], pairs[(False, "online")]]
    offline = [pairs[(True, "offline")], pairs[(False, "offline")]]
    groups = ["GitHub hosts", "All other hosts"]

    fig, ax = plt.subplots(figsize=(9.5, 6))
    ax.bar([0 - 0.2, 1 - 0.2], online, width=0.4, color="blue", label="online")
    ax.bar([0 + 0.2, 1 + 0.2], offline, width=0.4, color="orange", label="offline")

    for i in range(2):# i = 0 (GitHub), i = 1 (others)
        group_total = online[i] + offline[i]
        if not group_total:
            continue
        ax.text(i - 0.2, online[i], f"{online[i]:,}\n{online[i] / group_total * 100:.1f}%",
                ha="center", va="bottom")
        ax.text(i + 0.2, offline[i], f"{offline[i]:,}\n{offline[i] / group_total * 100:.1f}%",
                ha="center", va="bottom")

    ax.set_xticks([0, 1])
    ax.set_xticklabels(groups)
    ax.set_ylim(0, max(online + offline) * 1.2)
    ax.set_ylabel("Entries")
    ax.set_title("Online vs offline: GitHub-hosted URLs compared with all other hosts")
    ax.set_xlabel("Percentages are shares inside each group. Status is URLhaus's label when the "
                  "file was generated.\nFrequency in the feed is not the same as risk severity.")
    ax.legend(title="Status")
    ax.grid(axis="y", alpha=0.7)
    fig.tight_layout()
    fig.savefig(out / "plot3_status_by_host_group.png", dpi=150)
    plt.close(fig)

    #plot4
    top_hosts = Counter(e.hostname for e in records).most_common(10)
    names = [show(h) for h, n in top_hosts]
    numbers = [n for h, n in top_hosts]

    colors = ["blue" if h in GITHUB_HOSTS else "lightgray" for h, n in top_hosts]

    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.barh(names, numbers, color=colors, log=True)
    ax.invert_yaxis()
    for i, n in enumerate(numbers):
        ax.text(n * 1.1, i, f"{n:,}  ({n / total * 100:.1f}%)", va="center")

    ticks = [10 ** i for i in range(7) if 10 ** i <= max(numbers) * 8]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:,}" for t in ticks])
    ax.set_xlim(1, max(numbers) * 8)
    ax.minorticks_off()
    ax.set_title("Top 10 hostnames by number of feed entries\n"
                 "blue = GitHub hosts, gray = other hosts")
    ax.set_xlabel("Entries (log scale: every step is 10 times the one before, so compare by ratio)\n"
                  "Frequency in the feed is not the same as risk severity.")
    ax.grid(axis="x", alpha=0.7)
    fig.tight_layout()
    fig.savefig(out / "plot4_top_hostnames.png", dpi=150)
    plt.close(fig)

    # plot5
    second = load_file(SNAPSHOT_2)
    comp = compare(records, second)
    plot_ss1_day = count_per_day(records)
    plot_ss2_day = count_per_day(second)

    fig, ax = plt.subplots(figsize = (12,6))

    if comp["a_start"] and comp["b_start"]:
        start = max(comp["a_start"], comp["b_start"])
        end = min(comp["a_end"], comp["b_end"])
        if start <= end:
            ax.axvspan(mdates.date2num(start),
                       mdates.date2num(end),
                       color="gray", alpha=0.3, label="Overlap")

    ax.plot(list(plot_ss2_day.keys()), list(plot_ss2_day.values()),
            color="orange", marker="s",ms=10,lw=1, label="snapshot2")
    ax.plot(list(plot_ss1_day.keys()), list(plot_ss1_day.values()),
            color="blue", marker="o",ms=5,lw=2,label="snapshot1")

    ax.set_ylim(bottom=0)
    ax.set_title("URLs added per day(UTC)")
    ax.set_xlabel("Day (UTC)")
    ax.set_ylabel("URLs added")
    ax.legend()
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    ax.grid(True, axis="y", linestyle="--", alpha=0.5)
    fig.autofmt_xdate()
    plt.tight_layout()
    fig.savefig(out / "plot5_compare_snapshot.png", dpi=150)
    plt.close(fig)
