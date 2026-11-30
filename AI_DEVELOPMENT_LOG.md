# AI Development Log

## Disclosure

OpcodeLens is an AI-generated, human-directed course project developed with
OpenAI Codex under explicit instructor approval. Codex generated the source,
tests, demonstrations, documentation, visualizations, and this log. The human
owner supplied the specification, priorities, authorization, and continuing
milestone approval.

Development was incremental. Each verified milestone was committed and pushed
before the next began.

## Milestones and corrections

### `64f9901` - Project structure and CLI

Added the `src/` layout, CPython 3.13 guard, CLI, project metadata, ignore
rules, and tests. Standard-library `unittest` was chosen because `pytest` was
not installed and no additional test dependency was needed.

### `6ab2ca2` - Recursive discovery

Added compilation, `co_consts` traversal, typed records, disassembly, positions,
stack effects, jumps, exception entries, and terminal output.

Initial error: a test expected a `<listcomp>` code object. CPython 3.13 inlined
the list comprehension. The test was corrected and a generator expression was
added to demonstrate a nested resumable code object. Testing prevented an older
CPython assumption from entering the explanation.

### `871776b` - Closures

Connected captured names to enclosing cell or forwarded-free providers,
distinguished read access from rebinding, and tested forwarding through an
intermediate function.

### `60814d0` - CFGs

Added basic blocks, typed normal and exception edges, loop detection, terminal
output, and DOT. Default `dis` representations contained process-specific
memory addresses for code constants; these were normalized to stable names and
source lines. Exception edges remained deliberately conservative rather than
claiming unsupported precision.

### `06bf58a` - Runtime tracing

Unsuccessful approach: `sys.settrace` with `frame.f_trace_opcodes = True`
reported call, line, and return events on the installed CPython 3.13.7 but no
opcode events. After consulting CPython documentation, the implementation moved
to local `sys.monitoring` instruction events and filtered raise events.

During that change, a variable named `events` accidentally shadowed the trace
event list with `sys.monitoring.events`, causing a `TypeError`. Tests exposed it
immediately and the monitoring namespace was renamed. Cleanup now restores
registrations and `sys.argv` even after exceptions.

### `5520440` - Static/dynamic overlays

Joined static instructions and trace counts by stable identifier and offset.
Added classifications and heat-colored blocks. A label such as `0x unreached`
could look hexadecimal, so it was replaced with explicit `count=0`. Edges were
not colored as executed because edge execution was not directly observed.

### `c0ffb17` - Experiments and integration tests

Added focused examples for closures, control flow, recursion, comprehensions,
generators, and exceptions. Integration tests protect explanatory claims, not
only output strings. Smoke-running documentation found two incorrect manually
copied constant indices in code-object identifiers; the commands were fixed.

### Final documentation and hardening

Added the report, reproducibility script, submission checklist, packaging
instructions, and artifact-generation test. An isolated editable install first
failed under restricted networking because its build environment could not
obtain `setuptools`; an approved network-enabled retry built and installed the
editable package successfully. The installed console entry point was exercised
from outside the repository.

CLI auditing found that missing files and invalid syntax still produced raw
tracebacks. A shared analysis boundary now converts both into concise parser
errors, with regression tests. Output commands also create missing parent
directories.

## Key design decisions

- **Version guard:** reject non-3.13 runtimes instead of producing plausible but
  incorrect output.
- **Immutable records:** analysis stages emit frozen dataclasses consumed by
  every renderer.
- **Exact code-object execution:** trace the already-compiled tree so static and
  runtime identities match without filename/name heuristics.
- **Conservative exception edges:** document an honest over-approximation.
- **Dependency restraint:** core functionality and tests use the standard
  library; Graphviz is optional.

## Codex successes

- Converted a broad specification into independently testable layers.
- Used failing tests and smoke output to discover CPython 3.13 behavior.
- Preserved focused commits and pushed only passing milestones.
- Found reproducibility and presentation problems beyond functional failures.
- Kept examples, tests, and report claims aligned.

## Codex weaknesses and failures

- Initially assumed comprehension behavior from older Python versions.
- Initially selected a familiar tracing API before proving target-version
  opcode behavior.
- Introduced a variable-shadowing error during the tracing redesign.
- Copied two code-object identifiers incorrectly into documentation.
- Graphviz was initially unavailable, so early milestones could validate only
  DOT text. After Graphviz was installed, all four graphs were rendered and
  visually inspected. The review found that a separate legend node wasted
  horizontal space and oversimplified mixed blocks; it was replaced by a graph
  title describing green as reached with no repeated instructions.
- Editable installation initially failed offline because `setuptools` was
  absent. A network-enabled retry in an isolated environment downloaded the
  declared build dependency and verified the installed console entry point.

## Human review recommendations

- Run `SUBMISSION_CHECKLIST.md` on the submission machine.
- Install Graphviz, render every DOT file, and inspect edge routing and labels.
- Rehearse code objects versus frames, cells versus mutable objects, static
  possibility versus dynamic evidence, and conservative exception edges.
- Convert `REPORT.md` to PDF only after adding course-specific title-page and
  citation requirements.
