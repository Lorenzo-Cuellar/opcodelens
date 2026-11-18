"""Lexical-scope and closure relationship analysis."""

from __future__ import annotations

from dataclasses import dataclass

from .model import CodeObjectInfo, ProgramAnalysis


CLOSURE_OPNAMES = frozenset(
    {
        "MAKE_CELL",
        "COPY_FREE_VARS",
        "LOAD_CLOSURE",
        "LOAD_DEREF",
        "STORE_DEREF",
        "DELETE_DEREF",
    }
)


@dataclass(frozen=True, slots=True)
class ClosureCapture:
    """One free variable captured from an enclosing lexical scope."""

    variable: str
    consumer_identifier: str
    provider_identifier: str | None
    provider_kind: str
    access_opnames: tuple[str, ...]


def _ancestors(
    code_object: CodeObjectInfo, by_identifier: dict[str, CodeObjectInfo]
) -> list[CodeObjectInfo]:
    result: list[CodeObjectInfo] = []
    parent = code_object.parent_identifier
    while parent is not None:
        item = by_identifier[parent]
        result.append(item)
        parent = item.parent_identifier
    return result


def analyze_closures(analysis: ProgramAnalysis) -> tuple[ClosureCapture, ...]:
    """Relate every free variable to the closest enclosing provider."""

    by_identifier = {item.identifier: item for item in analysis.code_objects}
    captures: list[ClosureCapture] = []
    for consumer in analysis.code_objects:
        for variable in consumer.metadata.free_variables:
            provider = None
            provider_kind = "unresolved"
            for ancestor in _ancestors(consumer, by_identifier):
                if variable in ancestor.metadata.cell_variables:
                    provider = ancestor
                    provider_kind = "cell"
                    break
                if variable in ancestor.metadata.free_variables:
                    provider = ancestor
                    provider_kind = "forwarded-free"
                    break
            accesses = tuple(
                instruction.opname
                for instruction in consumer.instructions
                if instruction.opname in CLOSURE_OPNAMES
                and (instruction.arg_value == variable or instruction.opname == "COPY_FREE_VARS")
            )
            captures.append(
                ClosureCapture(
                    variable=variable,
                    consumer_identifier=consumer.identifier,
                    provider_identifier=provider.identifier if provider else None,
                    provider_kind=provider_kind,
                    access_opnames=accesses,
                )
            )
    return tuple(captures)


def closure_instructions(code_object: CodeObjectInfo):
    """Return the closure-related instructions in one code object."""

    return tuple(
        instruction
        for instruction in code_object.instructions
        if instruction.opname in CLOSURE_OPNAMES
    )

