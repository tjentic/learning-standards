from pydantic import ValidationError


class LearningError(Exception):
    """Every failure the learning tool reports on purpose."""

    def __init__(self, message: str, problems: tuple[str, ...] = ()) -> None:
        super().__init__(message)
        self.problems = problems


def validation_problems(error: ValidationError) -> tuple[str, ...]:
    """One line per field that failed validation, naming the field."""
    problems = []
    for detail in error.errors():
        field = ".".join(map(str, detail["loc"]))
        problems.append(f"{field}: {detail['msg']}")
    return tuple(problems)
