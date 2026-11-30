# OpcodeLens visualization gallery

These reviewed Graphviz artifacts are committed so the project can be examined
directly on GitHub. The matching `.dot` files are included beside each SVG.

## Branches and loops: static CFG

This graph shows both input-selected branches of `classify`, their loop
back-edges in blue, and their return exits.

![Static branch and loop CFG](control-flow.svg)

## Branches and loops: observed `fast` execution

Gray blocks were unreached, green blocks were reached without a repeated
instruction, and orange blocks contain repeated instructions.

![Execution-overlay branch and loop CFG](control-flow-execution.svg)

## Exceptions: static CFG

Dashed red edges show conservative exception-table transfers; blue marks the
back-edge used by cleanup control flow.

![Static exception CFG](exceptions-cfg.svg)

## Exceptions: observed execution

The example calls `safe_divide` twice—once successfully and once with a handled
`ZeroDivisionError`—so several blocks repeat while unused propagation paths
remain gray.

![Execution-overlay exception CFG](exceptions-execution.svg)

## Regeneration

From the repository root with CPython 3.13 and Graphviz installed:

```console
export PYTHONPATH=src
python3 scripts/generate_artifacts.py
for file in generated/*.dot; do
  dot -Tsvg "$file" -o "${file%.dot}.svg"
done
```

The committed gallery contains selected artifacts. The ignored `generated/`
directory remains the working location for a complete regenerated set.
