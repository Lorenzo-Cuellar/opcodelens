"""Graphviz DOT rendering for OpcodeLens graphs."""

from __future__ import annotations

from ..cfg import ControlFlowGraph
from ..comparison import ExecutionComparison, instructions_for_code


def _quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def render_cfg_dot(graph: ControlFlowGraph) -> str:
    """Render one control-flow graph as standalone Graphviz DOT."""

    lines = ["digraph cfg {", "  rankdir=TB;", "  node [shape=box, fontname=monospace];"]
    for block in graph.blocks:
        body = [f"{block.identifier} [{block.start_offset}..{block.end_offset}]"]
        body.extend(
            f"{instruction.offset}: {instruction.opname} {instruction.arg_repr}".rstrip()
            for instruction in block.instructions
        )
        lines.append(f"  {block.identifier} [label={_quote(chr(10).join(body))}];")
    for edge in graph.edges:
        if edge.target is None:
            exit_id = f"exit_{edge.source}_{edge.kind}"
            lines.append(f"  {exit_id} [label={_quote(edge.kind)}, shape=oval];")
            target = exit_id
        else:
            target = edge.target
        attributes = [f"label={_quote(edge.label)}"]
        if edge.kind == "exception":
            attributes.extend(["color=red", "style=dashed"])
        elif edge.is_back_edge:
            attributes.extend(["color=blue", "penwidth=2"])
        lines.append(f"  {edge.source} -> {target} [{', '.join(attributes)}];")
    lines.append("}")
    return "\n".join(lines) + "\n"


def render_execution_cfg_dot(
    graph: ControlFlowGraph, comparison: ExecutionComparison
) -> str:
    """Render a CFG whose blocks and instructions carry execution counts."""

    compared = {
        item.instruction.offset: item
        for item in instructions_for_code(comparison, graph.code_identifier)
    }
    if not compared and graph.blocks:
        raise ValueError(f"comparison does not contain {graph.code_identifier}")
    lines = [
        "digraph cfg_execution {",
        "  rankdir=TB;",
        "  graph [labelloc=t, label=\"Execution colors: gray = unreached; "
        "green = reached (no repeats); orange = repeated\"];",
        "  node [shape=box, style=filled, fontname=monospace];",
    ]
    for block in graph.blocks:
        observed = [compared[item.offset] for item in block.instructions]
        counts = [item.count for item in observed]
        if not any(counts):
            color = "#e5e7eb"
        elif max(counts) == 1:
            color = "#dcfce7"
        else:
            color = "#fed7aa"
        body = [f"{block.identifier} [{block.start_offset}..{block.end_offset}]"]
        body.extend(
            f"[count={item.count} {item.status}] {item.instruction.offset}: "
            f"{item.instruction.opname} {item.instruction.arg_repr}".rstrip()
            for item in observed
        )
        lines.append(
            f"  {block.identifier} [fillcolor={_quote(color)}, "
            f"label={_quote(chr(10).join(body))}];"
        )
    for edge in graph.edges:
        if edge.target is None:
            exit_id = f"exit_{edge.source}_{edge.kind}"
            lines.append(f"  {exit_id} [label={_quote(edge.kind)}, shape=oval, fillcolor=white];")
            target = exit_id
        else:
            target = edge.target
        attributes = [f"label={_quote(edge.label)}"]
        if edge.kind == "exception":
            attributes.extend(["color=red", "style=dashed"])
        elif edge.is_back_edge:
            attributes.extend(["color=blue", "penwidth=2"])
        lines.append(f"  {edge.source} -> {target} [{', '.join(attributes)}];")
    lines.append("}")
    return "\n".join(lines) + "\n"
