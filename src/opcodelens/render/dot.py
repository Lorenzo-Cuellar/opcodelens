"""Graphviz DOT rendering for OpcodeLens graphs."""

from __future__ import annotations

from ..cfg import ControlFlowGraph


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

