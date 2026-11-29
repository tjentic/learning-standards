import pytest
from fsrs import Rating
from learning.verdict import Status, Verdict
from pydantic import TypeAdapter


@pytest.mark.parametrize(
    ("met", "total", "hinted", "expected"),
    [
        (3, 3, False, Verdict.GOOD),
        (3, 3, True, Verdict.HARD),
        (2, 3, False, Verdict.HARD),
        (2, 4, False, Verdict.HARD),
        (1, 2, True, Verdict.HARD),
        (1, 3, False, Verdict.AGAIN),
        (0, 2, False, Verdict.AGAIN),
        (1, 4, True, Verdict.AGAIN),
    ],
)
def test_judged_follows_the_design_table(
    met: int, total: int, hinted: bool, expected: Verdict
) -> None:
    assert Verdict.judged(met, total, hinted=hinted) is expected


@pytest.mark.parametrize(("met", "total"), [(0, 0), (3, 2), (-1, 2)])
def test_judged_rejects_impossible_counts(met: int, total: int) -> None:
    with pytest.raises(ValueError, match="Cannot judge"):
        Verdict.judged(met, total, hinted=False)


def test_each_verdict_carries_its_fsrs_rating() -> None:
    assert [v.rating for v in Verdict] == [Rating.Good, Rating.Hard, Rating.Again]


def test_verdict_and_status_parse_from_their_written_form() -> None:
    assert TypeAdapter(Verdict).validate_python("good") is Verdict.GOOD
    assert Status("fluent") is Status.FLUENT
