"""The marks a person writes end up in the records, and rejected objects leave dist/."""

import importlib.util
import shutil

import pytest

from scavenger.project import ROOT, load_object, object_files

spec = importlib.util.spec_from_file_location("apply_review", ROOT / "scripts/apply_review.py")
apply_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apply_review)


def mark(root, marks):
    table = root / "docs/review/human.csv"
    table.parent.mkdir(parents=True, exist_ok=True)
    table.write_text("id,mark\n" + "".join(f"{i},{m}\n" for i, m in marks.items()))


def test_marks_are_applied_and_can_be_undone(tmp_path):
    shutil.copytree(ROOT / "objects", tmp_path / "objects")
    before = {p: p.read_text() for p in object_files(tmp_path)}
    marks = {"obj.wheel.inline_84mm": "reviewed", "obj.bearing.ball_608": "rejected"}
    mark(tmp_path, marks)
    assert apply_review.apply(tmp_path) == {"reviewed": 1, "rejected": 1}
    found = {r.id: r.review_status for r in map(load_object, object_files(tmp_path))}
    assert {i: found[i] for i in marks} == marks
    mark(tmp_path, dict.fromkeys(marks, ""))
    apply_review.apply(tmp_path)
    for path, text in before.items():
        assert load_object(path).review_status == "draft"
        assert path.read_text().replace("review_status: draft\n", "") == text.replace(
            "review_status: draft\n", ""
        )


def test_unknown_mark_is_refused(tmp_path):
    mark(tmp_path, {"obj.bearing.ball_608": "fine"})
    with pytest.raises(SystemExit):
        apply_review.apply(tmp_path)
