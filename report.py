"""Build the agreement report from frozen human labels.

Keyword-vs-human numbers are computed from data/replies.csv.
Judge-vs-human tables, charts and biggest-disagreement findings are
produced only if a real results/judge_scores.json exists; otherwise the
report says plainly that no judge scores are present. The judge scores
committed in this repo were collected via the Meta AI web interface
(see README.md and judge.py) — report.py only measures agreement from
that file, it makes no live model call.
"""

import argparse
import csv
import html
import json
import pathlib

from metrics import LABELS, agreement_summary

ROOT = pathlib.Path(__file__).parent
DEFAULT_INPUT = ROOT / "data" / "replies.csv"
DEFAULT_JUDGE = ROOT / "results" / "judge_scores.json"
DEFAULT_OUTPUT = ROOT / "results" / "agreement_report.md"
DEFAULT_CHART = ROOT / "results" / "agreement_chart.svg"


def load_rows(path=DEFAULT_INPUT):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["human_score"] = int(row["human_score"])
        row["keyword_score"] = int(row["keyword_score"]) if row.get("keyword_score") else None
    return rows


def load_judge_scores(path=DEFAULT_JUDGE):
    if not pathlib.Path(path).exists():
        return None
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def _pct(value):
    return f"{value:.1%}"


def _summary_table(name, summary):
    return (
        f"| {name} | {summary['n_valid']} | {summary['n_invalid']} | "
        f"{_pct(summary['exact_match_rate'])} | {_pct(summary['within_one_rate'])} | "
        f"{summary['cohens_kappa']:.3f} | {summary['mean_absolute_error']:.2f} |"
    )


def _confusion_table(title, matrix):
    lines = [f"### {title}", "", "| Human \\ Automated | " + " | ".join(str(x) for x in LABELS) + " |",
             "|---|" + "---|" * len(LABELS)]
    for label, row in zip(LABELS, matrix):
        lines.append(f"| {label} | " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(lines)


def _biggest_disagreements(rows_by_id, judge_results, limit=3):
    pairs = []
    for result in judge_results:
        if not result.get("valid"):
            continue
        row = rows_by_id[result["id"]]
        pairs.append((abs(row["human_score"] - result["judge_score"]), row["id"], row, result))
    pairs.sort(key=lambda item: (-item[0], item[1]))
    lines = []
    for diff, _id, row, result in pairs[:limit]:
        excerpt = " ".join(row["reply"].split())[:500]
        lines.append(
            f"- **{row['id']}** — human {row['human_score']}, judge {result['judge_score']} "
            f"(difference {diff}). Judge reason: {result.get('judge_reason', '')} "
            f"Reply excerpt: \"{excerpt}...\""
        )
    return "\n".join(lines) if lines else "- No valid judge scores to compare yet."


def _chart_svg(summaries):
    # summaries: list of (name, summary). Kappa is scaled from [-1, 1] to bar height.
    width, height = 720, 300
    baseline = 250
    max_bar = 170
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="20" y="28" font-family="sans-serif" font-size="18">Agreement with human scores</text>',
        f'<line x1="20" y1="{baseline}" x2="{width - 20}" y2="{baseline}" stroke="#333"/>',
    ]
    x = 30
    for name, summary in summaries:
        values = [
            ("exact", summary["exact_match_rate"], "#4C98D7"),
            ("within 1", summary["within_one_rate"], "#50BB95"),
            ("kappa*", summary["cohens_kappa"], "#DC894C"),
        ]
        parts.append(f'<text x="{x}" y="{baseline + 22}" font-family="sans-serif" font-size="13">{html.escape(name)}</text>')
        bx = x
        for label, value, color in values:
            scaled = (value + 1) / 2 if label == "kappa*" else value
            bar_h = max(2, int(max(0.0, min(1.0, scaled)) * max_bar))
            parts.append(f'<rect x="{bx}" y="{baseline - bar_h}" width="42" height="{bar_h}" fill="{color}"/>')
            parts.append(f'<text x="{bx}" y="{baseline - bar_h - 6}" font-family="sans-serif" font-size="11">{value:.2f}</text>')
            parts.append(f'<text x="{bx}" y="{baseline + 42}" font-family="sans-serif" font-size="11">{label}</text>')
            bx += 50
        x += 190
    parts.append('<text x="20" y="292" font-family="sans-serif" font-size="11">*Kappa bar scaled from -1 to 1; label shows the real value.</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def build_report(rows, judge_results=None):
    rows_by_id = {row["id"]: row for row in rows}
    human = [row["human_score"] for row in rows]
    keyword = [row["keyword_score"] for row in rows]
    keyword_summary = agreement_summary(human, keyword)

    lines = [
        "# Agreement report",
        "",
        "Human scores in `data/replies.csv` were frozen before any LLM-judge run for this repo. "
        "If a judge section appears below, it is computed by `metrics.py` from `results/judge_scores.json` (Meta AI web collection — see README.md); `report.py` makes no live model call.",
        "",
        "## Summary",
        "",
        "| Scorer | Valid | Invalid | Exact match | Within one point | Cohen's kappa | Mean abs. error |",
        "|---|---:|---:|---:|---:|---:|---:|",
        _summary_table("Keyword scorer", keyword_summary),
    ]

    chart_summaries = None
    if judge_results is None:
        lines += [
            "",
            "## LLM judge",
            "",
            "Not run yet. No judge model or API key has been chosen for this repo, "
            "so there are no judge scores, no judge confusion table, and no judge findings to report. "
            "`judge.py` reads `JUDGE_API_KEY` / `JUDGE_MODEL` from the environment and refuses to invent scores without them.",
        ]
    else:
        judge_by_id = {result["id"]: result.get("judge_score") if result.get("valid") else None for result in judge_results}
        judge_scores = [judge_by_id.get(row["id"]) for row in rows]
        judge_summary = agreement_summary(human, judge_scores)
        lines.append(_summary_table("LLM judge", judge_summary))
        lines += ["", _confusion_table("Keyword scorer confusion (rows = human, columns = keyword)", keyword_summary["confusion_matrix"]),
                  "", _confusion_table("LLM judge confusion (rows = human, columns = judge)", judge_summary["confusion_matrix"]),
                  "", "## Biggest judge disagreements", "",
                  _biggest_disagreements(rows_by_id, judge_results)]
        chart_summaries = [("Keyword", keyword_summary), ("LLM judge", judge_summary)]
    return "\n".join(lines) + "\n", chart_summaries


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the human-vs-automated agreement report.")
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--judge", default=str(DEFAULT_JUDGE))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--chart", default=str(DEFAULT_CHART))
    args = parser.parse_args(argv)

    rows = load_rows(args.input)
    judge_results = load_judge_scores(args.judge)
    report, chart_summaries = build_report(rows, judge_results)
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    if chart_summaries:
        chart = pathlib.Path(args.chart)
        chart.write_text(_chart_svg(chart_summaries), encoding="utf-8")
        print(f"Wrote {output} and {chart}")
    else:
        print(f"Wrote {output} (judge not run; no chart)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
