import csv
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

BASE = Path(__file__).resolve().parent
CSV_DIR = BASE / "csv"
OUT_DIR = BASE / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
    }
)


def read_csv(name):
    with open(CSV_DIR / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot_tren_harian():
    rows = read_csv("ringkasan_harian.csv")
    days = [int(r["tanggal"].split("-")[2]) for r in rows]
    trips = [int(r["jumlah_perjalanan"]) / 1000 for r in rows]
    rev = [float(r["total_pendapatan"]) / 1e6 for r in rows]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True, dpi=300)
    fig.suptitle(
        "Tren Harian Perjalanan & Pendapatan Taksi Kuning NYC (Januari 2024)",
        fontsize=13,
        fontweight="bold",
        y=0.97,
    )

    ax1.plot(days, trips, color="#1d4ed8", marker="o", markersize=4, linewidth=2)
    ax1.fill_between(days, trips, color="#1d4ed8", alpha=0.08)
    ax1.set_ylabel("Jumlah Perjalanan (ribu)", fontsize=10)
    ax1.set_ylim(50, 115)
    max_i = trips.index(max(trips))
    min_i = trips.index(min(trips))
    ax1.annotate(
        f"Puncak: {trips[max_i]:.1f}k\n(27 Jan)",
        xy=(days[max_i], trips[max_i]),
        xytext=(days[max_i] - 4.5, trips[max_i] + 5),
        arrowprops=dict(arrowstyle="->", color="#1e3a8a", lw=1),
        fontsize=8.5,
        fontweight="bold",
        color="#1e3a8a",
    )
    ax1.annotate(
        f"Terendah: {trips[min_i]:.1f}k\n(7 Jan)",
        xy=(days[min_i], trips[min_i]),
        xytext=(days[min_i] + 1.5, trips[min_i] - 7),
        arrowprops=dict(arrowstyle="->", color="#475569", lw=1),
        fontsize=8.5,
        color="#475569",
    )

    ax2.plot(days, rev, color="#0f766e", marker="s", markersize=4, linewidth=2)
    ax2.fill_between(days, rev, color="#0f766e", alpha=0.08)
    ax2.set_ylabel("Total Pendapatan ($ Juta)", fontsize=10)
    ax2.set_xlabel("Tanggal (Januari 2024)", fontsize=10)
    ax2.set_xticks(days)
    ax2.set_ylim(1.5, 3.1)
    max_r = rev.index(max(rev))
    ax2.annotate(
        f"Tertinggi: ${rev[max_r]:.2f}M\n(25 Jan)",
        xy=(days[max_r], rev[max_r]),
        xytext=(days[max_r] - 5, rev[max_r] + 0.14),
        arrowprops=dict(arrowstyle="->", color="#115e59", lw=1),
        fontsize=8.5,
        fontweight="bold",
        color="#115e59",
    )

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "1_tren_harian_jan_2024.png", dpi=300)
    plt.close(fig)


def plot_zona_teratas():
    rows = read_csv("zona_teratas.csv")
    rows.reverse()
    labels = [f"{r['Zone']} ({r['Borough']})" for r in rows]
    rev = [float(r["total_pendapatan"]) / 1e6 for r in rows]
    trips = [int(r["jumlah_perjalanan"]) for r in rows]
    colors = ["#0284c7" if r["Borough"] == "Queens" else "#334155" for r in rows]

    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=300)
    bars = ax.barh(labels, rev, color=colors, height=0.68)
    ax.set_xlabel("Total Pendapatan ($ Juta)", fontsize=10)
    ax.set_title(
        "Top 10 Zona Penjemputan: Total Pendapatan Tertinggi (Januari 2024)",
        fontsize=11.5,
        fontweight="bold",
        loc="left",
        pad=12,
    )
    ax.set_xlim(0, max(rev) * 1.24)
    ax.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.1fM"))
    ax.grid(axis="y", visible=False)

    for bar, val, t in zip(bars, rev, trips):
        ax.text(
            val + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.2f}M ({t:,} trip)",
            va="center",
            fontsize=8.5,
            color="#0f172a",
        )

    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(color="#0284c7", label="Queens (Bandara)"),
            Patch(color="#334155", label="Manhattan"),
        ],
        loc="lower right",
        frameon=True,
    )
    plt.tight_layout()
    fig.savefig(OUT_DIR / "2_top10_zona_pendapatan.png", dpi=300)
    plt.close(fig)


def plot_metode_pembayaran():
    rows = read_csv("metode_pembayaran.csv")
    methods = [r["metode_pembayaran"] for r in rows]
    counts = [int(r["jumlah_transaksi"]) / 1e6 for r in rows]
    tips = [float(r["rata_rata_tip"]) for r in rows]
    total_tx = sum(int(r["jumlah_transaksi"]) for r in rows)
    pcts = [int(r["jumlah_transaksi"]) / total_tx * 100 for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), dpi=300)
    fig.suptitle(
        "Distribusi Metode Pembayaran & Rata-rata Tip (Januari 2024)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    colors = ["#1d4ed8", "#0f766e", "#94a3b8", "#cbd5e1"]
    b1 = ax1.bar(methods, counts, color=colors, width=0.55)
    ax1.set_title("Volume Transaksi", fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("Jumlah Transaksi (Juta)", fontsize=9.5)
    ax1.set_ylim(0, max(counts) * 1.2)
    ax1.grid(axis="x", visible=False)
    for bar, c, p in zip(b1, counts, pcts):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            c + 0.05,
            f"{c:.2f}M\n({p:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    b2 = ax2.bar(methods, tips, color=colors, width=0.55)
    ax2.set_title("Rata-rata Tip per Perjalanan", fontsize=10.5, fontweight="bold")
    ax2.set_ylabel("Rata-rata Tip ($)", fontsize=9.5)
    ax2.set_ylim(0, max(tips) * 1.25)
    ax2.yaxis.set_major_formatter(mticker.FormatStrFormatter("$%.2f"))
    ax2.grid(axis="x", visible=False)
    for bar, t in zip(b2, tips):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            t + 0.1,
            f"${t:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    plt.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(OUT_DIR / "3_metode_pembayaran_tip.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot_tren_harian()
    plot_zona_teratas()
    plot_metode_pembayaran()
    print("Grafik berhasil dibuat di:", OUT_DIR)
