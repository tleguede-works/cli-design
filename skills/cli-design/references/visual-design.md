# Visual design: color, icons, layout

**House style.** This file is an opinionated layer on top of clig.dev, not part of it. The default it sets: on a terminal, output is colored, carries status icons, and is laid out to be read comfortably. It degrades cleanly everywhere else. If the user asks for a sober look, follow that, but keep every degradation rule below.

## Contents
- The two switches
- Semantic palette
- Icons
- Layout and readability
- Rules that keep it honest
- Centralize it

## The two switches

Decide per output stream (stdout and stderr separately), once, at startup:

| Switch | On when | Off when |
|---|---|---|
| **color** | the stream is a TTY, and no `NO_COLOR` (non-empty), `TERM=dumb`, `--no-color`. `FORCE_COLOR` turns it on regardless of the TTY | otherwise |
| **unicode icons** | the stream is a TTY, `TERM` is not `dumb`, and the locale/terminal supports UTF-8 | otherwise: use the ASCII fallback |

`NO_COLOR` only removes color. Icons stay, which is why meaning must never depend on color (below). Under `--json` and `--plain`, nothing is decorated at all: no color, no icons, no spinners.

## Semantic palette

Colors carry meaning, so use few of them and use them the same way everywhere:

| Role | Use for | Style |
|---|---|---|
| success | completed actions | green |
| error | failures | red (bold for the `Error:` label) |
| warning | things to act on | yellow |
| info | neutral notices | cyan |
| accent | values the user may copy: paths, commands, flags, URLs, IDs | cyan or underline |
| dim | secondary text: hints, durations, paths in listings | dim / bright black |
| heading | section titles | bold |

Use the 16 basic ANSI colors, not hard-coded RGB: they follow the user's terminal theme, so they stay readable on light and dark backgrounds. Avoid pure white or black foregrounds. If a screen needs more than about four hues, the design is carrying too much.

"If everything is colored, nothing is" (clig.dev) still holds: color is for roles in the table, never for decoration.

## Icons

Icons are **status marks on result lines**, not level labels. One icon at the start of a line says what kind of line it is. They do not appear on every line, and they do not replace the "no `ERR`/`WARN` labels, timestamps or module names" rule in `output-and-errors.md`.

| Kind | Unicode | ASCII fallback |
|---|---|---|
| success | `✔` | `[ok]` |
| error | `✖` | `[x]` |
| warning | `⚠` | `[!]` |
| info | `ℹ` | `[i]` |
| next step / pointer | `→` | `>` |
| skipped / pending | `○` | `[-]` |

- Prefer single-width symbols like these. Emoji are often double-width and break column alignment; if you use any, use them rarely and never inside tables. Measure display width with a library (`string-width`, `wcwidth`, `unicode-width`), never `len()`.
- **Never color or icon alone.** An error is icon + red + the word "Error:". A success that only turns green is invisible to a colorblind user and in a log with colors stripped.
- Keep icon meaning stable across all commands. Don't use `✔` for anything but success.

## Layout and readability

- **Whitespace groups things.** A blank line between logical blocks. Indent details by two spaces under the line they belong to.
- **Most important last** (consistent with errors): put the verdict or the summary line at the end, where the eye stops. Lead a long result with a heading, end it with the summary.
- **Align** keys and values in columns when printing several. Use a table (aligned columns, dim header) for three or more fields per record when stdout is a TTY, and one-record-per-line for `--plain`.
- **Respect the width.** Read `COLUMNS` or the terminal size; wrap or truncate long values with an ellipsis. Never let a table wrap mid-cell.
- **Errors**: icon + bold `Error:` + cause on the first line (accent the offending value), then the hint, dimmed, on the next line:
  ```
  ✖ Error: can't write to /srv/out.txt: permission denied
    Try: chmod +w /srv/out.txt
  ```
- **Progress**: spinner on stderr, only on a TTY. When the step ends, replace the spinner line with a `✔`/`✖` line so scrollback keeps a record of what happened. Off a TTY, print one plain line per step.
- **Next steps**: print them dim, with `→`, after the summary: `→ Next: run mycmd deploy`.
- **Help text**: bold headings and accent on flags and commands are fine; emit no escape codes when help is piped.

## Rules that keep it honest

- Decoration only on a stream that is a TTY; check stdout and stderr separately (colored stderr is useful while stdout is piped).
- No decoration in `--json`, `--plain`, or any output meant to be parsed.
- Long output uses the pager rules in `output-and-errors.md`; keep colors compatible with `less -R` (`-FIRX`).
- Don't animate off a TTY. CI logs fill with garbage otherwise.

## Centralize it

Colors, icons, fallbacks and the line-building helpers live in one theme module (see `code-architecture.md`, "One home for shared types"). Commands never contain an escape code or a glyph literal; they ask the theme for a line of a given kind (`ok`, `error`, `warn`, `info`, `skip`, `next`) and for painted text (`bold`, `dim`, `accent`). That is what makes the switches above apply everywhere and lets a restyle touch one file. `snippets-structured.md` shows the theme in each language.
