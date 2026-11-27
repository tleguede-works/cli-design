# Structured CLI: Outcome, errors and theme in five languages

Working, tested examples of the structure described in `code-architecture.md` and the look described in `visual-design.md`. Use them for CLIs with several subcommands or `--json`. For a tiny script, the minimal blocks in `snippets.md` are enough.

Every block does the same thing, so you can compare languages:

- a **command** returns an `Outcome` and never prints;
- **`render`** is the only code that writes output: data on stdout, messages on stderr, nothing but JSON on stdout in `--json` mode;
- **one function** maps an outcome to an exit code;
- **the theme** decides color and icons per stream (TTY, `NO_COLOR`, `FORCE_COLOR`, `TERM=dumb`, UTF-8) and falls back to ASCII;
- an error carries a **hint** (what to do next) and its own exit code.

Split each block into the files named in its `----` comments. Where the parsing library goes (argparse, Click, commander, Cobra, clap...) is up to the project; it produces the options, calls the command, then calls `render` and exits with the code.

## Contents
- Python
- TypeScript
- Go
- Rust
- Bash

---

## Python

Needs Python 3.10+ (`match`, `X | None`).

```python
import json, os, sys
from dataclasses import dataclass

# ---- types (models.py) ------------------------------------------------------
class CliError(Exception):
    exit_code = 1
    def __init__(self, message: str, hint: str | None = None):
        super().__init__(message)
        self.hint = hint

class UsageError(CliError):
    exit_code = 2

class NotFoundError(CliError):
    exit_code = 3          # document every code you add

@dataclass
class Outcome:             # base: fields every command result shares
    summary: str

@dataclass
class Success(Outcome):
    data: dict

@dataclass
class Failure(Outcome):
    error: CliError

@dataclass
class Cancelled(Outcome):
    pass

def exit_code(o: Outcome) -> int:      # the ONLY place outcomes become exit codes
    match o:
        case Success():
            return 0
        case Failure(error=e):
            return e.exit_code
        case Cancelled():
            return 130

# ---- theme (ui.py) ----------------------------------------------------------
ICONS = {  # kind: (unicode, ascii fallback)
    "ok": ("✔", "[ok]"), "error": ("✖", "[x]"), "warn": ("⚠", "[!]"),
    "info": ("ℹ", "[i]"), "skip": ("○", "[-]"), "next": ("→", ">"),
}
SGR = {"ok": "32", "error": "31", "warn": "33", "info": "36",
       "accent": "36", "dim": "2", "bold": "1", "skip": "2", "next": "2"}

def use_color(stream) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return stream.isatty() and os.environ.get("TERM") != "dumb"

def use_unicode(stream) -> bool:
    enc = (getattr(stream, "encoding", None) or "").lower()
    return stream.isatty() and os.environ.get("TERM") != "dumb" and "utf" in enc

class Theme:
    def __init__(self, stream):
        self.color, self.unicode = use_color(stream), use_unicode(stream)
    def paint(self, style: str, text: str) -> str:
        return f"\x1b[{SGR[style]}m{text}\x1b[0m" if self.color else text
    def line(self, kind: str, text: str, hint: str | None = None) -> str:
        icon = ICONS[kind][0 if self.unicode else 1]
        out = f"{self.paint(kind, icon)} {text}"
        return out + (f"\n  {self.paint('dim', hint)}" if hint else "")

# ---- render + main (cli.py) -------------------------------------------------
def render(o: Outcome, mode: str, theme: Theme) -> None:
    """The only function that writes output."""
    if mode == "json":                               # stable contract; stdout only
        payload = {"ok": isinstance(o, Success), "summary": o.summary}
        if isinstance(o, Success):
            payload["data"] = o.data
        if isinstance(o, Failure):
            payload["error"] = {"message": str(o.error), "hint": o.error.hint}
        json.dump(payload, sys.stdout, indent=2)
        print()
        return
    if isinstance(o, Success):
        print(theme.line("ok", o.summary), file=sys.stderr)       # message → stderr
        for k, v in o.data.items():                               # data → stdout
            print(f"{k}\t{v}" if mode == "plain" else f"{k:<10} {v}")
    elif isinstance(o, Failure):
        e = o.error
        print(theme.line("error", f"{theme.paint('bold', 'Error:')} {e}", e.hint), file=sys.stderr)
    else:
        print(theme.line("warn", o.summary), file=sys.stderr)

def run_example(path: str) -> Outcome:     # a command: returns data, never prints
    if not os.path.exists(path):
        return Failure("lookup failed", NotFoundError(f"{path} not found", f"Check the path, or run: ls {os.path.dirname(path) or '.'}"))
    return Success(f"Read {path}", {"size": os.path.getsize(path)})

if __name__ == "__main__":
    mode = sys.argv[2] if len(sys.argv) > 2 else "human"
    outcome = run_example(sys.argv[1])
    render(outcome, mode, Theme(sys.stderr))
    sys.exit(exit_code(outcome))
```

## TypeScript

Strict-mode clean. Prefer `picocolors`/`chalk` and `is-unicode-supported`/`figures` over hand-rolled detection when you already depend on them (see `packages.md`). Setting `process.exitCode` instead of calling `process.exit()` lets buffered stdout flush.

```ts
import { existsSync, statSync } from "node:fs";

// ---- types.ts ---------------------------------------------------------------
export type Mode = "human" | "json" | "plain";

export class CliError extends Error {
  constructor(message: string, readonly hint?: string, readonly exitCode = 1) {
    super(message);
  }
}
export class UsageError extends CliError {
  constructor(message: string, hint?: string) { super(message, hint, 2); }
}
export class NotFoundError extends CliError {
  constructor(message: string, hint?: string) { super(message, hint, 3); } // document every code you add
}

interface OutcomeBase { summary: string }                       // shared fields
export interface Success<T = Record<string, unknown>> extends OutcomeBase { kind: "success"; data: T }
export interface Failure extends OutcomeBase { kind: "failure"; error: CliError }
export interface Cancelled extends OutcomeBase { kind: "cancelled" }
export type Outcome<T = Record<string, unknown>> = Success<T> | Failure | Cancelled;

export function exitCode(o: Outcome): number {                  // the ONLY place outcomes become exit codes
  switch (o.kind) {
    case "success": return 0;
    case "failure": return o.error.exitCode;
    case "cancelled": return 130;
  }
}

// ---- theme.ts ---------------------------------------------------------------
type Kind = "ok" | "error" | "warn" | "info" | "skip" | "next";
const ICONS: Record<Kind, [unicode: string, ascii: string]> = {
  ok: ["✔", "[ok]"], error: ["✖", "[x]"], warn: ["⚠", "[!]"],
  info: ["ℹ", "[i]"], skip: ["○", "[-]"], next: ["→", ">"],
};
const SGR = { ok: 32, error: 31, warn: 33, info: 36, accent: 36, dim: 2, bold: 1, skip: 2, next: 2 } as const;

export function makeTheme(stream: NodeJS.WriteStream) {
  const env = process.env;
  const tty = !!stream.isTTY && env.TERM !== "dumb";
  const color = !env.NO_COLOR && (!!env.FORCE_COLOR || tty);
  // Heuristic; `is-unicode-supported` does this better (see packages.md).
  const unicode = tty && (process.platform === "win32" ? !!env.WT_SESSION : /utf-?8/i.test(env.LC_ALL ?? env.LC_CTYPE ?? env.LANG ?? ""));
  const paint = (style: keyof typeof SGR, text: string) => (color ? `\x1b[${SGR[style]}m${text}\x1b[0m` : text);
  const line = (kind: Kind, text: string, hint?: string) =>
    `${paint(kind, ICONS[kind][unicode ? 0 : 1])} ${text}` + (hint ? `\n  ${paint("dim", hint)}` : "");
  return { paint, line };
}

// ---- render.ts --------------------------------------------------------------
export function render(o: Outcome, mode: Mode, theme = makeTheme(process.stderr)): void {
  if (mode === "json") {                                        // stable contract; stdout only
    const payload = { ok: o.kind === "success", summary: o.summary,
      ...(o.kind === "success" && { data: o.data }),
      ...(o.kind === "failure" && { error: { message: o.error.message, hint: o.error.hint } }) };
    process.stdout.write(JSON.stringify(payload, null, 2) + "\n");
    return;
  }
  if (o.kind === "success") {
    console.error(theme.line("ok", o.summary));                 // message → stderr
    for (const [k, v] of Object.entries(o.data)) console.log(mode === "plain" ? `${k}\t${v}` : `${k.padEnd(10)} ${v}`); // data → stdout
  } else if (o.kind === "failure") {
    console.error(theme.line("error", `${theme.paint("bold", "Error:")} ${o.error.message}`, o.error.hint));
  } else {
    console.error(theme.line("warn", o.summary));
  }
}

// ---- main -------------------------------------------------------------------
function run(path: string): Outcome {                           // a command: returns data, never prints
  if (!existsSync(path))
    return { kind: "failure", summary: "lookup failed", error: new NotFoundError(`${path} not found`, "Check the path") };
  return { kind: "success", summary: `Read ${path}`, data: { size: statSync(path).size } };
}
const outcome = run(process.argv[2] ?? "");
render(outcome, (process.argv[3] as Mode) ?? "human");
process.exitCode = exitCode(outcome);                           // set, don't exit: lets stdout flush
```

## Go

Uses `golang.org/x/term`. Embedding `Base` is Go's version of "extends".

```go
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"

	"golang.org/x/term"
)

// ---- types.go ---------------------------------------------------------------
type CliError struct {
	Msg, Hint string
	Code      int
}

func (e *CliError) Error() string { return e.Msg }

func UsageError(msg, hint string) *CliError    { return &CliError{msg, hint, 2} }
func NotFoundError(msg, hint string) *CliError { return &CliError{msg, hint, 3} } // document every code

type Outcome interface{ Summary() string }

type Base struct{ Sum string } // shared fields, embedded by every variant
func (b Base) Summary() string { return b.Sum }

type Success struct {
	Base
	Data map[string]any
}
type Failure struct {
	Base
	Err *CliError
}
type Cancelled struct{ Base }

func ExitCode(o Outcome) int { // the ONLY place outcomes become exit codes
	switch v := o.(type) {
	case Success:
		return 0
	case Failure:
		return v.Err.Code
	case Cancelled:
		return 130
	}
	return 1
}

// ---- theme.go ---------------------------------------------------------------
var icons = map[string][2]string{ // kind: {unicode, ascii}
	"ok": {"✔", "[ok]"}, "error": {"✖", "[x]"}, "warn": {"⚠", "[!]"},
	"info": {"ℹ", "[i]"}, "skip": {"○", "[-]"}, "next": {"→", ">"},
}
var sgr = map[string]string{"ok": "32", "error": "31", "warn": "33", "info": "36",
	"accent": "36", "dim": "2", "bold": "1", "skip": "2", "next": "2"}

type Theme struct{ Color, Unicode bool }

func NewTheme(f *os.File) Theme {
	tty := term.IsTerminal(int(f.Fd())) && os.Getenv("TERM") != "dumb"
	loc := strings.ToLower(os.Getenv("LC_ALL") + os.Getenv("LC_CTYPE") + os.Getenv("LANG"))
	return Theme{
		Color:   os.Getenv("NO_COLOR") == "" && (os.Getenv("FORCE_COLOR") != "" || tty),
		Unicode: tty && (strings.Contains(loc, "utf-8") || strings.Contains(loc, "utf8")),
	}
}

func (t Theme) Paint(style, s string) string {
	if !t.Color {
		return s
	}
	return "\x1b[" + sgr[style] + "m" + s + "\x1b[0m"
}

func (t Theme) Line(kind, text, hint string) string {
	i := 1
	if t.Unicode {
		i = 0
	}
	out := t.Paint(kind, icons[kind][i]) + " " + text
	if hint != "" {
		out += "\n  " + t.Paint("dim", hint)
	}
	return out
}

// ---- render.go --------------------------------------------------------------
func Render(o Outcome, mode string, t Theme) { // the only function that writes output
	if mode == "json" {
		p := map[string]any{"ok": false, "summary": o.Summary()}
		switch v := o.(type) {
		case Success:
			p["ok"], p["data"] = true, v.Data
		case Failure:
			p["error"] = map[string]string{"message": v.Err.Msg, "hint": v.Err.Hint}
		}
		b, _ := json.MarshalIndent(p, "", "  ")
		fmt.Println(string(b))
		return
	}
	switch v := o.(type) {
	case Success:
		fmt.Fprintln(os.Stderr, t.Line("ok", v.Sum, "")) // message -> stderr
		for k, val := range v.Data {                     // data -> stdout
			fmt.Printf("%-10s %v\n", k, val)
		}
	case Failure:
		fmt.Fprintln(os.Stderr, t.Line("error", t.Paint("bold", "Error:")+" "+v.Err.Msg, v.Err.Hint))
	default:
		fmt.Fprintln(os.Stderr, t.Line("warn", o.Summary(), ""))
	}
}

func run(path string) Outcome { // a command: returns data, never prints
	st, err := os.Stat(path)
	if err != nil {
		return Failure{Base{"lookup failed"}, NotFoundError(path+" not found", "Check the path")}
	}
	return Success{Base{"Read " + path}, map[string]any{"size": st.Size()}}
}

func main() {
	mode := "human"
	if len(os.Args) > 2 {
		mode = os.Args[2]
	}
	o := run(os.Args[1])
	Render(o, mode, NewTheme(os.Stderr))
	os.Exit(ExitCode(o))
}
```

## Rust

Needs `serde_json`. A real project would add `thiserror`/`anyhow` for error plumbing and may swap the hand-rolled ANSI for `anstyle`/`anstream` (see `packages.md`).

```rust
use std::io::IsTerminal;
use std::process::ExitCode;

// ---- types.rs ---------------------------------------------------------------
pub struct CliError { pub message: String, pub hint: Option<String>, pub code: u8 }
impl CliError {
    pub fn usage(m: &str, h: &str) -> Self { Self { message: m.into(), hint: Some(h.into()), code: 2 } }
    pub fn not_found(m: &str, h: &str) -> Self { Self { message: m.into(), hint: Some(h.into()), code: 3 } } // document every code
}

pub enum Outcome {
    Success { summary: String, data: serde_json::Value },
    Failure { summary: String, error: CliError },
    Cancelled { summary: String },
}
impl Outcome {
    pub fn summary(&self) -> &str {
        match self { Self::Success { summary, .. } | Self::Failure { summary, .. } | Self::Cancelled { summary } => summary }
    }
    pub fn exit_code(&self) -> ExitCode {            // the ONLY place outcomes become exit codes
        ExitCode::from(match self { Self::Success { .. } => 0, Self::Failure { error, .. } => error.code, Self::Cancelled { .. } => 130 })
    }
}

// ---- theme.rs ---------------------------------------------------------------
#[derive(Clone, Copy)]
pub enum Kind { Ok, Error, Warn, Info, Skip, Next }
impl Kind {
    fn icon(self, unicode: bool) -> &'static str {
        match (self, unicode) {
            (Kind::Ok, true) => "✔", (Kind::Ok, false) => "[ok]",
            (Kind::Error, true) => "✖", (Kind::Error, false) => "[x]",
            (Kind::Warn, true) => "⚠", (Kind::Warn, false) => "[!]",
            (Kind::Info, true) => "ℹ", (Kind::Info, false) => "[i]",
            (Kind::Skip, true) => "○", (Kind::Skip, false) => "[-]",
            (Kind::Next, true) => "→", (Kind::Next, false) => ">",
        }
    }
    fn sgr(self) -> &'static str {
        match self { Kind::Ok => "32", Kind::Error => "31", Kind::Warn => "33", Kind::Info => "36", Kind::Skip | Kind::Next => "2" }
    }
}

pub struct Theme { color: bool, unicode: bool }
impl Theme {
    pub fn new(is_tty: bool) -> Self {
        let env = |k: &str| std::env::var(k).unwrap_or_default();
        let tty = is_tty && env("TERM") != "dumb";
        let loc = (env("LC_ALL") + &env("LC_CTYPE") + &env("LANG")).to_lowercase();
        Self {
            color: env("NO_COLOR").is_empty() && (!env("FORCE_COLOR").is_empty() || tty),
            unicode: tty && (loc.contains("utf-8") || loc.contains("utf8")),
        }
    }
    pub fn paint(&self, sgr: &str, text: &str) -> String {
        if self.color { format!("\x1b[{sgr}m{text}\x1b[0m") } else { text.to_string() }
    }
    pub fn line(&self, kind: Kind, text: &str, hint: Option<&str>) -> String {
        let mut out = format!("{} {}", self.paint(kind.sgr(), kind.icon(self.unicode)), text);
        if let Some(h) = hint { out += &format!("\n  {}", self.paint("2", h)); }
        out
    }
}

// ---- render.rs --------------------------------------------------------------
pub fn render(o: &Outcome, json: bool, t: &Theme) {      // the only function that writes output
    if json {
        let payload = match o {
            Outcome::Success { summary, data } => serde_json::json!({"ok": true, "summary": summary, "data": data}),
            Outcome::Failure { summary, error } => serde_json::json!({"ok": false, "summary": summary,
                "error": {"message": error.message, "hint": error.hint}}),
            Outcome::Cancelled { summary } => serde_json::json!({"ok": false, "summary": summary}),
        };
        println!("{}", serde_json::to_string_pretty(&payload).unwrap());
        return;
    }
    match o {
        Outcome::Success { summary, data } => {
            eprintln!("{}", t.line(Kind::Ok, summary, None));          // message -> stderr
            println!("{data}");                                         // data -> stdout
        }
        Outcome::Failure { error, .. } => eprintln!("{}",
            t.line(Kind::Error, &format!("{} {}", t.paint("1", "Error:"), error.message), error.hint.as_deref())),
        Outcome::Cancelled { summary } => eprintln!("{}", t.line(Kind::Warn, summary, None)),
    }
}

fn run(path: &str) -> Outcome {                          // a command: returns data, never prints
    match std::fs::metadata(path) {
        Ok(m) => Outcome::Success { summary: format!("Read {path}"), data: serde_json::json!({"size": m.len()}) },
        Err(_) => Outcome::Failure { summary: "lookup failed".into(), error: CliError::not_found(&format!("{path} not found"), "Check the path") },
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().collect();
    let o = run(args.get(1).map(String::as_str).unwrap_or(""));
    render(&o, args.get(2).is_some_and(|m| m == "json"), &Theme::new(std::io::stderr().is_terminal()));
    o.exit_code()
}
```

## Bash

Bash has no types: the equivalent of the shared types module is one `lib/ui.sh` holding the exit-code constants, the theme and the message helpers. Commands return through `die CODE MESSAGE HINT` or normal success; use `jq -n` to build `--json` output.

```bash
#!/usr/bin/env bash
# lib/ui.sh — Bash has no types: one file holds exit codes, theme and message helpers.
readonly EX_OK=0 EX_ERR=1 EX_USAGE=2 EX_NOTFOUND=3   # document every code you add

ui_init() {   # call once; decisions are for stderr, where messages go
  local color=0 uni=0 loc="${LC_ALL:-${LC_CTYPE:-${LANG:-}}}"
  if [[ -n "${NO_COLOR:-}" || "${TERM:-}" == dumb ]]; then color=0
  elif [[ -n "${FORCE_COLOR:-}" || -t 2 ]]; then color=1; fi
  [[ -t 2 && "${TERM:-}" != dumb && "$loc" =~ [Uu][Tt][Ff]-?8 ]] && uni=1
  if (( uni )); then I_OK=✔ I_ERR=✖ I_WARN=⚠ I_INFO=ℹ I_SKIP=○ I_NEXT=→
  else               I_OK='[ok]' I_ERR='[x]' I_WARN='[!]' I_INFO='[i]' I_SKIP='[-]' I_NEXT='>'; fi
  if (( color )); then C_OK=$'\e[32m' C_ERR=$'\e[31m' C_WARN=$'\e[33m' C_INFO=$'\e[36m' C_DIM=$'\e[2m' C_BOLD=$'\e[1m' C_OFF=$'\e[0m'
  else                 C_OK='' C_ERR='' C_WARN='' C_INFO='' C_DIM='' C_BOLD='' C_OFF=''; fi
}

ok()   { printf '%s%s%s %s\n' "$C_OK" "$I_OK" "$C_OFF" "$*" >&2; }
warn() { printf '%s%s%s %s\n' "$C_WARN" "$I_WARN" "$C_OFF" "$*" >&2; }
info() { printf '%s%s%s %s\n' "$C_INFO" "$I_INFO" "$C_OFF" "$*" >&2; }
next() { printf '%s%s %s%s\n' "$C_DIM" "$I_NEXT" "$*" "$C_OFF" >&2; }

# die CODE MESSAGE [HINT] — the single error exit
die() {
  local code=$1 msg=$2 hint=${3:-}
  printf '%s%s %sError:%s %s\n' "$C_ERR" "$I_ERR" "$C_BOLD" "$C_OFF" "$msg" >&2
  [[ -n $hint ]] && printf '  %s%s%s\n' "$C_DIM" "$hint" "$C_OFF" >&2
  exit "$code"
}
```

Using it:

```bash
#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "$0")/ui.sh"; ui_init
f=${1:-}
[[ -e $f ]] || die "$EX_NOTFOUND" "$f not found" "Check the path"
ok "Read $f"; next "Next: mycmd process $f"
```
