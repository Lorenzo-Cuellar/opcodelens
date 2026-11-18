"""Convert CPython disassembly details into stable analysis records."""

from __future__ import annotations

import dis
from types import CodeType

from .model import CodeMetadata, ExceptionEntry, InstructionInfo, SourcePosition


def _argument_repr(instruction: dis.Instruction) -> str:
    """Return a deterministic argument representation for reports."""

    if isinstance(instruction.argval, CodeType):
        nested = instruction.argval
        return f"<code object {nested.co_qualname} at line {nested.co_firstlineno}>"
    return instruction.argrepr


def code_metadata(code: CodeType) -> CodeMetadata:
    """Extract metadata relevant to bytecode and lexical-scope analysis."""

    return CodeMetadata(
        name=code.co_name,
        qualname=code.co_qualname,
        filename=code.co_filename,
        first_line=code.co_firstlineno,
        flags=code.co_flags,
        arg_count=code.co_argcount,
        positional_only_arg_count=code.co_posonlyargcount,
        keyword_only_arg_count=code.co_kwonlyargcount,
        local_count=code.co_nlocals,
        stack_size=code.co_stacksize,
        variable_names=code.co_varnames,
        names=code.co_names,
        free_variables=code.co_freevars,
        cell_variables=code.co_cellvars,
    )


def _stack_effects(instruction: dis.Instruction) -> tuple[int, int | None, int | None]:
    args = (instruction.opcode,) if instruction.arg is None else (instruction.opcode, instruction.arg)
    if instruction.opcode in dis.hasjump:
        jumped = dis.stack_effect(*args, jump=True)
        fallthrough = dis.stack_effect(*args, jump=False)
        return max(jumped, fallthrough), jumped, fallthrough
    return dis.stack_effect(*args), None, None


def instructions_for(code: CodeType) -> tuple[InstructionInfo, ...]:
    """Disassemble *code*, omitting inline cache pseudo-instructions."""

    result: list[InstructionInfo] = []
    for instruction in dis.get_instructions(code, show_caches=False):
        effect, jumped, fallthrough = _stack_effects(instruction)
        position = instruction.positions
        jump_target = (
            instruction.argval
            if instruction.opcode in dis.hasjump and isinstance(instruction.argval, int)
            else None
        )
        result.append(
            InstructionInfo(
                offset=instruction.offset,
                opname=instruction.opname,
                opcode=instruction.opcode,
                arg=instruction.arg,
                arg_value=instruction.argval,
                arg_repr=_argument_repr(instruction),
                is_jump_target=bool(instruction.label),
                jump_target=jump_target,
                stack_effect=effect,
                stack_effect_jump=jumped,
                stack_effect_fallthrough=fallthrough,
                position=SourcePosition(
                    line=position.lineno,
                    end_line=position.end_lineno,
                    column=position.col_offset,
                    end_column=position.end_col_offset,
                ),
            )
        )
    return tuple(result)


def exception_entries_for(code: CodeType) -> tuple[ExceptionEntry, ...]:
    """Decode CPython's zero-cost exception table for *code*."""

    return tuple(
        ExceptionEntry(entry.start, entry.end, entry.target, entry.depth, entry.lasti)
        for entry in dis.Bytecode(code).exception_entries
    )
