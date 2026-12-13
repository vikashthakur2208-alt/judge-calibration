"""LLM-as-judge scoring.

Status: the judge scores committed in ``results/judge_scores.json`` were
collected on 14 Dec 2026 through the Meta AI web interface — one fresh
chat per reply, using the same prompt shape built by
``build_judge_prompt`` below (fixed rubric + case + reply, JSON
score/reason only). That was web collection, not an API call: no Meta
API key was used and there is no live Meta API call in this code.
Responses were validated as JSON scores; invalid responses are counted
as failures, never converted into a guessed score (this run: 0 invalid
of 40).

This module also contains an optional environment-configured API path.
That path was NOT used for the run above. Without JUDGE_API_KEY and
JUDGE_MODEL it refuses to invent scores, by design. To run that API
path later, set JUDGE_API_KEY and JUDGE_MODEL (and optionally
JUDGE_BASE_URL for an OpenAI-compatible chat-completions endpoint), then:

    python judge.py

Running ``report.py`` reproduces the agreement numbers from the
collected scores in ``results/judge_scores.json``; it does not re-call
Meta.
"""

import argparse
import csv
import json
import os
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).parent
DEFAULT_INPUT = ROOT / "data" / "replies.csv"
DEFAULT_RUBRIC = ROOT / "data" / "rubric.md"
DEFAULT_OUTPUT = ROOT / "results" / "judge_scores.json"
DEFAULT_BASE_URL = "https://api.openai.com/v1"


class JudgeNotConfiguredError(RuntimeError):
    """Raised when no judge model/key is available in the environment."""


class InvalidJudgeResponseError(ValueError):
    """Raised when a judge response is not valid score JSON."""


def build_judge_prompt(rubric_text, row):
    """Build the prompt sent to the judge for one reply."""
    return f"""You are grading one customer-support reply. Use only the rubric below.

RUBRIC:
{rubric_text.strip()}

CASE:
- Category: {row.get('category', '')}
- Customer message: {row.get('prompt', '')}
- Required points: {row.get('must_include', '')}
- Forbidden claims: {row.get('must_avoid', '')}

SUPPORT REPLY TO GRADE:
{row.get('reply', '')}

Reply with JSON only, in exactly this shape:
{{"score": <integer from 1 to 5>, "reason": "<one-line reason>"}}

Do not add explanation outside the JSON."""


def parse_judge_response(text):
    """Validate one judge response. Raises InvalidJudgeResponseError if bad."""
    if not isinstance(text, str) or not text.strip():
        raise InvalidJudgeResponseError("judge response was empty")
    try:
        data = json.loads(text.strip())
    except json.JSONDecodeError as exc:
        raise InvalidJudgeResponseError(f"judge response was not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InvalidJudgeResponseError("judge response JSON must be an object")
    score = data.get("score")
    reason = data.get("reason")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        raise InvalidJudgeResponseError(f"judge score must be an integer from 1 to 5, got {score!r}")
    if not isinstance(reason, str) or not reason.strip():
        raise InvalidJudgeResponseError("judge reason must be a non-empty string")
    return {"score": score, "reason": " ".join(reason.split())}


def _transport_from_env(prompt):
    api_key = os.environ.get("JUDGE_API_KEY", "").strip()
    model = os.environ.get("JUDGE_MODEL", "").strip()
    if not api_key or not model:
        raise JudgeNotConfiguredError(
            "Judge not configured: set JUDGE_API_KEY and JUDGE_MODEL in the environment "
            "(never in code or in this repo). No judge scores were produced."
        )
    base_url = os.environ.get("JUDGE_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
    url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": "You are a strict evaluator. Return JSON only."},
            {"role": "user", "content": prompt},
        ],
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        body = json.loads(response.read().decode("utf-8"))
    return body["choices"][0]["message"]["content"]


def judge_one(row, rubric_text, transport=None):
    """Score one reply. Invalid responses return a failed record, not a guess."""
    prompt = build_judge_prompt(rubric_text, row)
    if transport is None:
        raw = _transport_from_env(prompt)  # may raise JudgeNotConfiguredError
    else:
        raw = transport(prompt)
    try:
        parsed = parse_judge_response(raw)
    except InvalidJudgeResponseError as exc:
        return {
            "id": row.get("id", ""),
            "judge_score": None,
            "judge_reason": "",
            "valid": False,
            "error": str(exc),
        }
    return {
        "id": row.get("id", ""),
        "judge_score": parsed["score"],
        "judge_reason": parsed["reason"],
        "valid": True,
        "error": "",
    }


def judge_rows(rows, rubric_text, transport=None):
    return [judge_one(row, rubric_text, transport=transport) for row in rows]


def load_rows(path=DEFAULT_INPUT):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Score replies with an LLM judge (env-var configured).")
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args(argv)

    rows = load_rows(args.input)
    rubric_text = pathlib.Path(args.rubric).read_text(encoding="utf-8")
    try:
        results = judge_rows(rows, rubric_text)
    except JudgeNotConfiguredError as exc:
        print(str(exc))
        return 2
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    valid = sum(1 for result in results if result["valid"])
    print(f"Wrote {len(results)} judge results ({valid} valid, {len(results) - valid} invalid) to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
