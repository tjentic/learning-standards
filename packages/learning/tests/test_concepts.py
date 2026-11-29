import pytest
from learning.concepts import ConceptMap, MapError, UnknownConceptError


def parse(text: str) -> ConceptMap:
    return ConceptMap.parse(text, "map.toml")


def test_parse_reads_a_valid_map(map_text: str) -> None:
    concept_map = parse(map_text)
    assert concept_map.subject == "rust"
    assert concept_map.teaching == "standards/guide/teaching.md"
    assert [c.id for c in concept_map.concepts] == [
        "bindings",
        "move",
        "borrowing",
        "result",
    ]
    assert concept_map.concept("bindings").approach == "Show shadowing before the rule."
    assert concept_map.concept("move").approach is None
    assert concept_map.concept("move").requires == ("bindings",)


def test_concept_rejects_an_unknown_id(map_text: str) -> None:
    with pytest.raises(UnknownConceptError, match="no concept 'nope'"):
        parse(map_text).concept("nope")


def problems_of(text: str) -> tuple[str, ...]:
    with pytest.raises(MapError, match=r"map\.toml") as raised:
        parse(text)
    return raised.value.problems


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ('id = "move"', 'id = "bindings"', "'bindings' is used more than once"),
        (
            'requires = ["move"]',
            'requires = ["ghost"]',
            "requires unknown concept 'ghost'",
        ),
        ('area = "errors"', 'area = "nowhere"', "unknown area 'nowhere'"),
        (
            'questions = ["Option or Result for parsing a port?"]',
            "questions = []",
            "has no question",
        ),
        ('id = "vs-option"', 'id = "both"', "check id 'both' is used more than once"),
        ('id = "result"', 'id = "Not A Slug"', "is not a lowercase slug"),
    ],
)
def test_parse_reports_each_kind_of_inconsistency(
    map_text: str, old: str, new: str, expected: str
) -> None:
    assert any(expected in p for p in problems_of(map_text.replace(old, new, 1)))


def test_parse_rejects_too_few_and_too_many_checks(map_text: str) -> None:
    one = map_text.replace(
        '  { id = "shadowing", text = "Shadowing makes a new binding" },\n', ""
    )
    assert any("has 1 checks" in p for p in problems_of(one))
    extra = "".join(f'  {{ id = "x{i}", text = "t" }},\n' for i in range(3))
    five = map_text.replace('  { id = "shadowing"', extra + '  { id = "shadowing"', 1)
    assert any("has 5 checks" in p for p in problems_of(five))


def test_parse_reports_a_prerequisite_cycle(map_text: str) -> None:
    cyclic = map_text.replace(
        'id = "bindings"\ntitle = "Bindings"\narea = "ownership"\nrequires = []',
        'id = "bindings"\ntitle = "Bindings"\narea = "ownership"\n'
        'requires = ["borrowing"]',
    )
    assert any("form a cycle" in p for p in problems_of(cyclic))


def test_parse_requires_teaching_order(map_text: str) -> None:
    head, _, rest = map_text.partition('[[concept]]\nid = "move"')
    move, _, tail = rest.partition('[[concept]]\nid = "borrowing"')
    reordered = (
        head
        + '[[concept]]\nid = "borrowing"'
        + tail.replace(
            '[[concept]]\nid = "result"',
            '[[concept]]\nid = "move"' + move + '[[concept]]\nid = "result"',
        )
    )
    assert any("listed before its prerequisite" in p for p in problems_of(reordered))


def test_parse_rejects_unknown_keys_and_missing_fields(map_text: str) -> None:
    assert problems_of(
        map_text.replace('subject = "rust"\n', 'subject = "rust"\nextra = 1\n')
    )
    assert problems_of(
        map_text.replace('teaching = "standards/guide/teaching.md"\n', "")
    )


def test_parse_rejects_invalid_toml() -> None:
    assert "not valid TOML" in problems_of("subject = ")[0]


def test_parse_rejects_a_map_without_concepts() -> None:
    text = 'subject = "rust"\nteaching = "t.md"\n[areas]\na = "A"\n'
    assert "no concepts" in problems_of(text)[0]


@pytest.mark.parametrize(
    ("met", "missed", "expected"),
    [
        (["immutable", "shadowing"], [], ()),
        (["immutable"], ["shadowing"], ()),
        (["immutable"], [], ("unjudged checks ['shadowing']",)),
        (["immutable", "shadowing", "extra"], [], ("unknown checks ['extra']",)),
        (
            ["immutable"],
            ["immutable", "shadowing"],
            ("a check is judged more than once",),
        ),
    ],
)
def test_judgement_problems_require_an_exact_partition(
    map_text: str, met: list[str], missed: list[str], expected: tuple[str, ...]
) -> None:
    concept = parse(map_text).concept("bindings")
    assert concept.judgement_problems(met, missed) == expected
