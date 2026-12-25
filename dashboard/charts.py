"""Plotly figures for the dashboard. Each one takes a data frame and returns a figure."""

import pandas as pd
import plotly.graph_objects as go

SURFACE, GRID = "#191919", "#2c2c2c"
TEXT, MUTED = "#efefef", "#9c9c9c"
BLUE, ORANGE = "#338ced", "#e76624"
# One hue from dark (clean air) to light (heavy smog), so the smog stands out on a dark page.
SEQUENTIAL = [
    "#12263f",
    "#0e3d7e",
    "#1757ac",
    "#2370cd",
    "#338ced",
    "#6aabf1",
    "#9dc8f7",
    "#cce3fd",
]
WHO = 15


def _style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=16, t=12, b=8),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(color=MUTED, size=13),
        hoverlabel=dict(bgcolor="#262626", font_color=TEXT),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    return fig


def heatmap(monthly: pd.DataFrame) -> go.Figure:
    """City by month, worst city at the top."""
    grid = monthly.pivot(index="city_name", columns="month", values="pm2_5_avg")
    grid = grid.loc[grid.mean(axis=1).sort_values().index]
    fig = go.Figure(
        go.Heatmap(
            z=grid.values,
            x=grid.columns,
            y=grid.index,
            colorscale=SEQUENTIAL,
            zmin=0,
            xgap=2,
            ygap=2,
            colorbar=dict(title="µg/m³", thickness=10, outlinewidth=0),
            hovertemplate="%{y}, %{x|%B %Y}<br>PM2.5 %{z:.0f} µg/m³<extra></extra>",
        )
    )
    fig = _style(fig, 380)
    fig.update_xaxes(showgrid=False, dtick="M6", tickformat="%b %Y")
    fig.update_yaxes(showgrid=False)
    return fig


def daily_line(daily: pd.DataFrame) -> go.Figure:
    """Daily mean as a faint line with a 14-day average on top, and the WHO guideline."""
    smooth = daily["pm2_5_avg"].rolling(14, center=True, min_periods=7).mean()
    fig = go.Figure()
    fig.add_scatter(
        x=daily["date_local"],
        y=daily["pm2_5_avg"],
        line=dict(color="#1757ac", width=1),
        customdata=daily[["aqi", "aqi_category"]],
        hovertemplate="PM2.5 %{y:.0f} µg/m³<br>AQI %{customdata[0]}, %{customdata[1]}"
        "<extra></extra>",
    )
    fig.add_scatter(
        x=daily["date_local"], y=smooth, line=dict(color="#6aabf1", width=2), hoverinfo="skip"
    )
    fig.add_hline(y=WHO, line=dict(color=ORANGE, width=2, dash="dot"))
    fig.add_annotation(
        x=0, xref="paper", y=WHO, yshift=11, text="WHO daily guideline: 15", showarrow=False,
        xanchor="left", font=dict(color=TEXT, size=12), bgcolor=SURFACE,
    )  # fmt: skip
    fig = _style(fig, 340)
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(title="PM2.5, µg/m³", rangemode="tozero")
    return fig


def wind_bars(wind: pd.DataFrame) -> go.Figure:
    labels = wind["wind_band"].str.split(": ").str[1]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=wind["pm2_5_avg"],
            width=0.5,
            marker=dict(color=BLUE, cornerradius=4),
            text=[f"{v:.0f}" for v in wind["pm2_5_avg"]],
            textposition="outside",
            textfont=dict(color=TEXT),
            customdata=wind["days"],
            hovertemplate="%{x}<br>PM2.5 %{y:.0f} µg/m³ over %{customdata} days<extra></extra>",
        )
    )
    fig = _style(fig, 340)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(title="Mean PM2.5, µg/m³", range=[0, wind["pm2_5_avg"].max() * 1.15])
    return fig
