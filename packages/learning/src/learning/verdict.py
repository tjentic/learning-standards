"""Verdicts and statuses: the only vocabulary the record is judged in."""

from enum import StrEnum
from typing import Self

from fsrs import Rating


class Verdict(StrEnum):
    """What one answer or self-report established, with the FSRS rating it earns."""

    rating: Rating

    GOOD = ("good", Rating.Good)
    HARD = ("hard", Rating.Hard)
    AGAIN = ("again", Rating.Again)

    def __new__(cls, text: str, rating: Rating) -> Self:
        member = str.__new__(cls, text)
        member._value_ = text
        member.rating = rating
        return member

    @classmethod
    def judged(cls, met: int, total: int, *, hinted: bool) -> Self:
        """Turn the agent's per-check judgement into a verdict."""
        if total < 1 or not 0 <= met <= total:
            raise ValueError(f"Cannot judge {met} of {total} checks")
        if met == total and not hinted:
            return cls.GOOD
        if met == total or 2 * met >= total:
            return cls.HARD
        return cls.AGAIN


class Status(StrEnum):
    UNSEEN = "unseen"
    SHAKY = "shaky"
    FLUENT = "fluent"
