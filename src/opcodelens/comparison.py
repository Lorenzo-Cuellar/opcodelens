"""Join static bytecode structure with observed runtime execution."""

from __future__ import annotations

from dataclasses import dataclass

from .model import InstructionInfo, ProgramAnalysis
from .tracing import TraceResult


@dataclass(frozen=True, slots=True)
class InstructionExecution:
    """Static instruction data annotated with one run's execution count."""

    code_identifier: str
    instruction: InstructionInfo
    count: int
    status: str


@dataclass(frozen=True, slots=True)
class ExecutionComparison:
    """Static-to-dynamic instruction comparison for a whole program."""

    analysis: ProgramAnalysis
    trace: TraceResult
    instructions: tuple[InstructionExecution, ...]


def _status(count: int) -> str:
    if count == 0:
        return "unreached"
    if count == 1:
        return "once"
    return "repeated"


def compare_execution(
    analysis: ProgramAnalysis, trace: TraceResult
) -> ExecutionComparison:
    """Annotate all static instructions with counts from *trace*."""

    counts = {
        (item.code_identifier, item.offset): item.count
        for item in trace.opcode_counts
    }
    instructions = tuple(
        InstructionExecution(
            code_identifier=code_object.identifier,
            instruction=instruction,
            count=counts.get((code_object.identifier, instruction.offset), 0),
            status=_status(counts.get((code_object.identifier, instruction.offset), 0)),
        )
        for code_object in analysis.code_objects
        for instruction in code_object.instructions
    )
    return ExecutionComparison(analysis, trace, instructions)


def instructions_for_code(
    comparison: ExecutionComparison, code_identifier: str
) -> tuple[InstructionExecution, ...]:
    """Return compared instructions belonging to one code object."""

    return tuple(
        item
        for item in comparison.instructions
        if item.code_identifier == code_identifier
    )

