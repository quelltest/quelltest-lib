"""Tests for quell.score.tracker score history persistence."""

from __future__ import annotations

import json
from pathlib import Path

from quell.score.calculator import FileScore, ProjectScore
from quell.score.tracker import get_score_delta, get_score_history, record_score


def _score(tmp_path: Path) -> ProjectScore:
    return ProjectScore(
        files=[
            FileScore(
                file_path=tmp_path / "mod.py",
                total_requirements=4,
                covered_requirements=3,
                quell_score=0.75,
            ),
            FileScore(
                file_path=tmp_path / "other.py",
                total_requirements=2,
                covered_requirements=2,
                quell_score=1.0,
            ),
        ]
    )


def test_record_score_writes_entry(tmp_path: Path) -> None:
    history_path = tmp_path / ".quell" / "history.json"
    score = _score(tmp_path)

    record_score(score, history_path, label="main")

    assert history_path.exists()
    entries = json.loads(history_path.read_text(encoding="utf-8"))
    assert len(entries) == 1
    entry = entries[0]
    assert entry["label"] == "main"
    assert entry["total_score"] == score.total_score
    assert entry["percentage"] == score.percentage
    assert entry["total_requirements"] == 6
    assert entry["covered_requirements"] == 5
    assert [f["path"] for f in entry["files"]] == [
        str(tmp_path / "mod.py"),
        str(tmp_path / "other.py"),
    ]
    assert entry["files"][0]["total_requirements"] == 4
    assert entry["files"][0]["covered_requirements"] == 3


def test_record_score_appends_to_existing_history(tmp_path: Path) -> None:
    history_path = tmp_path / ".quell" / "history.json"
    score = _score(tmp_path)

    record_score(score, history_path)
    record_score(score, history_path)

    assert len(get_score_history(history_path)) == 2


def test_record_score_survives_malformed_history(tmp_path: Path) -> None:
    history_path = tmp_path / ".quell" / "history.json"
    history_path.parent.mkdir(parents=True)
    history_path.write_text("{not json", encoding="utf-8")

    record_score(_score(tmp_path), history_path)

    entries = get_score_history(history_path)
    assert len(entries) == 1


def test_get_score_delta_uses_last_recorded_entry(tmp_path: Path) -> None:
    history_path = tmp_path / ".quell" / "history.json"
    score = _score(tmp_path)

    assert get_score_delta(score, history_path) is None
    record_score(score, history_path)
    assert get_score_delta(score, history_path) == 0.0
