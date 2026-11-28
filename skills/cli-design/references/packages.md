# Choosing packages before writing code

Do not rebuild what a maintained library already does well: argument parsing, prompts, spinners, color, tables, config paths. But every dependency has a cost (supply-chain risk, install size, startup time, upgrades), so choose deliberately.

## Contents
- When to do this
- Procedure
- Selection criteria
- Candidates by language (starting points to verify)
- Argument parsing libraries (full list)

## When to do this

After the goal is clear (what the CLI does, who runs it, language, how it is distributed) and **before** sketching the interface or writing code. Parser choice shapes the interface (subcommands, help, completion), so it comes first.

## Procedure

1. **List the needs** that this CLI actually has, from the categories in the tables below. Ignore the rest. A one-command tool does not need a prompt library.
2. **Search for current options**, not from memory. Use web search, the package registry (npm, PyPI, crates.io, pkg.go.dev) and the library docs; package landscapes move quickly and the tables below can be stale. Do this once per category. Compare at least two finalists where there is a real choice (parsing, prompts, progress); a registry lookup that only proves the package exists is not a comparison. If you have no search or registry access, say the choice comes from memory and is unverified.
3. **Check each finalist against the criteria** below.
4. **Reject what is small enough to write.** If the library replaces under about 30 lines, write the lines.
5. **Tell the user the choice**: one line per package (what for, why this one, main alternative rejected), and the total dependency count. Ask before installing only if the choice is hard to undo (a framework); otherwise state it and go on.
6. **Install with a pinned version and a lockfile**, and double-check the exact package name (typosquatted names are a real supply-chain vector).

## Selection criteria

- **Maintained**: recent releases, open issues answered, not archived or deprecated.
- **Adopted**: meaningful download count or known users. Popularity is a tie-breaker, not a goal.
- **Terminal-correct**: honors `NO_COLOR`, `FORCE_COLOR`, `TERM=dumb`, non-TTY output, and handles wide characters. Verify with a quick run, don't assume.
- **Light**: few transitive dependencies, no install scripts, reasonable startup time (matters for CLIs that run often).
- **Compatible**: license fits the project; works with the module system, runtime versions and OSes the CLI targets (including Windows if relevant).
- **Typed** when the language has types.
- **Composable**: it should not take over `main` or own the output stream, or it fights the render step in `code-architecture.md`.

## Candidates by language

These are starting points to verify with step 2, not recommendations frozen in time.

| Need | TypeScript / Node | Python | Go | Rust | Bash |
|---|---|---|---|---|---|
| Argument parsing | see full list below | see full list below | see full list below | see full list below | `getopts`, argbash |
| Prompts | `@clack/prompts`, `@inquirer/prompts` | `questionary`, `prompt_toolkit` | `huh`, `survey` | `inquire`, `dialoguer` | `gum`, `fzf` |
| Spinner / progress | `ora`, `nanospinner`, `cli-progress`, `@clack/prompts` | `rich`, `tqdm` | `bubbles`, `progressbar` | `indicatif` | `gum spin` |
| Color / styling | `picocolors`, `chalk` | `rich` | `lipgloss`, `fatih/color` | `anstyle`/`anstream`, `owo-colors` | ANSI codes via `tput` or `$'\e[..m'` |
| Icons with fallback | `figures`, `log-symbols`, `is-unicode-supported` | `rich` (its own glyph handling) | check `x/term` and locale yourself | check locale yourself | check locale yourself |
| Tables / layout | `cli-table3`, `string-width` | `rich`, `tabulate` | `lipgloss/table`, `tablewriter` | `comfy-table` | `column -t` |
| Rich error reports | n/a | `rich` tracebacks | n/a | `miette`, `anyhow` | n/a |
| Config / XDG paths | `env-paths`, `conf`, `cosmiconfig` | `platformdirs` | `os.UserConfigDir`, `koanf` | `directories`, `dirs` | XDG variables by hand |
| Validation of input/config | `zod` | `pydantic` | struct tags + `validator` | `serde` | manual checks |
| Full-screen TUI | `ink` | `textual` | `bubbletea` | `ratatui` | avoid |
| Testing the binary | `vitest` + `execa` | `pytest` + `click.testing` / `typer.testing` | `testing` + `testscript` | `assert_cmd` | `bats-core` |
| Packaging / single binary | `tsup`/`tsdown` + Node SEA, `bun build --compile`, `deno compile` | `uv tool`, `pipx`, PyInstaller, Nuitka | `goreleaser` | `cargo-dist` | single file; `shellcheck` + `shfmt` in CI |

Notes:
- Some parsing libraries already bundle prompts, color or help formatting (`@clack`, `rich-click`, `cobra` plus `lipgloss`). Check overlap before adding a second library for the same job.
- Update-check libraries make a network call on every run; that falls under the telemetry and "never block" rules in `config-env-naming-distribution.md`. Don't add one without opt-in or a documented opt-out.

## Argument parsing libraries (full list)

From clig.dev, plus a few maintained alternatives.

| Language | Libraries |
|---|---|
| Multi-platform | docopt |
| Bash | argbash (or `getopts` for tiny scripts) |
| Go | Cobra, urfave/cli |
| Haskell | optparse-applicative |
| Java | picocli |
| Julia | ArgParse.jl, Comonicon.jl |
| Kotlin | clikt |
| Node | oclif (also commander, yargs, `node:util` `parseArgs`) |
| Deno | `@std/cli` parseArgs |
| Perl | Getopt::Long |
| PHP | symfony/console, CLImate |
| Python | argparse, Click, Typer |
| Ruby | TTY toolkit |
| Rust | clap |
| Swift | swift-argument-parser |
