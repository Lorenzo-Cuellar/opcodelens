"""Human-readable terminal rendering for static analyses."""

from __future__ import annotations

from . import _format
from ..closures import analyze_closures, closure_instructions
from ..cfg import ControlFlowGraph
from ..comparison import ExecutionComparison, instructions_for_code
from ..model import CodeObjectInfo, ProgramAnalysis
from ..tracing import TraceResult


def _render_code_object(code_object: CodeObjectInfo) -> list[str]:
    meta = code_object.metadata
    lines = [
        f"\n[{code_object.identifier}] {meta.qualname}",
        f"  line={meta.first_line} args={meta.arg_count} locals={meta.local_count} "
        f"stack={meta.stack_size}",
        f"  free={_format.names(meta.free_variables)} cell={_format.names(meta.cell_variables)}",
        "  offset  line:col  target  effect  instruction",
    ]
    for instruction in code_object.instructions:
        position = instruction.position
        location = (
            f"{position.line}:{position.column if position.column is not None else '-'}"
            if position.line is not None
            else "-"
        )
        target = str(instruction.jump_target) if instruction.jump_target is not None else "-"
        marker = ">>" if instruction.is_jump_target else "  "
        argument = f" {instruction.arg_repr}" if instruction.arg_repr else ""
        lines.append(
            f"  {marker} {instruction.offset:>4}  {location:<9} {target:>6} "
            f"{instruction.stack_effect:>7}  {instruction.opname}{argument}"
        )
    if code_object.exception_entries:
        lines.append("  exception table:")
        for entry in code_object.exception_entries:
            lines.append(
                f"    [{entry.start}, {entry.end}) -> {entry.target} "
                f"depth={entry.depth} lasti={entry.lasti}"
            )
    return lines


def render_analysis(analysis: ProgramAnalysis) -> str:
    """Render a complete recursive static analysis."""

    lines = [
        f"File: {analysis.source_path}",
        f"Code objects: {len(analysis.code_objects)}",
    ]
    for code_object in analysis.code_objects:
        lines.extend(_render_code_object(code_object))
    return "\n".join(lines)


def render_closures(analysis: ProgramAnalysis) -> str:
    """Render cell creation, captures, and closure bytecode operations."""

    lines = [f"Closure analysis: {analysis.source_path}"]
    captures = analyze_closures(analysis)
    if not captures:
        lines.append("No captured variables.")
    for capture in captures:
        provider = capture.provider_identifier or "<unresolved>"
        operations = ", ".join(capture.access_opnames) or "none"
        lines.append(
            f"{provider} --[{capture.variable}; {capture.provider_kind}]--> "
            f"{capture.consumer_identifier} ({operations})"
        )
    lines.append("\nClosure instructions by code object:")
    for code_object in analysis.code_objects:
        instructions = closure_instructions(code_object)
        if not instructions:
            continue
        rendered = ", ".join(
            f"{item.offset}:{item.opname} {item.arg_repr}".rstrip() for item in instructions
        )
        lines.append(f"  {code_object.identifier}: {rendered}")
    return "\n".join(lines)


def render_cfg(graph: ControlFlowGraph) -> str:
    """Render a compact basic-block and edge listing."""

    lines = [f"CFG: {graph.code_identifier}"]
    for block in graph.blocks:
        operations = ", ".join(item.opname for item in block.instructions)
        lines.append(f"  {block.identifier} [{block.start_offset}..{block.end_offset}]: {operations}")
    lines.append("Edges:")
    for edge in graph.edges:
        target = edge.target or "EXIT"
        loop = " loop" if edge.is_back_edge else ""
        lines.append(f"  {edge.source} -> {target}: {edge.kind}/{edge.label}{loop}")
    return "\n".join(lines)


def render_trace(result: TraceResult, *, include_opcodes: bool = False) -> str:
    """Render dynamic events and per-instruction execution counts."""

    lines = ["Runtime trace:"]
    for event in result.events:
        if event.kind == "opcode" and not include_opcodes:
            continue
        operation = f" {event.opname}" if event.opname else ""
        detail = f" ({event.detail})" if event.detail else ""
        lines.append(
            f"  {event.sequence:>4} {event.kind:<9} "
            f"{event.code_identifier}@{event.offset}{operation}{detail}"
        )
    lines.append("Opcode counts:")
    for count in result.opcode_counts:
        lines.append(f"  {count.code_identifier}@{count.offset}: {count.count}")
    if result.uncaught_exception:
        lines.append(f"Uncaught: {result.uncaught_exception}")
    return "\n".join(lines)


def render_comparison(
    comparison: ExecutionComparison, *, code_identifier: str | None = None
) -> str:
    """Render static instructions beside observed execution counts."""

    selected = (
        instructions_for_code(comparison, code_identifier)
        if code_identifier is not None
        else comparison.instructions
    )
    if code_identifier is not None and not selected:
        raise ValueError(f"unknown code object: {code_identifier}")
    lines = ["Static versus dynamic execution:"]
    current: str | None = None
    totals = {"unreached": 0, "once": 0, "repeated": 0}
    for item in selected:
        totals[item.status] += 1
        if item.code_identifier != current:
            current = item.code_identifier
            lines.extend(
                [
                    f"\n[{current}]",
                    "  count  status     offset  line:col  instruction",
                ]
            )
        position = item.instruction.position
        location = (
            f"{position.line}:{position.column if position.column is not None else '-'}"
            if position.line is not None
            else "-"
        )
        argument = f" {item.instruction.arg_repr}" if item.instruction.arg_repr else ""
        lines.append(
            f"  {item.count:>5}  {item.status:<10} {item.instruction.offset:>6}  "
            f"{location:<9} {item.instruction.opname}{argument}"
        )
    lines.append(
        "\nSummary: "
        f"unreached={totals['unreached']} once={totals['once']} "
        f"repeated={totals['repeated']}"
    )
    if comparison.trace.uncaught_exception:
        lines.append(f"Uncaught: {comparison.trace.uncaught_exception}")
    return "\n".join(lines)
