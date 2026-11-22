"""Tests of the generated pipelines at more types than int (`typed_stages.py`): what a generated stage gives."""

import pytest
from helpers import meaning
from hypothesis import given, settings
from hypothesis import strategies as st
from items import INT, SomeTypeRep, TypeRep, list_of, pair_of, sum_of
from term_stages import built
from terms import MAX_OUTPUTS, Leaf, StageKind
from typed_stages import TYPES, SomeStageWithInputs, typed_pipelines, typed_stages, typed_terms, values

import strom as P


@given(typed_pipelines())
def test_typed_stages_keep_the_bound_of_outputs(pipeline: SomeStageWithInputs) -> None:
    def check[I](stage: P.Stage[I, object], items: list[I]) -> None:
        assert all(len(meaning(stage, [item])) <= MAX_OUTPUTS for item in items)

    pipeline.opened_by(check)


SOURCES_AND_TARGETS: list[tuple[SomeTypeRep, SomeTypeRep]] = [
    (INT, pair_of(INT, INT)),
    (sum_of(INT, INT), list_of(INT)),
    (list_of(pair_of(INT, INT)), INT),
]


@pytest.mark.parametrize(("source", "target"), SOURCES_AND_TARGETS, ids=repr)
@given(st.data())
def test_typed_stages_lead_from_their_source_to_their_target(
    source: SomeTypeRep, target: SomeTypeRep, data: st.DataObject
) -> None:
    """The outputs are of the target type, which the evidence of the generator claims (`items.Equal`)."""

    def from_source[S](source_type: TypeRep[S]) -> None:
        def to_target[T](target_type: TypeRep[T]) -> None:
            stage = data.draw(typed_stages(source_type, target_type))
            for item in data.draw(st.lists(values(source_type), max_size=5)):
                assert all(target_type.holds(out) for out in meaning(stage, [item]))

        target.opened_by(to_target)

    source.opened_by(from_source)


@pytest.mark.parametrize("kind", ["at most one output", "exactly one output", "function"])
@given(st.data())
def test_a_term_of_a_kind_gives_as_many_outputs_as_the_kind_says(kind: StageKind, data: st.DataObject) -> None:
    """What stands for a variable of a law that holds for some stages only (`laws.StageType`)."""
    source, target = data.draw(st.sampled_from(TYPES)), data.draw(st.sampled_from(TYPES))
    term = data.draw(typed_terms(source, target, kind=kind))

    def from_source[S](source_type: TypeRep[S]) -> list[int]:
        items = data.draw(st.lists(values(source_type), min_size=1, max_size=5))

        def outputs_per_input[T](_: TypeRep[T], stage: P.Stage[S, T]) -> list[int]:
            return [len(meaning(stage, [item])) for item in items]

        return built(term, source_type).opened_by(outputs_per_input)

    counts = source.opened_by(from_source)
    assert all(count <= 1 for count in counts)
    if kind != "at most one output":
        assert all(count == 1 for count in counts)
    if kind == "function":
        assert isinstance(term, Leaf)


@pytest.mark.parametrize("kind", ["any", "at most one output", "exactly one output", "function"])
def test_a_failing_term_of_a_kind_fails_for_some_inputs_and_is_of_its_kind_for_the_others(kind: StageKind) -> None:
    """What stands for the variable of a law that a test makes fail: over the examples, some inputs fail and
    some do not, and a function stays one leaf. The examples are the same in every run, and many, because a
    stage with at most one output failed for no input in one run of six with the examples of the profile
    (2026-11-22)."""
    failed: list[bool] = []

    @settings(max_examples=150, derandomize=True, database=None)
    @given(st.data())
    def check(data: st.DataObject) -> None:
        source, target = data.draw(st.sampled_from(TYPES)), data.draw(st.sampled_from(TYPES))
        term = data.draw(typed_terms(source, target, kind=kind, failing=True))
        assert kind != "function" or isinstance(term, Leaf)

        def from_source[S](source_type: TypeRep[S]) -> None:
            items = data.draw(st.lists(values(source_type), min_size=1, max_size=5))

            def check_outputs[T](_: TypeRep[T], stage: P.Stage[S, T]) -> None:
                for item in items:
                    try:
                        count = len(meaning(stage, [item]))
                    except ExceptionGroup:
                        failed.append(True)
                    else:
                        failed.append(False)
                        assert count <= (MAX_OUTPUTS if kind == "any" else 1)
                        assert count == 1 or kind in ("any", "at most one output")

            built(term, source_type).opened_by(check_outputs)

        source.opened_by(from_source)

    check()
    assert any(failed)
    assert not all(failed)
