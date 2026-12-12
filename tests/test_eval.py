from app.executor import run_query
from evaluation.questions import QUESTIONS
from evaluation.run_eval import load_datasets, rows_match


def test_every_reference_query_runs(tmp_path):
    assert len(QUESTIONS) >= 40
    paths = load_datasets(tmp_path)
    for dataset, _, _, reference, *_ in QUESTIONS:
        if reference not in ("clarify", "out_of_scope"):
            assert run_query(paths[dataset], reference)["rows"]


def test_matcher():
    assert rows_match([["a", 2]], [[2.0, "A", "extra"]])
    assert not rows_match([[1]], [[1], [2]])
    assert not rows_match([["a"], ["b"]], [["b"], ["a"]], ordered=True)
