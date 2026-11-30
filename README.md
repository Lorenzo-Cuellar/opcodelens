# OpcodeLens

OpcodeLens is a command-line laboratory for exploring CPython 3.13 bytecode.
It connects Python source, recursively discovered code objects, lexical
closures, bytecode instructions, control-flow graphs, and opcode-level runtime
observations.

The project deliberately targets **CPython 3.13 only**. Bytecode is an
implementation detail and differs across Python releases and implementations.

## Capabilities

- Recursively discover functions, lambdas, generators, and nested code objects.
- Report metadata, instructions, source positions, jumps, stack effects, and
  exception-table entries.
- Connect free variables to enclosing cell or forwarded-free providers.
- Build basic blocks and conditional, fall-through, jump, loop, return, raise,
  and exception edges.
- Observe calls, returns, exceptions, yields/resumes, and instructions with
  CPython 3.13's `sys.monitoring` API.
- Classify instructions as unreached, executed once, or repeated.
- Produce terminal reports and Graphviz DOT CFGs with execution overlays.

## Requirements

- CPython 3.13 (tested with 3.13.7)
- Graphviz is optional and only needed to convert DOT to SVG or PDF
- No third-party runtime Python packages

OpcodeLens refuses other Python versions rather than silently misdescribing a
different bytecode format.

## Running from a clone

The verified development workflow needs no installation:

```console
export PYTHONPATH=src
python3 -m opcodelens version
python3 -m unittest discover -s tests -v
```

A conventional editable installation is supported when build tooling is
available:

```console
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
opcodelens version
```

The isolated editable-install test downloaded the declared `setuptools` build
dependency and successfully exercised the installed `opcodelens` entry point.

## CLI tour

```console
# Static code objects and instructions
python3 -m opcodelens inspect examples/comprehensions.py

# Closure providers, captures, and access bytecodes
python3 -m opcodelens closures examples/closure_counter.py

# Terminal CFG and DOT CFG
python3 -m opcodelens cfg examples/control_flow.py \
  --code 'module/4:classify@8'
python3 -m opcodelens cfg examples/control_flow.py \
  --code 'module/4:classify@8' --format dot \
  --output generated/control-flow.dot

# Aggregate trace and full opcode event stream
python3 -m opcodelens trace examples/recursion.py
python3 -m opcodelens trace --events examples/recursion.py

# Compare two runs through the same static program
python3 -m opcodelens compare examples/control_flow.py fast
python3 -m opcodelens compare examples/control_flow.py slow
python3 -m opcodelens compare examples/control_flow.py \
  --code 'module/4:classify@8' --format dot \
  --output generated/control-flow-execution.dot fast
```

Use `--` before program arguments that resemble OpcodeLens options.

> **Safety:** `trace` and `compare` execute the input file. Analyze only code
> you trust, with the same caution used when running it directly.

## Visualizations and reproducibility

Execution CFGs use gray for unreached blocks, green for reached blocks with no
repeated instructions, and orange when at least one instruction repeated. Blue
edges are loop back-edges; dashed red edges are potential exception transfers.

Generate all demonstration text and DOT artifacts:

```console
PYTHONPATH=src python3 scripts/generate_artifacts.py
```

Artifacts go to the ignored `generated/` directory. With Graphviz installed:

```console
for file in generated/*.dot; do dot -Tsvg "$file" -o "${file%.dot}.svg"; done
```

[`examples/README.md`](examples/README.md) presents each example as an
experiment with a question, command, and expected observation.

The reviewed [visualization gallery](docs/visualizations/README.md) includes
committed static and execution-overlay DOT/SVG graphs that can be viewed
directly on GitHub.

## Architecture

| Module | Responsibility |
| --- | --- |
| `discovery.py` | Compilation and recursive code-object discovery |
| `disassembly.py` | Instructions, positions, stack effects, metadata, exception tables |
| `closures.py` | Cell/free-variable providers and closure operations |
| `cfg.py` | Basic blocks and typed control-flow edges |
| `tracing.py` | Scoped `sys.monitoring` observations |
| `comparison.py` | Static-to-dynamic instruction classification |
| `render/terminal.py` | Human-readable reports |
| `render/dot.py` | Static and execution-overlay CFG DOT |
| `cli.py` | Command-line interface |

Analysis records are independent of presentation, so renderers do not define
the meaning of the analysis.

## Verification

```console
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 -m compileall -q src tests examples scripts
git diff --check
PYTHONPATH=src python3 scripts/generate_artifacts.py
```

The tests cover discovery, inlined comprehensions, closures, control flow,
exceptions, tracing, recursion, generators, comparison, DOT, and all examples.

## Project documents

- [`REPORT.md`](REPORT.md): design, experiments, results, and limitations
- [`AI_DEVELOPMENT_LOG.md`](AI_DEVELOPMENT_LOG.md): Codex contributions,
  corrections, successes, and failures
- [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md): final verification
- [`examples/README.md`](examples/README.md): guided demonstrations
- [`docs/visualizations/`](docs/visualizations/): reviewed Graphviz DOT and SVG
  artifacts
