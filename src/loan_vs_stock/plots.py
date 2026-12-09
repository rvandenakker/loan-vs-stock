import matplotlib.pyplot as plt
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