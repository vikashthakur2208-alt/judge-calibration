import csv
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from judge import InvalidJudgeResponseError, JudgeNotConfiguredError, judge_one, parse_judge_response
from metrics import agreement_summary, cohens_kappa, confusion_matrix, exact_match_rate, within_one_rate


def test_perfect_agreement():
    scores = [5, 4, 3, 1, 5]
    assert exact_match_rate(scores, scores) == 1.0
    assert within_one_rate(scores, scores) == 1.0
    assert cohens_kappa(scores, scores) == pytest.approx(1.0)


def test_chance_level_agreement_has_kappa_zero():
    human = [1, 1, 2, 2]
    predicted = [1, 2, 1, 2]
    assert exact_match_rate(human, predicted) == pytest.approx(0.5)
    assert cohens_kappa(human, predicted) == pytest.approx(0.0)


def test_kappa_hand_checked_example():
    human = [5, 5, 4, 3, 3, 1]
    predicted = [5, 4, 4, 3, 2, 1]
    # observed = 4/6, expected = 7/36, so kappa = 17/29.
    assert cohens_kappa(human, predicted) == pytest.approx(17 / 29)


def test_within_one_and_confusion_matrix():
    human = [5, 4, 1]
    predicted = [4, 4, 1]
    assert within_one_rate(human, predicted) == 1.0
    matrix = confusion_matrix(human, predicted)
    assert matrix[4][3] == 1  # human 5, predicted 4
    assert matrix[3][3] == 1  # human 4, predicted 4
    assert matrix[0][0] == 1  # human 1, predicted 1


def test_invalid_predicted_scores_are_counted_not_guessed():
    summary = agreement_summary([5, 3, 1], [5, None, 2])
    assert summary["n_valid"] == 2
    assert summary["n_invalid"] == 1
    assert summary["exact_match_rate"] == pytest.approx(0.5)


def test_out_of_range_scores_rejected():
    with pytest.raises(ValueError):
        exact_match_rate([5], [6])
    with pytest.raises(ValueError):
        exact_match_rate([0], [1])


def test_parse_judge_response_valid_and_invalid():
    assert parse_judge_response('{"score": 4, "reason": "Covers most points"}') == {
        "score": 4,
        "reason": "Covers most points",
    }
    for bad in ["not json", '{"score": 6, "reason": "too high"}', '{"score": 3}', '{"score": "3", "reason": "x"}', ""]:
        with pytest.raises(InvalidJudgeResponseError):
            parse_judge_response(bad)


def test_judge_one_counts_invalid_json_as_failure():
    row = {"id": "x-1", "category": "test", "prompt": "help", "reply": "hello", "must_include": "", "must_avoid": ""}
    result = judge_one(row, "rubric", transport=lambda prompt: "not json")
    assert result["valid"] is False
    assert result["judge_score"] is None


def test_judge_refuses_to_run_without_env_configuration(monkeypatch):
    monkeypatch.delenv("JUDGE_API_KEY", raising=False)
    monkeypatch.delenv("JUDGE_MODEL", raising=False)
    row = {"id": "x-1", "category": "test", "prompt": "help", "reply": "hello", "must_include": "", "must_avoid": ""}
    with pytest.raises(JudgeNotConfiguredError):
        judge_one(row, "rubric")


def test_frozen_replies_csv_has_40_human_labelled_rows():
    path = ROOT / "data" / "replies.csv"
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 40
    assert len({row["id"] for row in rows}) == 40
    for row in rows:
        assert row["reply"].strip()
        assert 1 <= int(row["human_score"]) <= 5
        assert 1 <= int(row["keyword_score"]) <= 5
