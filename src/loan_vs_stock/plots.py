import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

EURO = StrMethodFormatter("€{x:,.0f}")


def plot_startyear_returns(
    df: pd.DataFrame, years_depositing, years_holding, duo_rate
) -> plt.Figure:
    total_years_open = years_depositing + years_holding
    summary = (
        f"Jaren in de markt: {total_years_open}\n"
        f"Jaren actief geinvesteerd: {years_depositing}\n"
        f"Jaren passief: {years_holding}"
    )
    """Line plot of net result per start year + histogram of all net results."""
    fig, (ax_line, ax_hist) = plt.subplots(1, 2, figsize=(12, 5))

    # Links: netto tegen startjaar
    ax_line.plot(df.index, df["net_result"])
    ax_line.axhline(0, color="black", linewidth=0.8)  # break-even lijn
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
        0,
        1.5,
        summary,
        transform=ax_line.transAxes,
        va="top",
        ha="left",
        bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.8},
    )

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


# --- Level 5 figures -------------------------------------------------------------------------
# Colors: slots 1 and 2 of the reference categorical palette (validated as a pair, also for
# colorblind readers). Text never takes a series color; grid and axes stay quiet.
BLUE = "#257de0"
ORANGE = "#f47230"
TEXT = "#191919"
TEXT_SOFT = "#666666"
GRID = "#e6e6e6"
ZERO = "#191919"


def euro(amount: float) -> str:
    """-2713.4 -> '−€2,713' (minus sign in front of the euro sign)."""
    sign = "−" if amount < 0 else ""
    return f"{sign}€{abs(amount):,.0f}"


def _style(ax: plt.Axes) -> None:
    """Quiet axes: light horizontal grid, no top/right frame, soft tick labels."""
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_SOFT, labelsize=9)
    ax.xaxis.label.set_color(TEXT_SOFT)
    ax.yaxis.label.set_color(TEXT_SOFT)


def _frame(fig: plt.Figure, title: str, how_to_read: str, assumptions: str) -> None:
    """Title = the finding; under it how to read the chart; at the bottom the assumptions."""
    fig.suptitle(
        title, x=0.02, y=0.98, ha="left", fontsize=13, fontweight="bold", color=TEXT
    )
    fig.text(
        0.02,
        0.915,
        how_to_read,
        ha="left",
        va="top",
        fontsize=9.5,
        color=TEXT_SOFT,
        wrap=True,
    )
    fig.text(
        0.02,
        0.015,
        assumptions,
        ha="left",
        va="bottom",
        fontsize=8,
        color=TEXT_SOFT,
        wrap=True,
    )


def plot_income_vs_exemption(table: pd.DataFrame, report_age: int) -> plt.Figure:
    """Household income against the DUO exemption: the gap is what draagkracht is based on.

    table: income_and_exemption_by_age (index = age, today's euros).
    """
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.09, right=0.84)
    ages = table.index

    ax.fill_between(
        ages,
        table["income_p5"],
        table["income_p95"],
        color=BLUE,
        alpha=0.15,
        linewidth=0,
    )
    ax.plot(ages, table["income_p50"], color=BLUE, linewidth=2)
    ax.plot(ages, table["exemption"], color=ORANGE, linewidth=2)
    ax.axvline(report_age, color=TEXT_SOFT, linewidth=0.8, linestyle=":")

    # direct labels at the line ends instead of a legend
    last = ages[-1]
    ax.text(
        last + 0.5,
        table["income_p50"].iloc[-1],
        "huishoudinkomen\n(mediaan, band = 5–95%)",
        color=TEXT,
        fontsize=9,
        va="center",
    )
    ax.text(
        last + 0.5,
        table["exemption"].iloc[-1],
        "DUO-vrijstelling",
        color=TEXT,
        fontsize=9,
        va="center",
    )
    ax.text(
        report_age + 0.3,
        ax.get_ylim()[1] * 0.97,
        f"{report_age} jaar",
        color=TEXT_SOFT,
        fontsize=8,
        va="top",
    )

    ax.yaxis.set_major_formatter(EURO)
    ax.set_xlabel("Leeftijd")
    ax.set_ylabel("Per jaar, euro's van nu")
    _style(ax)
    _frame(
        fig,
        "Een fulltime hbo'er verdient al snel ruim boven de DUO-vrijstelling",
        "DUO vraagt 4% van het inkomen bóven de vrijstelling (draagkracht), maar nooit meer dan het wettelijk maandbedrag.\n"
        "Hoe verder de blauwe lijn boven de oranje ligt, hoe sneller je het volle bedrag betaalt en hoe kleiner de kans op kwijtschelding.\n"
        "De sprong rond 25–35 jaar komt door samenwonen: DUO telt dan het inkomen van jullie samen.",
        "Aannames: CBS-loonprofiel hbo-bachelor (83815NED, 2024), 36 uur/week + 8% vakantiegeld, partnerkans per leeftijd uit CBS 86411NED,\n"
        "partner verdient evenveel; loongroei 3%, inflatie 2%. Zie CAVEATS.md.",
    )
    return fig


def plot_debt_split_by_hours(table: pd.DataFrame, report_age: int) -> plt.Figure:
    """Stacked bars: DUO debt at report_age split into 'still to pay' and 'written off later'.

    table: index = hours per week, columns still_to_pay, written_off_later (means, today's euros).
    """
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.09, right=0.97)
    x = np.arange(len(table))
    width = 0.45
    paid = table["still_to_pay"].to_numpy()
    written = table["written_off_later"].to_numpy()

    # white edges give the 2px gap between stacked segments
    ax.bar(
        x,
        paid,
        width,
        color=BLUE,
        edgecolor="white",
        linewidth=2,
        label="nog te betalen",
    )
    ax.bar(
        x,
        written,
        width,
        bottom=paid,
        color=ORANGE,
        edgecolor="white",
        linewidth=2,
        label="vervalt later (kwijtschelding)",
    )
    for i, (p, w) in enumerate(zip(paid, written)):
        ax.text(
            i,
            p + w + 300,
            f"{euro(p + w)} op papier\nwaarvan {euro(w)} vervalt",
            ha="center",
            va="bottom",
            fontsize=9,
            color=TEXT,
        )

    ax.set_xticks(x, [f"{h:g} uur" for h in table.index])
    ax.set_xlabel("Gewerkte uren per week")
    ax.set_ylabel(f"Gemiddelde DUO-schuld op {report_age} jaar, euro's van nu")
    ax.yaxis.set_major_formatter(EURO)
    ax.set_ylim(0, (paid + written).max() * 1.22)
    ax.legend(frameon=False, loc="upper right", fontsize=9, labelcolor=TEXT)
    _style(ax)
    _frame(
        fig,
        "Minder werken maakt een groter deel van de schuld tot gift",
        f"Elke staaf is de DUO-schuld op je {report_age}e, gesplitst in wat je de komende jaren nog écht terugbetaalt (blauw)\n"
        "en wat na 35 jaar aflossen vervalt (oranje). Beide zijn omgerekend naar hun waarde op dat moment.\n"
        "DUO kijkt naar je jaarinkomen, dus deeltijd verlaagt je aflossing en vergroot de kwijtschelding.",
        "Aannames: €540/maand lenen gedurende 4 jaar (DUO-max 2026), CBS-loonprofiel hbo-bachelor, partnerkans uit CBS, DUO-rente gesimuleerd\n"
        "vanaf 2,7% met historische renteveranderingen (JST 1950–2020). Gemiddelden over 10.000 paden. Zie CAVEATS.md.",
    )
    return fig


def plot_head_start_fan(
    bands: dict[str, pd.DataFrame], labels: dict[str, str], report_age: int
) -> plt.Figure:
    """Net worth versus not borrowing over age: median line + 5-95% band per strategy.

    bands: strategy -> percentiles_by_age table (p5 ... p95). At most two strategies.
    """
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.1, right=0.82)
    for (name, table), color in zip(bands.items(), [BLUE, ORANGE]):
        table = table.loc[:report_age]
        ax.fill_between(
            table.index, table["p5"], table["p95"], color=color, alpha=0.15, linewidth=0
        )
        ax.plot(table.index, table["p50"], color=color, linewidth=2)
        end = table.iloc[-1]["p50"]
        # a label below 0 hangs under its line end, so it never sits on the zero line
        ax.text(
            report_age + 0.3,
            end,
            f"{labels[name]}\nmediaan {euro(end)}",
            color=TEXT,
            fontsize=9,
            va="top" if end < 0 else "center",
        )
    ax.axhline(0, color=ZERO, linewidth=1)
    ax.annotate(
        "0 = niet lenen",
        xy=(report_age, 0),
        xytext=(0, 4),
        textcoords="offset points",
        ha="right",
        va="bottom",
        color=TEXT_SOFT,
        fontsize=8,
    )

    ax.yaxis.set_major_formatter(EURO)
    ax.set_xlabel("Leeftijd")
    ax.set_ylabel("Vermogen t.o.v. niet lenen, euro's van nu")
    _style(ax)
    _frame(
        fig,
        f"Lenen en beleggen geeft meestal een voorsprong op je {report_age}e, maar niet altijd",
        "De lijn is de middelste uitkomst van 10.000 gesimuleerde levens, de band loopt van de 5% slechtste tot de 5% beste.\n"
        "0 = niet lenen. Vermogen = rekening min wat je DUO nog echt gaat betalen (schuld die later vervalt telt niet).\n"
        "Lenen + sparen zakt licht onder 0: de spaarrente ligt onder de DUO-rente en kwijtschelding is voor een fulltime hbo'er zeldzaam.",
        "Aannames: rendementen = gesimuleerde 5-jaarsrente + historisch rendement daarboven (JST 1950–2020, blokken van 5 jaar),\n"
        "wereldindex = BBP-gewogen ontwikkelde landen in EUR, spaarrente = 5-jaarsrente − 1%, geen box 3 en geen kosten. Zie CAVEATS.md.",
    )
    return fig


def plot_outcomes_at_age(
    table: pd.DataFrame, labels: dict[str, str], report_age: int
) -> plt.Figure:
    """Spread of net worth at report_age per strategy: 5-95% whisker, 25-75% box, median dot.

    table: outcome_spread_at_age (rows = strategy). Rows are named on the axis, so one color.
    """
    fig, ax = plt.subplots(figsize=(10, 6.2))
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.2, right=0.84)
    table = table.sort_values("p50")
    y = np.arange(len(table))
    ax.hlines(y, table["p5"], table["p95"], color=BLUE, linewidth=2)
    ax.hlines(y, table["p25"], table["p75"], color=BLUE, linewidth=9)
    ax.plot(
        table["p50"],
        y,
        "o",
        color="white",
        markersize=8,
        markeredgecolor=BLUE,
        markeredgewidth=2,
    )
    ax.axvline(0, color=ZERO, linewidth=1)

    x_text = table["p95"].max() * 1.04
    for i, (_, row) in enumerate(table.iterrows()):
        ax.text(
            x_text,
            i,
            f"{row['chance_worse_off']:.0%} kans\nslechter af",
            color=TEXT,
            fontsize=9,
            va="center",
        )
    ax.set_yticks(y, [labels[name] for name in table.index])
    ax.xaxis.set_major_formatter(EURO)
    ax.set_xlabel(f"Vermogen op {report_age} jaar t.o.v. niet lenen, euro's van nu")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    _style(ax)
    ax.grid(axis="y", visible=False)
    _frame(
        fig,
        f"Waar je in belegt bepaalt hoe breed de uitkomsten op je {report_age}e zijn",
        "Per strategie: de dunne lijn loopt van de 5% slechtste tot de 5% beste uitkomst, het dikke deel bevat de middelste helft,\n"
        "de stip is de mediaan. Rechts de kans dat je slechter af bent dan wanneer je niet had geleend.\n"
        "Eén land (VS, NL) heeft meer spreiding dan een gespreide index, ook bij een vergelijkbaar gemiddeld rendement.",
        "Aannames: zie de vorige grafiek. Rendementen 1950–2020 waren historisch hoog (ca. 6–7,5% per jaar boven de NL-rente) en\n"
        "JST telt alleen landen die nu rijk zijn. Dit is onderzoek, geen beleggingsadvies. Zie CAVEATS.md.",
    )
    return fig
