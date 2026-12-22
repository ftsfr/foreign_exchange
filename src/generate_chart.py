"""Generate interactive HTML chart for Foreign Exchange Returns."""

import pandas as pd
import plotly.express as px
import os
from pathlib import Path

# Get the project root (one level up from src/)
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "_data"
OUTPUT_DIR = PROJECT_ROOT / "_output"


def generate_fx_cumulative_returns_chart():
    """Generate FX cumulative returns time series chart."""
    # Load FX returns data
    df = pd.read_parquet(DATA_DIR / "ftsfr_fx_returns.parquet")

    # Start every line on the first date all series have, so that the levels are comparable
    start = df.groupby('unique_id')['ds'].min().max()
    df = df[df['ds'] >= start]

    # Calculate cumulative returns
    df = df.sort_values(['unique_id', 'ds'])
    df['cumulative'] = df.groupby('unique_id')['y'].transform(
        lambda x: (1 + x).cumprod()
    )

    # Say in the subtitle which series end before the others
    last = df.groupby('unique_id')['ds'].max()
    ended = "".join(
        f" {name} ends in {date:%B %Y}, with its rate series."
        for name, date in last[last < last.max()].items()
    )

    # Create line chart
    fig = px.line(
        df,
        x="ds",
        y="cumulative",
        color="unique_id",
        title=(
            f"Foreign Exchange Cumulative Returns since {start:%B %Y}"
            "<br><sup>Total return in USD of holding each currency and earning its "
            f"3-month OIS rate.{ended}</sup>"
        ),
        labels={
            "ds": "Date",
            "cumulative": "Cumulative Return (Growth of $1)",
            "unique_id": "Currency"
        }
    )

    # Update layout
    fig.update_layout(
        template="plotly_white",
        hovermode="x unified",
        yaxis_type="log"
    )

    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save chart
    output_path = OUTPUT_DIR / "fx_cumulative_returns.html"
    fig.write_html(str(output_path))
    print(f"Chart saved to {output_path}")

    return fig


if __name__ == "__main__":
    generate_fx_cumulative_returns_chart()
