# Dashboards

Covers: layouts, stat grids, KPI cards, metric cards, charts, admin panels, analytics views, summary data.

## Design Rules

- Show a stat, count, timestamp, or share bar only when the user would act on it or check it. Do not add a row of KPI tiles because the page is a dashboard
- A stat tile is a label and a value: no caption that explains the formula or repeats the label
- Never let stat/metric card titles wrap; use `truncate` to keep them on one line
- Never put icons in stat/metric cards: use plain text labels and values only

### Charts

- Join points with straight segments: a smoothed curve draws values nobody measured
- Give a point with no neighbour a visible marker: a line series draws nothing for a single value between gaps
- Leave missing data as a gap, never as zero

## Coding Rules

- Use container queries (not media queries) for responsive dashboard widgets
