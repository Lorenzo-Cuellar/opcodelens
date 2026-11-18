"""Opcode-level runtime tracing for analyzed CPython 3.13 programs."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from types import CodeType
from typing import Any

from .model import ProgramAnalysis


@dataclass(frozen=True, slots=True)
class TraceEvent:
    """An observed call, return, exception, or opcode event."""

    sequence: int
    kind: str
    code_identifier: str
    offset: int
    opname: str | None
    detail: str


@dataclass(frozen=True, slots=True)
class OpcodeCount:
    """The number of times one static instruction offset executed."""

    code_identifier: str
    offset: int
    count: int


@dataclass(frozen=True, slots=True)
class TraceResult:
    """All observations from one execution of an analyzed program."""

    events: tuple[TraceEvent, ...]
    opcode_counts: tuple[OpcodeCount, ...]
    uncaught_exception: str | None


def _safe_repr(value: object, limit: int = 120) -> str:
    """Represent a traced value compactly, tolerating broken ``repr`` methods."""

    try:
        rendered = repr(value)
    except Exception as error:  # pragma: no cover - deliberately defensive
        rendered = f"<repr failed: {type(error).__name__}>"
    return rendered if len(rendered) <= limit else rendered[: limit - 3] + "..."


def trace_analysis(
    analysis: ProgramAnalysis,
    *,
    argv: tuple[str, ...] = (),
    globals_dict: dict[str, Any] | None = None,
) -> TraceResult:
    """Execute and trace the exact code-object tree held by *analysis*.

    Only frames whose code objects were discovered during static analysis are
    traced. An unhandled program exception is recorded instead of escaping so
    the partial execution remains inspectable.
    """

    identifiers = {id(item.code): item.identifier for item in analysis.code_objects}
    opnames = {
        (item.identifier, instruction.offset): instruction.opname
        for item in analysis.code_objects
        for instruction in item.instructions
    }
    events: list[TraceEvent] = []
    counts: dict[tuple[str, int], int] = {}

    def record(kind: str, identifier: str, offset: int, detail: str = "") -> None:
        events.append(
            TraceEvent(
                sequence=len(events),
                kind=kind,
                code_identifier=identifier,
                offset=offset,
                opname=opnames.get((identifier, offset)),
                detail=detail,
            )
        )

    def identifier_for(code: CodeType) -> str | None:
        return identifiers.get(id(code))

    def count_instruction(identifier: str, offset: int) -> None:
        key = (identifier, offset)
        counts[key] = counts.get(key, 0) + 1

    def on_start(code: CodeType, offset: int) -> None:
        if identifier := identifier_for(code):
            count_instruction(identifier, offset)
            record("call", identifier, offset)

    def on_resume(code: CodeType, offset: int) -> None:
        if identifier := identifier_for(code):
            count_instruction(identifier, offset)
            record("resume", identifier, offset)

    def on_instruction(code: CodeType, offset: int) -> None:
        if identifier := identifier_for(code):
            count_instruction(identifier, offset)
            record("opcode", identifier, offset)

    def on_return(code: CodeType, offset: int, value: object) -> None:
        if identifier := identifier_for(code):
            record("return", identifier, offset, _safe_repr(value))

    def on_yield(code: CodeType, offset: int, value: object) -> None:
        if identifier := identifier_for(code):
            record("yield", identifier, offset, _safe_repr(value))

    def on_raise(code: CodeType, offset: int, exception: BaseException) -> None:
        if identifier := identifier_for(code):
            record(
                "exception",
                identifier,
                offset,
                f"{type(exception).__name__}: {exception}",
            )

    namespace: dict[str, Any] = {
        "__name__": "__main__",
        "__file__": str(analysis.source_path),
        "__package__": None,
    }
    if globals_dict:
        namespace.update(globals_dict)

    previous_argv = sys.argv
    uncaught: str | None = None
    monitoring = sys.monitoring
    tool_id = next(
        (candidate for candidate in (3, 4, 0, 1, 2, 5) if monitoring.get_tool(candidate) is None),
        None,
    )
    if tool_id is None:
        raise RuntimeError("no sys.monitoring tool identifier is available")
    monitoring_events = monitoring.events
    callbacks = {
        monitoring_events.PY_START: on_start,
        monitoring_events.PY_RESUME: on_resume,
        monitoring_events.INSTRUCTION: on_instruction,
        monitoring_events.PY_RETURN: on_return,
        monitoring_events.PY_YIELD: on_yield,
        monitoring_events.RAISE: on_raise,
    }
    local_event_set = (
        monitoring_events.PY_START
        | monitoring_events.PY_RESUME
        | monitoring_events.INSTRUCTION
        | monitoring_events.PY_RETURN
        | monitoring_events.PY_YIELD
    )
    try:
        monitoring.use_tool_id(tool_id, "OpcodeLens")
        for event, callback in callbacks.items():
            monitoring.register_callback(tool_id, event, callback)
        monitoring.set_events(tool_id, monitoring_events.RAISE)
        for code_object in analysis.code_objects:
            monitoring.set_local_events(tool_id, code_object.code, local_event_set)
        sys.argv = [str(analysis.source_path), *argv]
        exec(analysis.code_objects[0].code, namespace, namespace)
    except KeyboardInterrupt:
        raise
    except BaseException as error:
        uncaught = f"{type(error).__name__}: {error}"
    finally:
        sys.argv = previous_argv
        for code_object in analysis.code_objects:
            monitoring.set_local_events(tool_id, code_object.code, monitoring_events.NO_EVENTS)
        monitoring.set_events(tool_id, monitoring_events.NO_EVENTS)
        for event in callbacks:
            monitoring.register_callback(tool_id, event, None)
        monitoring.free_tool_id(tool_id)

    ordered_counts = tuple(
        OpcodeCount(identifier, offset, count)
        for (identifier, offset), count in sorted(counts.items())
    )
    return TraceResult(tuple(events), ordered_counts, uncaught)
