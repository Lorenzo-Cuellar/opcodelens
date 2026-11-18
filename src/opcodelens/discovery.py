"""Compilation and recursive code-object discovery."""

from __future__ import annotations

from pathlib import Path
from types import CodeType

from .disassembly import code_metadata, exception_entries_for, instructions_for
from .model import CodeObjectInfo, ProgramAnalysis


def compile_source(source: str, filename: str) -> CodeType:
    """Compile source using the active CPython 3.13 interpreter."""

    return compile(source, filename, "exec", dont_inherit=True)


def _walk_code_objects(
    code: CodeType,
    *,
    identifier: str,
    parent_identifier: str | None,
    constant_index: int | None,
) -> list[CodeObjectInfo]:
    current = CodeObjectInfo(
        identifier=identifier,
        parent_identifier=parent_identifier,
        constant_index=constant_index,
        metadata=code_metadata(code),
        instructions=instructions_for(code),
        exception_entries=exception_entries_for(code),
        code=code,
    )
    result = [current]
    for index, constant in enumerate(code.co_consts):
        if not isinstance(constant, CodeType):
            continue
        child_identifier = f"{identifier}/{index}:{constant.co_name}@{constant.co_firstlineno}"
        result.extend(
            _walk_code_objects(
                constant,
                identifier=child_identifier,
                parent_identifier=identifier,
                constant_index=index,
            )
        )
    return result


def analyze_source(source: str, filename: str = "<string>") -> ProgramAnalysis:
    """Compile and recursively analyze every code object in *source*."""

    root = compile_source(source, filename)
    objects = _walk_code_objects(
        root,
        identifier="module",
        parent_identifier=None,
        constant_index=None,
    )
    return ProgramAnalysis(Path(filename), source, tuple(objects))


def analyze_file(path: str | Path) -> ProgramAnalysis:
    """Read, compile, and recursively analyze a UTF-8 Python source file."""

    source_path = Path(path).resolve()
    source = source_path.read_text(encoding="utf-8")
    return analyze_source(source, str(source_path))

