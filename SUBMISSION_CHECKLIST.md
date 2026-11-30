# OpcodeLens Final Submission Checklist

## Repository and environment

- [x] Project is contained in the `opcodelens` repository.
- [x] Core code explicitly requires CPython 3.13.
- [x] Secrets, virtual environments, caches, and generated artifacts are
  ignored.
- [x] Milestones were committed and pushed without rewritten history.
- [x] Confirm the final worktree is clean after the documentation commit.
- [x] Confirm the remote `main` branch contains every final commit.

## Automated verification

```console
export PYTHONPATH=src
python3 -m opcodelens version
python3 -m unittest discover -s tests -v
python3 -m compileall -q src tests examples scripts
git diff --check
python3 scripts/generate_artifacts.py
git status --short
```

- [x] Static discovery and disassembly tests
- [x] Closure and forwarded-capture tests
- [x] Branch, loop, return, and exception CFG tests
- [x] Opcode, recursion, generator, and exception tracing tests
- [x] Comparison and DOT-content tests
- [x] Integration tests for every example
- [x] Record final verified results:

CPython version: `3.13.7`

Passing test count: `37`

## Demonstrations

- [x] Closure and mutable captured state
- [x] Two branch/loop paths
- [x] Recursion
- [x] Inlined comprehension and generator
- [x] Handled exception
- [ ] Rehearse every command in `examples/README.md`.
- [ ] Explain each expected observation before running its command.

## Visualizations

- [x] Static CFG DOT
- [x] Runtime-count CFG DOT
- [x] Reviewed DOT and SVG examples committed under `docs/visualizations/`
- [x] Loop and exception styling
- [x] Unreached/once/repeated labels
- [x] Install Graphviz on the final artifact machine.
- [x] Render DOT to SVG.
- [x] Inspect for clipped labels, overlapping edges, and readable font size.

```console
for file in generated/*.dot; do dot -Tsvg "$file" -o "${file%.dot}.svg"; done
```

## Written deliverables

- [x] Installation and usage README
- [x] Detailed Markdown report
- [x] AI-development log with errors and corrections
- [x] Reproducible commands
- [x] Submission checklist
- [ ] Add course-required name, instructor, date, and title-page details.
- [ ] Confirm citation style.
- [ ] Convert the report to PDF if required.
- [ ] Proofread the rendered PDF.

## Final Git checks

```console
git status --short --branch
git log --oneline --decorate -10
git remote -v
```

- [x] Ensure no generated files or caches are staged.
- [x] Commit final corrections with a focused message.
- [x] Push `main` and verify remote `HEAD` matches local `HEAD`.
