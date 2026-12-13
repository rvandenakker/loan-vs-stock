import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

EURO = StrMethodFormatter("€{x:,.0f}")


def plot_startyear_returns(df: pd.DataFrame, years_depositing, years_holding, duo_rate) -> plt.Figure:
    total_years_open = years_depositing + years_holding
    summary = (
        f'Jaren in de markt: {total_years_open}\n'
        f'Jaren actief geinvesteerd: {years_depositing}\n'
        f'Jaren passief: {years_holding}' 
    )
    """Line plot of net result per start year + histogram of all net results."""
    fig, (ax_line, ax_hist) = plt.subplots(1, 2, figsize=(12, 5))

    # Links: netto tegen startjaar
    ax_line.plot(df.index, df["net_result"])
    ax_line.axhline(0, color="black", linewidth=0.8)   # break-even lijn
    ax_line.yaxis.set_major_formatter(EURO)
    ax_line.set_xlabel("Startjaar")
    ax_line.set_ylabel("Netto (portefeuille − schuld)")
    ax_line.set_title("Netto per startjaar")

    # Rechts: verdeling van de uitkomsten
    ax_hist.hist(df["net_result"], bins=20)
    ax_hist.axvline(0, color="black", linewidth=0.8)
    ax_hist.xaxis.set_major_formatter(EURO)
    ax_hist.set_xlabel("Netto")
    ax_hist.set_ylabel("Aantal startjaren")
    ax_hist.set_title("Verdeling netto")

    ax_line.text(
    0, 1.5, summary,
    transform=ax_line.transAxes,   
    va="top", ha="left",           
    bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.8})

    fig.tight_layout()
    return fig


EURO = StrMethodFormatter("€{x:,.0f}")


def plot_montecarlo(
    nettos: dict[str, np.ndarray],
    summaries: dict[str, dict],
    years_studying: int,
    years_after: int,
) -> plt.Figure:
    """Histogram of the net result per method, side by side.

    nettos and summaries use the same keys, e.g. "Normal" and "Bootstrap".
    """
    n_methods = len(nettos)
    fig, axes = plt.subplots(
        1, n_methods, figsize=(6 * n_methods, 5), sharex=True, sharey=True
    )
    axes = np.atleast_1d(axes)  # so the loop also works with only one method

    # same x-range for every plot, otherwise you can't compare them.
    # cut off at the 99th percentile, the extreme right tail squeezes the rest flat
    all_nettos = np.concatenate(list(nettos.values()))
    x_min = all_nettos.min()
    x_max = np.percentile(all_nettos, 99)

    for ax, (name, netto) in zip(axes, nettos.items()):
        summary = summaries[name]

        ax.hist(netto, bins=80, range=(x_min, x_max), color="tab:blue", alpha=0.8)
        ax.axvline(0, color="black", linewidth=1)
        ax.axvline(
            summary["p5"], color="tab:red", linestyle="--", label="5th percentile"
        )
        ax.axvline(summary["median"], color="tab:green", linestyle="--", label="median")
        ax.axvline(
            summary["p95"], color="tab:gray", linestyle="--", label="95th percentile"
        )

        text = (
            f"Chance of loss: {summary['chance_negative']:.1%}\n"
            f"5th pct:  €{summary['p5']:,.0f}\n"
            f"Median:   €{summary['median']:,.0f}\n"
            f"95th pct: €{summary['p95']:,.0f}"
        )
        ax.text(
            0.98,
            0.98,
            text,
            transform=ax.transAxes,
            va="top",
            ha="right",
            bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.9},
        )

        ax.xaxis.set_major_formatter(EURO)
        ax.set_title(name)
        ax.set_xlabel("Net (portfolio − debt)")

    axes[0].set_ylabel("Number of paths")
    axes[0].legend(loc="center right")
    fig.suptitle(
        f"Monte Carlo, {len(netto):,} paths: {years_studying} years investing + "
        f"{years_after} years holding"
    )
    fig.tight_layout()
    return fig