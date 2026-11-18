"""Typed, renderer-independent records used by OpcodeLens."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import CodeType


@dataclass(frozen=True, slots=True)
class SourcePosition:
    """A source range associated with one bytecode instruction."""

    line: int | None
    end_line: int | None
    column: int | None
    end_column: int | None


@dataclass(frozen=True, slots=True)
class InstructionInfo:
    """Static properties of a single logical bytecode instruction."""

    offset: int
    opname: str
    opcode: int
    arg: int | None
    arg_value: object
    arg_repr: str
    is_jump_target: bool
    jump_target: int | None
    stack_effect: int
    stack_effect_jump: int | None
    stack_effect_fallthrough: int | None
    position: SourcePosition


@dataclass(frozen=True, slots=True)
class ExceptionEntry:
    """A protected bytecode range and its exception handler."""

    start: int
    end: int
    target: int
    depth: int
    lasti: bool


@dataclass(frozen=True, slots=True)
class CodeMetadata:
    """Selected fields from a CPython code object."""

    name: str
    qualname: str
    filename: str
    first_line: int
    flags: int
    arg_count: int
    positional_only_arg_count: int
    keyword_only_arg_count: int
    local_count: int
    stack_size: int
    variable_names: tuple[str, ...]
    names: tuple[str, ...]
    free_variables: tuple[str, ...]
    cell_variables: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CodeObjectInfo:
    """A discovered code object and its static disassembly."""

    identifier: str
    parent_identifier: str | None
    constant_index: int | None
    metadata: CodeMetadata
    instructions: tuple[InstructionInfo, ...]
    exception_entries: tuple[ExceptionEntry, ...]
    code: CodeType


@dataclass(frozen=True, slots=True)
class ProgramAnalysis:
    """Complete recursive static analysis for one source file."""

    source_path: Path
    source: str
    code_objects: tuple[CodeObjectInfo, ...]

