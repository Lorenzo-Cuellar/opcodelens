# OpcodeLens experiments

Each program isolates one question about CPython 3.13. Run commands from the
repository root with `PYTHONPATH=src`.

## Closure cells and mutable state

Question: how can two calls share both a rebinding (`total`) and a mutable
object (`history`) from an enclosing function?

```console
python3 -m opcodelens closures examples/closure_counter.py
python3 -m opcodelens compare examples/closure_counter.py
```

Look for `STORE_DEREF total`, while mutation of `history` occurs through normal
method-call bytecode after `LOAD_DEREF history`.

## Branches and loops

Question: which branch and loop instructions execute for one command-line
choice, and which remain unreached?

```console
python3 -m opcodelens compare examples/control_flow.py fast
python3 -m opcodelens compare examples/control_flow.py slow
python3 -m opcodelens cfg examples/control_flow.py --code 'module/4:classify@8'
```

## Recursion

Question: which function instructions repeat when recursive calls reuse one
code object with different frames?

```console
python3 -m opcodelens trace examples/recursion.py
python3 -m opcodelens compare examples/recursion.py
```

## Comprehensions and generators

Question: why is there a generator code object but no list-comprehension code
object under CPython 3.13?

```console
python3 -m opcodelens inspect examples/comprehensions.py
python3 -m opcodelens trace examples/comprehensions.py
```

The list comprehension is inlined into `build_values`; the generator
expression remains a resumable `<genexpr>` code object.

## Exceptions

Question: how do exception-table handlers relate to the path observed when a
division fails?

```console
python3 -m opcodelens cfg examples/exceptions.py --code 'module/5:safe_divide@4'
python3 -m opcodelens trace examples/exceptions.py
python3 -m opcodelens compare examples/exceptions.py
```

OpcodeLens exception edges are static possibilities. The trace shows which
exception was actually raised during this run.
