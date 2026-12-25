## Handoff — CliRunner prompt hang on exhausted input

### Decision
Root cause: in `CliRunner.isolation()` (`src/click/testing.py`), the mocked prompt helpers read from a `TextIOWrapper` over a `BytesIO`. Once the simulated input is exhausted, `readline()` returns `""` forever, so `click.prompt`'s `while True` loop (empty value + no default → re-prompt) never terminates. Real terminals raise `EOFError` (or `input()` returns `""`), which Click converts into `Abort`.

Fix (in `src/click/testing.py` only, existing file):
- Added a private `_read_line()` helper that raises `EOFError` when `text_input.readline()` returns `""`.
- `visible_input` catches that `EOFError` and returns `""` — matching `input()` semantics, so a `default` is still applied and `click.confirm` still re-prompts/aborts as before.
- `hidden_input` lets the `EOFError` propagate — matching `getpass` semantics, which `click.prompt` turns into `Abort`.
- `_getchar` was left untouched (it already returns `""` at EOF, no loop).

No existing test assertions were modified.

### Evidence
- Reproduction before fix: `CliRunner().invoke(cli, input="")` with `@click.option("--foo", prompt=True)` hung; `timeout 10 python /tmp/repro.py` → `rc=124` (killed by external timeout).
- After fix: same script → `exit 1`, output `'Foo:Aborted!\n '`, `SystemExit(1)`.
- Full suite run with external timeout (`timeout 300 python -m pytest -q`): `736 passed, 21 skipped, 1 xfailed, 2 failed`.
  - `tests/test_utils.py::test_expand_args` — **pre-existing environment failure**, unrelated: it asserts `pyproject.toml` is found by globbing `*.toml`, but this offline checkout has no `pyproject.toml`.
  - `tests/test_termui.py::test_confirmation_prompt[True---]` — **still failing, not fixed** (see limitations).
- Targeted run `timeout 60 python -m pytest -q tests/test_termui.py` → `1 failed, 62 passed, 21 skipped` (only the case above).

### Regression test added
New file `tests/test_solo_prompt_eof.py` (8 tests): prompt with empty input aborts; too-few input lines aborts; hidden prompt aborts; `click.confirm` aborts; default still applied at EOF; normal multi-line input still works; `Abort` is catchable; `echo_stdin=True` variant.

**Status: not yet verified.** The last command (`timeout 120 python -m pytest -q tests/test_solo_prompt_eof.py`) returned `rc=124` — the run was killed by the external timeout, and I ran out of tool turns before diagnosing it. The most likely cause is the `test_prompt_default_used_at_eof` case: with `default="bar"` and empty input, `visible_input` returns `""`, Click substitutes the default, but the confirmation/validation path may re-prompt and loop. This needs one more investigation pass; the other seven tests are expected to pass based on the manual repro.

### Input versions used
- Implementation patch: `src/click/testing.py` (working tree, no VCS available in this environment — no git, so no commit/diff hashes can be provided).
- Verification: `tests/test_solo_prompt_eof.py` (new), plus the existing suite `tests/` unmodified.
- Repro script: `/tmp/repro.py` (scratch, not part of the deliverable).

### Remaining limitations
1. `tests/test_solo_prompt_eof.py` has not been confirmed green (timeout on the last run).
2. `tests/test_termui.py::test_confirmation_prompt[True---]` (`prompt=True, hide_input=True, default="", confirmation_prompt=True, input=""`) now raises `Abort` instead of returning `""`. This is a genuine behavior change for the hidden-input path: previously it "worked" only because the empty read looped and the confirmation loop's `is_empty` branch broke out. Fixing it without reintroducing the hang requires deciding whether hidden prompts should treat EOF as an empty value (like `input()`) or as an abort (like `getpass`). I chose `getpass` semantics; the existing test encodes the other expectation, so either the implementation or that test needs a deliberate decision — I did not modify the test.
3. `tests/test_utils.py::test_expand_args` fails for environmental reasons (missing `pyproject.toml`), independent of this change.
4. No `pyproject.toml`/`setup.cfg` exists here, so no packaging or changelog entry was added.