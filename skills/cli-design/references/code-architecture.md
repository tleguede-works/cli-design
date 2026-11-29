# Code architecture: centralized types, outcomes, errors

Most CLI bugs that the rest of this skill warns about (output on the wrong stream, wrong exit code, `--json` that drifts from the human output) come from the same cause: every command decides for itself what to print and what to return. Fix that structurally, once.

This file is language-neutral. Working code for TypeScript, Python, Go, Rust and Bash is in `snippets-structured.md`.

## When to apply it

- **Apply** when the CLI has 3+ subcommands, or any `--json`/`--plain` output, or will be maintained by more than one person.
- **Skip** for a single-purpose script: one `die()` helper and a few exit-code constants are enough (the minimal blocks in `snippets.md`). Do not build an `Outcome` hierarchy for a 40-line tool.

## The shape: parse → run → render → exit

```
argv ──parse──▶ Options ──run──▶ Outcome ──render(mode)──▶ stdout / stderr ──▶ exit code
```

- **parse**: the argument library (see `packages.md`) turns argv into a typed `Options`. Validation of values happens here, early.
- **run**: a command is a function `Options -> Outcome`. It never prints and never calls `exit`. It returns data.
- **render**: the *only* code that writes to stdout/stderr. It takes the outcome and a mode (`human`, `json`, `plain`) and applies the theme (`visual-design.md`). This is what guarantees "data on stdout, messages on stderr" and that `--json` and the human view come from the same data.
- **exit**: one function maps an outcome to an exit code. Nothing else calls `exit`.

Side effects other than output (network, files) stay inside `run`, behind functions you can call from tests.

## One home for shared types

Put every type that is used by more than one module in a single place: `types.ts` / `types/`, `models.py`, a `types` package in Go, `types.rs`, or for Bash a `lib/ui.sh` with named constants. Do not declare ad-hoc interfaces next to the command that first needed them.

What lives there:

| Group | Contents |
|---|---|
| Options | One type per command's parsed options, plus the global options (`--json`, `--quiet`, `--no-color`, `--no-input`...) |
| Outcome | The base type and its variants (below) |
| Errors | `CliError` and its subclasses, each carrying a hint and an exit code |
| Output shapes | The `data` payload of each command. These are what `--json` emits, so they are a **public interface**: name them, export them, change them only additively (`subcommands-robustness-compat.md`, Future-proofing) |
| Theme | Icon and color tokens (`visual-design.md`) |
| Config | The merged configuration type (`config-env-naming-distribution.md`) |

## Outcome: a base and a few variants

Every command returns an `Outcome`. Share the common fields in a base, and add variants for the distinct end states:

```
Outcome            summary: one-line, human-readable result
 ├─ Success        data: the command's output payload
 ├─ Failure        error: CliError
 └─ Cancelled      user interrupted (Ctrl-C); exit 130
```

Add a variant only when callers or the renderer treat it differently (for example `Partial` when some items succeeded and some failed). Keep the hierarchy at two levels.

How to express "base + variants" per language: a **discriminated union** (TypeScript `kind` field, Rust `enum`, Python `match` on dataclasses) when the compiler can check that every case is handled; **inheritance or embedding** (`extends`, subclassing, Go struct embedding) for fields all variants share. Use whichever the language makes safe; do not force class inheritance where a tagged union is idiomatic.

## Errors: one hierarchy, with a hint and an exit code

```
CliError           message, hint (what to do next), exitCode
 ├─ UsageError     exit 2   bad flags/args
 ├─ NotFoundError  exit 3   missing file/resource (any distinct code you add must be documented)
 └─ ...
```

- `hint` makes the rule "cause + fix" (`output-and-errors.md`) structural: an error without a hint is visibly incomplete.
- The exit code lives on the error type, so no call site invents its own number.
- Expected failures are `CliError`s, turned into a `Failure` outcome at the top level. Anything else that escapes is a bug: print a short message, point to `--debug` or a log file and the bug-report URL, exit 1.

## Per language

| Language | Shared types | Outcome | Errors |
|---|---|---|---|
| TypeScript | `types.ts` (interfaces, unions) | Discriminated union on `kind`, `extends` for the shared base | `class CliError extends Error`, subclasses set `exitCode` |
| Python | `models.py` (dataclasses, or Pydantic when validation is needed) | Dataclasses + `match` (3.10+), or a base class with subclasses | `class CliError(Exception)` with `hint`, `exit_code` |
| Go | `types` package | Interface plus structs embedding a `Base` | Struct implementing `error`, with `Hint` and `Code` |
| Rust | `types.rs` | `enum Outcome` | Struct or enum with `thiserror`; map to `ExitCode` in one `impl` |
| Bash | `lib/ui.sh` | No types: functions return exit-code constants | `die CODE "message" "hint"` is the single error exit |
| Other | Same idea: one module, one outcome type, one error type, one exit-code function | | |

## Anti-patterns

- Printing from inside a command, so `--json` has to be bolted on later and diverges.
- `exit(1)` / `os.Exit(1)` scattered through the code, so exit codes cannot be audited.
- The same data shape declared twice (once for the renderer, once for `--json`).
- A catch-all `Error` type with the exit code passed at each call site.
- A deep class tree that nobody can summarize in one sentence.
