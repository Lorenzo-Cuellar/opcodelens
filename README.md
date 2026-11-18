# OpcodeLens

OpcodeLens is a command-line laboratory for exploring CPython 3.13 bytecode.
It connects Python source, recursively nested code objects, bytecode structure,
control flow, closures, and observed opcode execution.

The project is under active development. The initial CLI can validate the
runtime and report its version:

```console
python3 -m opcodelens version
```

Run the current test suite without third-party dependencies:

```console
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The focused programs in [`examples/`](examples/) cover closures and captured
mutation, branches and loops, recursion, comprehensions, generators, and
exceptions. Their README presents each as a reproducible experiment.
