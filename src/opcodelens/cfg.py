"""Basic-block and control-flow graph construction for CPython 3.13."""

from __future__ import annotations

import dis
from dataclasses import dataclass

from .model import CodeObjectInfo, InstructionInfo


@dataclass(frozen=True, slots=True)
class BasicBlock:
    """A maximal straight-line sequence of logical instructions."""

    identifier: str
    start_offset: int
    end_offset: int
    instructions: tuple[InstructionInfo, ...]


@dataclass(frozen=True, slots=True)
class ControlFlowEdge:
    """A normal, exceptional, or terminating transfer of control."""

    source: str
    target: str | None
    kind: str
    label: str
    is_back_edge: bool = False


@dataclass(frozen=True, slots=True)
class ControlFlowGraph:
    """The basic blocks and directed edges for one code object."""

    code_identifier: str
    blocks: tuple[BasicBlock, ...]
    edges: tuple[ControlFlowEdge, ...]


_RETURN_OPS = frozenset({"RETURN_VALUE", "RETURN_CONST"})
_RAISE_OPS = frozenset({"RAISE_VARARGS", "RERAISE"})


def _is_unconditional_jump(instruction: InstructionInfo) -> bool:
    return instruction.opcode in dis.hasjump and (
        instruction.opname.startswith("JUMP") and "IF" not in instruction.opname
    )


def _is_terminator(instruction: InstructionInfo) -> bool:
    return instruction.opname in _RETURN_OPS | _RAISE_OPS


def _leaders(code_object: CodeObjectInfo) -> set[int]:
    instructions = code_object.instructions
    if not instructions:
        return set()
    offsets = {instruction.offset for instruction in instructions}
    leaders = {instructions[0].offset}
    for index, instruction in enumerate(instructions):
        if instruction.jump_target in offsets:
            leaders.add(instruction.jump_target)
        if (instruction.opcode in dis.hasjump or _is_terminator(instruction)) and index + 1 < len(instructions):
            leaders.add(instructions[index + 1].offset)
    for entry in code_object.exception_entries:
        for boundary in (entry.start, entry.end, entry.target):
            if boundary in offsets:
                leaders.add(boundary)
    return leaders


def _build_blocks(code_object: CodeObjectInfo) -> tuple[BasicBlock, ...]:
    leaders = _leaders(code_object)
    groups: list[list[InstructionInfo]] = []
    current: list[InstructionInfo] = []
    for instruction in code_object.instructions:
        if instruction.offset in leaders and current:
            groups.append(current)
            current = []
        current.append(instruction)
    if current:
        groups.append(current)
    return tuple(
        BasicBlock(
            identifier=f"B{group[0].offset}",
            start_offset=group[0].offset,
            end_offset=group[-1].offset,
            instructions=tuple(group),
        )
        for group in groups
    )


def build_cfg(code_object: CodeObjectInfo) -> ControlFlowGraph:
    """Build a CFG from logical instructions and the exception table."""

    blocks = _build_blocks(code_object)
    by_start = {block.start_offset: block for block in blocks}
    edges: list[ControlFlowEdge] = []

    def add(source: BasicBlock, target: BasicBlock | None, kind: str, label: str) -> None:
        edge = ControlFlowEdge(
            source=source.identifier,
            target=target.identifier if target else None,
            kind=kind,
            label=label,
            is_back_edge=bool(target and target.start_offset <= source.start_offset),
        )
        if edge not in edges:
            edges.append(edge)

    for index, block in enumerate(blocks):
        last = block.instructions[-1]
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        target = by_start.get(last.jump_target) if last.jump_target is not None else None
        if last.opname in _RETURN_OPS:
            add(block, None, "return", last.opname.lower())
        elif last.opname in _RAISE_OPS:
            add(block, None, "raise", last.opname.lower())
        elif _is_unconditional_jump(last):
            add(block, target, "jump", "jump")
        elif last.opcode in dis.hasjump:
            add(block, target, "conditional", "taken")
            if following is not None:
                add(block, following, "fallthrough", "not taken")
        elif following is not None:
            add(block, following, "fallthrough", "next")

    for entry in code_object.exception_entries:
        handler = by_start.get(entry.target)
        if handler is None:
            continue
        for block in blocks:
            if block.start_offset < entry.end and block.end_offset >= entry.start:
                add(block, handler, "exception", f"exception depth={entry.depth}")

    return ControlFlowGraph(code_object.identifier, blocks, tuple(edges))


def build_cfgs(code_objects: tuple[CodeObjectInfo, ...]) -> tuple[ControlFlowGraph, ...]:
    """Build CFGs for all discovered code objects."""

    return tuple(build_cfg(code_object) for code_object in code_objects)

