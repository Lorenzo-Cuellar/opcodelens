# OpcodeLens: Connecting CPython 3.13 Bytecode to Runtime Execution

## Abstract

OpcodeLens is a command-line tool for studying how CPython 3.13 represents and
executes Python programs. It compiles source, recursively discovers code
objects, records instruction and lexical-scope metadata, constructs
control-flow graphs, observes opcode execution, and joins static structure to
one concrete run. The project emphasizes small reproducible experiments and
visual explanations rather than treating disassembly as an unexplained dump.

The implementation demonstrates that nested functions and generator
expressions own code objects, CPython 3.13 inlines ordinary list
comprehensions, closures can share rebound cells and mutable objects, recursion
repeatedly executes one code object through different frames, and a static CFG
contains alternatives that a particular execution may never reach.

## 1. Questions and scope

OpcodeLens answers five linked questions:

1. What code objects and instructions does CPython 3.13 create from source?
2. How are nested scopes and captured variables represented?
3. What control-flow paths are statically possible?
4. Which instructions execute during one run, and how often?
5. How can these layers be shown without losing their relationships?

The scope is intentionally CPython 3.13. Bytecode is not a Python language
standard and should not be generalized across releases without new tests.

## 2. Presentation method

The presentation model was inspired by the experiment-driven approach of *Ruby
Under a Microscope*. No text or diagrams were copied. The relevant method is to
begin with a small program and concrete question, collect observable evidence,
then introduce the internal mechanism needed to explain that evidence.

OpcodeLens uses a consistent progression:

```text
source -> code-object tree -> instructions -> basic blocks -> runtime counts
```

Different structures receive different representations: tables for
instruction properties, parent relationships for lexical scopes, directed
graphs for control flow, and color/count overlays for execution.

## 3. Architecture

The core separates analysis from rendering.

```text
source file
    |
    v
compile + recursive discovery
    |
    +--> metadata / instructions / positions / exception table
    +--> closure relationships
    +--> basic blocks and CFG edges
    |
execute exact compiled code objects with sys.monitoring
    |
    v
join (code-object identifier, instruction offset) to execution count
    |
    +--> terminal reports
    +--> static CFG DOT
    +--> execution-overlay CFG DOT
```

Immutable dataclasses form the boundary between stages. A renderer therefore
cannot change what counts as a basic block, capture, or executed instruction.

### 3.1 Static analysis

`discovery.py` compiles the input once and recursively walks code objects in
`co_consts`. Each object receives a stable identifier containing its parent,
constant index, name, and first source line. The identifier is used across
static analysis and tracing.

`disassembly.py` adapts CPython's `dis` records into project records. It keeps
source ranges, jump destinations, stack effects, and exception entries. Jump
instructions store jump and fall-through stack effects when they differ.
Nested code constants are normalized so reports do not contain process-specific
memory addresses.

### 3.2 Closures

For every free variable, `closures.py` walks outward through the parent chain.
The closest scope declaring the name as a cell is its provider. An intermediate
scope can forward a free variable without creating the original cell. Bytecodes
such as `MAKE_CELL`, `COPY_FREE_VARS`, `LOAD_DEREF`, and `STORE_DEREF` provide
instruction-level evidence.

### 3.3 Control flow

CFG leaders include the first instruction, jump targets, instructions after
jumps or terminators, and exception-range boundaries and handlers. Blocks are
maximal straight-line sequences between leaders. Edges distinguish conditional
taken paths, fall-through, unconditional jumps, loop back-edges, returns,
raises, and exception handlers.

Exception edges are conservative: every block overlapping a protected range is
connected to its handler. This represents possible transfers without claiming
that every instruction in the block necessarily raises.

### 3.4 Runtime observation

OpcodeLens executes the exact root code object retained by static analysis.
This preserves identity for nested constants. CPython 3.13's `sys.monitoring`
API enables instruction events locally for only those code objects. Global
raise events are filtered by the same identities, avoiding OpcodeLens and
standard-library frames.

Observations are keyed by code-object identifier and bytecode offset. Start and
resume events account for corresponding `RESUME` instructions. Monitoring
configuration and `sys.argv` are restored even when the program raises.

### 3.5 Static/dynamic join

Each static instruction receives its observed count, defaulting to zero:

- `unreached`: count 0
- `once`: count 1
- `repeated`: count greater than 1

The execution CFG colors a block gray when none of its instructions ran, green
when the block was reached but no instruction repeated, and orange when any
instruction repeated. A green block may include an instruction skipped within
that block. Edge styling describes static structure; it does not claim an edge
was directly observed.

Representative static and execution-overlay graphs are committed under
`docs/visualizations/` so they can be reviewed directly as SVGs. The artifact
script regenerates the complete working set under `generated/`.

## 4. Experiments and observations

### 4.1 Closures and mutable state

`examples/closure_counter.py` returns a nested counter and history list. Static
analysis identifies `total` and `history` as captures from `make_counter`.
`STORE_DEREF total` shows rebinding of the captured integer. The history list is
not rebound; `LOAD_DEREF history` retrieves the shared object and an ordinary
method call mutates it. This separates changing a cell's reference from
mutating an object reached through a cell.

### 4.2 Branches and loops

`examples/control_flow.py` selects direct or weighted calculation from a
program argument. Both alternatives appear in the CFG. Comparing `fast` and
`slow` produces different count maps, while loop headers and bodies repeat in
both. One run is evidence about an execution, not proof that unreached code is
dead for every input.

### 4.3 Recursion

`examples/recursion.py` calls `factorial` five times while calculating
`factorial(5)`. Discovery reports one `factorial` code object; tracing reports
five start events for its identifier. This shows the distinction between a code
object and the multiple frames executing it.

### 4.4 Comprehensions and generators

The initial expectation was that each comprehension would appear as a nested
code object. Tests corrected that assumption. CPython 3.13 inlines the list
comprehension in `build_values`, visible through loop and `LIST_APPEND`
instructions in the containing function. The generator expression retains a
`<genexpr>` code object because it must suspend and resume. Runtime events show
its yields and resumptions.

### 4.5 Exceptions

`examples/exceptions.py` calls one division function with valid and zero
denominators. The exception table and CFG contain handler possibilities for
both calls. Only the failing call produces an observed `ZeroDivisionError`.
This connects a static protected range to runtime evidence without equating
them.

## 5. Validation

The standard-library test suite covers recursive discovery, metadata, source
positions, jump targets, stack effects, exception tables, direct and forwarded
captures, CFG edges, deterministic DOT, loops, recursion, generators, handled
and uncaught exceptions, all execution classifications, every example's claims,
and reproducible artifact generation.

```console
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 -m compileall -q src tests examples scripts
git diff --check
PYTHONPATH=src python3 scripts/generate_artifacts.py
```

## 6. Limitations and threats to validity

- Only CPython 3.13 is supported.
- `trace` and `compare` execute input with user permissions; this is not a
  sandbox.
- Exception edges are a block-level conservative approximation.
- Counts describe one input and environment, not all possible runs.
- C-level implementation activity is outside the code-object trace.
- Inline caches are omitted with `show_caches=False` to present logical
  instructions.
- DOT was tested as text and rendered to SVG with Graphviz 16.1.2. Visual
  inspection confirmed readable labels, visible arrowheads, distinct loop and
  exception styling, and no clipped or overlapping graph content.
- Runtime-created code from `exec` or dynamic compilation is outside the
  original static tree and current scope.

## 7. AI-assisted development

OpenAI Codex generated the implementation, tests, examples, visualizations, and
documents under human direction and explicit course authorization. The commit
history preserves milestones. `AI_DEVELOPMENT_LOG.md` records design choices,
incorrect assumptions, failed approaches, and corrections. Final technical
claims are tied to tests or reproducible commands.

## 8. Conclusion

OpcodeLens makes a mature implementation approachable by joining layers often
inspected separately. Its important output is not disassembly alone, but the
relationship among lexical structure, control flow, and observed execution.
The work also demonstrates why version specificity matters: CPython 3.13's
inlined comprehensions and monitoring behavior contradicted plausible initial
assumptions and changed the design.

The project meets its core goals of static analysis, recursive scope and
closure analysis, CFGs, opcode tracing, static/dynamic comparison, DOT output,
examples, and automated tests. JSON output and exhaustive dynamic-code handling
remain stretch goals rather than prerequisites for the central argument.

## References

- Python Software Foundation. *Python 3.13 Library Reference*: `dis`, code
  objects, and `sys.monitoring`.
- Shaughnessy, Pat. *Ruby Under a Microscope*. No Starch Press, 2013. Consulted
  for presentation strategy, not copied content.
