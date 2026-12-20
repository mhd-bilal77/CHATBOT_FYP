# Built-in AI Accuracy Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fewer wrong answers from the offline chatbot and paper generator: switch to Phi-4-mini-instruct and compute every calculation exactly in Python.

**Architecture:** A pure-Python `calculator` module (safe evaluator, marker rendering, plain-text sum checker) plus a generation loop in `llm_service` that watches the model's output for `<<expr>>`, evaluates it and appends ` = result` to the model's context mid-generation. An `eval_accuracy` command measures old vs new on a fixed question set.

**Tech Stack:** Django 4.2, onnxruntime-genai 0.20 (CPU), Python `ast`, Django test runner.

**Spec:** `docs/superpowers/specs/2026-12-20-local-model-accuracy-design.md`

**Paths:** all paths below are relative to `CHATBOT_FYP/` (the folder holding `backend/`, `Past_Papers/`, `SETUP.md`). Run Python commands from `backend/` with `.\venv\Scripts\python.exe`. Tests: `.\venv\Scripts\python.exe manage.py test core -v 2`.

**No git on this machine:** skip commits; each task's checkpoint is the full test suite passing.

## Global Constraints

- Fully offline at run time: no network calls once `download_llm` has run; no API keys.
- Model: `microsoft/Phi-4-mini-instruct-onnx`, folder `cpu_and_mobile/cpu-int4-rtn-block-32-acc-level-4`, stored in `backend/llm_model/phi-4-mini-int4/`.
- Students never see `<<`, `>>` or raw special tokens. Responses are plain text (the pages render text as-is; no LaTeX, no Markdown tables).
- Uploads, the local knowledge base (`DocumentChunk`) and existing data keep working unchanged.
- Waits on this laptop (Ryzen 7 5850U, 11.8 GB RAM): chat ≈ 1–1.5 min, practice paper ≈ 3 min.
- No self-check pass; no changes to Videos page or styling.

## Review Focus

1. Model opens `<<` and never closes it, or closes without a valid expression → no crash, markers stripped, text kept (Task 1, Task 2 tests).
2. Units or words inside a marker (`<<20 m/s / 5 s>>`) → nothing injected, expression shown without markers (Task 1, Task 2).
3. Division by zero or huge powers (`<<2**99999>>`) → rejected, no hang, no injection (Task 1).
4. Unicode/school notation: `×`, `÷`, `−`, `^`, `√`, `1,200`, `20%` → evaluated correctly (Task 1).
5. Safety net must not touch non-arithmetic text: dates `2023-24`, ratios `1:2`, `F = m a`, list numbers `1. 2 + 2 = 4`, rounded results `10/3 = 3.33` (Task 1).

---

### Task 1: Calculator module

**Files:**
- Create: `backend/core/services/calculator.py`
- Test: `backend/core/test_calculator.py`

**Interfaces:**
- Produces:
  - `class CalcError(ValueError)`
  - `safe_eval(expr: str) -> float` — raises `CalcError` for anything not a pure numeric expression.
  - `format_number(x: float) -> str`
  - `render_markers(text: str) -> str` — turns raw model text with markers into what students see.
  - `fix_plain_arithmetic(text: str) -> str` — corrects wrong `a op b = c` sums written without markers.

- [ ] **Step 1: Write the failing tests** (`SimpleTestCase`)

```python
# safe_eval
assert safe_eval("20/5") == 4
assert safe_eval("2 + 3 * 4") == 14
assert safe_eval("2^3") == 8 and safe_eval("2**3") == 8
assert safe_eval("20 ÷ 5") == 4 and safe_eval("3 × 4") == 12 and safe_eval("10 − 4") == 6
assert safe_eval("1,200 / 4") == 300
assert safe_eval("20% * 50") == 10
assert abs(safe_eval("sqrt(16)") - 4) < 1e-9 and abs(safe_eval("√16") - 4) < 1e-9
assert abs(safe_eval("sin(30)") - 0.5) < 1e-9          # degrees
assert abs(safe_eval("log(1000)") - 3) < 1e-9          # base 10
assert abs(safe_eval("ln(e)") - 1) < 1e-9
assert abs(safe_eval("2*pi") - 6.283185307) < 1e-6
for bad in ["20 m/s / 5 s", "1/0", "2**99999", "__import__('os')", "x+1", "", "()"]:
    with self.assertRaises(CalcError): safe_eval(bad)
# format_number
assert format_number(4.0) == "4"
assert format_number(24.5) == "24.5"
assert format_number(1/3) == "0.3333"
assert format_number(-2.0) == "-2"
assert format_number(6.02e23) == "6.02e+23"
# render_markers
assert render_markers("a = <<20/5>> = 4 m/s^2") == "a = 20 ÷ 5 = 4 m/s^2"
assert render_markers("<<9.8*2>> = 19.6") == "9.8 × 2 = 19.6"
assert render_markers("<<20/5>> = 4 = 4") == "20 ÷ 5 = 4"
assert render_markers("<<20/5>> = 4 = 10 m/s") == "20 ÷ 5 = 4 m/s"
assert render_markers("<<20 m/s / 5 s>> fails") == "20 m/s / 5 s fails"
assert render_markers("total <<20/5") == "total 20/5"
# fix_plain_arithmetic
assert fix_plain_arithmetic("so 20/5 = 10 m/s^2") == "so 20/5 = 4 m/s^2"
assert fix_plain_arithmetic("3 × 4 = 13.") == "3 × 4 = 12."
for keep in ["10/3 = 3.33", "In 2023-24 the ratio was 1:2", "F = m a", "1. 2 + 2 = 4", "20 ÷ 5 = 4"]:
    assert fix_plain_arithmetic(keep) == keep
```

- [ ] **Step 2: Run tests — expect FAIL** (`ModuleNotFoundError: core.services.calculator`)

- [ ] **Step 3: Implement `calculator.py`**
  - `safe_eval`: normalise (`×`→`*`, `÷`→`/`, `−`→`-`, `^`→`**`, `√N`/`√(…)`→`sqrt(…)`, strip commas between digits, `N%`→`(N/100)`), then `ast.parse(mode="eval")` and walk an allow-list: numbers, `+ - * / ** %` binary ops, unary `+ -`, calls to `sqrt sin cos tan asin acos atan log ln abs round` (trig in degrees; `log` base 10), names `pi e`. Reject exponents with `|exp| > 100`, non-finite results, `ZeroDivisionError` → `CalcError`.
  - `format_number`: integers (within 1e-9) without decimals; `|x| >= 1e9` or `0 < |x| < 1e-4` → `f"{x:.3g}"`; otherwise round to 4 decimals and strip trailing zeros.
  - `render_markers`: for each `<<expr>>` followed by ` = R`: display expr with `/`→`÷`, `*`→`×` (and `**`→`^`), keep our ` = R`, drop any immediately following ` = <number>` the model repeated. Markers without a valid expression: drop the `<<`/`>>` only. A trailing unclosed `<<` is dropped.
  - `fix_plain_arithmetic`: regex for a pure numeric chain `n (op n)+ = r` with ops `+ - * / × ÷` (no `x`, no `:`), not preceded by a letter, digit, `.` or `-`, and not followed by a letter, a digit, or `.`+digit (a sentence-ending `.` is fine); a leading `N. ` list number is not part of the chain. Replace `r` only when `round(value, decimals_written_in_r) != r`.

- [ ] **Step 4: Run tests — expect PASS**

### Task 2: Calculator inside generation

**Files:**
- Modify: `backend/core/services/llm_service.py`
- Test: `backend/core/test_llm_service.py`

**Interfaces:**
- Consumes: `safe_eval`, `format_number`, `render_markers`, `fix_plain_arithmetic`, `CalcError` (Task 1).
- Produces:
  - `CALCULATOR_INSTRUCTIONS: str` (appended to the system message when `calculator=True`).
  - `run_with_calculator(next_piece: Callable[[], Optional[str]], inject: Callable[[str], None], max_injections: int = 50) -> str` — raw text including markers and injected results; `next_piece()` returns the next decoded text piece or `None` when generation ends.
  - `generate(messages, temperature=0.7, max_tokens=2048, calculator=True) -> str` — same signature as today plus `calculator`; returns `fix_plain_arithmetic(render_markers(raw))` (with `calculator=False`: raw text, no post-processing — used by the baseline eval).

- [ ] **Step 1: Write the failing tests** (no model loaded; fakes only)

```python
def fake(pieces):
    it = iter(pieces); injected = []
    return (lambda: next(it, None)), injected.append, injected

nxt, inj, injected = fake(["Speed ", "<<20", "/5", ">", ">", " m/s."])
raw = run_with_calculator(nxt, inj)
assert injected == [" = 4"]
assert raw == "Speed <<20/5>> = 4 m/s."
assert render_markers(raw) == "Speed 20 ÷ 5 = 4 m/s."

nxt, inj, injected = fake(["<<20 m/s / 5 s>>", " done"])          # invalid expression
assert run_with_calculator(nxt, inj) == "<<20 m/s / 5 s>> done" and injected == []

nxt, inj, injected = fake(["<<1+1>>"] * 60)                          # injection cap
run_with_calculator(nxt, inj, max_injections=50); assert len(injected) == 50

nxt, inj, injected = fake(["a <<2", "+2"])                            # never closed
assert run_with_calculator(nxt, inj) == "a <<2+2" and injected == []

assert "<<" in CALCULATOR_INSTRUCTIONS and ">>" in CALCULATOR_INSTRUCTIONS
```

- [ ] **Step 2: Run tests — expect FAIL** (`ImportError: run_with_calculator`)

- [ ] **Step 3: Implement**
  - `run_with_calculator`: append each piece to `text`; after each, if the last `<<` (at index ≥ the last handled position) has a `>>` after it, take the expression between them, `safe_eval` it; on success call `inject(" = " + format_number(v))` and append the same string to `text`; mark handled either way; stop injecting after `max_injections`.
  - `CALCULATOR_INSTRUCTIONS` (exact copy):
    `"Calculator: never do arithmetic in your head. Whenever you calculate, write only the calculation between << and >>, for example <<20/5>>, and the exact result will be written after it for you, like <<20/5>> = 4. Inside the markers use only numbers, + - * / ^ ( ) and sqrt(); no units or words. Write the units after the result."`
  - `_run_local`: build the prompt with `tokenizer.apply_chat_template(json.dumps(messages), add_generation_prompt=True)`, falling back to the existing `_phi3_prompt` if that raises; drive `run_with_calculator` with `next_piece` = generate one token and decode it through `tokenizer.create_stream()`, and `inject` = `generator.append_tokens(tokenizer.encode(s))`. Stop at `is_done()` or when the new-token budget is spent.
  - Hold `_local_lock` for the whole call as today.

- [ ] **Step 4: Run tests — expect PASS**; also `manage.py check`.

### Task 3: Accuracy check command (and baseline)

**Files:**
- Create: `backend/core/eval/accuracy_questions.json`
- Create: `backend/core/eval/__init__.py`, `backend/core/eval/grading.py`
- Create: `backend/core/management/commands/eval_accuracy.py`
- Test: `backend/core/test_grading.py`

**Interfaces:**
- Consumes: `generate(..., calculator=...)` (Task 2); `llm_service.LOCAL_DIR`.
- Produces: `grade(answer: str, item: dict) -> bool`; command `python manage.py eval_accuracy [--model-dir PATH] [--no-calculator] [--label NAME]` printing one PASS/FAIL line per question and `Score: X/12 (label)`, and writing `backend/core/eval/results-<label>.json` (question, answer, passed, seconds).

- [ ] **Step 1: Write the failing tests**

```python
num = {"question": "...", "expect_number": 4, "tolerance": 0.01}
assert grade("So the acceleration is 4 m/s^2.", num)
assert not grade("So the acceleration is 10 m/s^2.", num)
assert grade("a = 20 ÷ 5 = 4", num)                      # last number counts
assert not grade("4 options... the answer is 10", num)     # last number wins
kw = {"question": "...", "expect_any": ["newton"]}
assert grade("The SI unit is the Newton (N).", kw) and not grade("joule", kw)
```

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement**
  - `grade`: `expect_number` → the last number in the answer (commas stripped) within `tolerance` (relative, default 0.01); `expect_any` → case-insensitive substring match on any.
  - `accuracy_questions.json`: 12 class 9/10 items — 8 numeric (e.g. car 0→20 m/s in 5 s acceleration = 4; F = m a with m=12 kg a=2.5 → 30; KE of 2 kg at 3 m/s → 9; speed 150 km in 2.5 h → 60; moles in 36 g water → 2; density 250 g / 50 cm³ → 5; 15% of 640 → 96; area of circle r=7 using π → 153.94 tol 0.01), 4 factual (`expect_any`: SI unit of force "newton"; powerhouse of the cell "mitochondria"; chemical formula of water "H2O"; Newton's third law "opposite").
  - Command: set `llm_service.LOCAL_DIR` from `--model-dir` before the first `generate`; system prompt = the GENERAL chat prompt from `views._build_system_prompt("GENERAL", "9th", "")`; temperature 0.2; `calculator=not no_calculator`.

- [ ] **Step 4: Run tests — expect PASS**

- [ ] **Step 5: Baseline** (old setup, ≈ 10 min, run in background):
  `manage.py eval_accuracy --model-dir llm_model\phi-3.5-mini-int4 --no-calculator --label phi35-baseline`
  Expected: prints a score; record it.

### Task 4: Phi-4-mini, steadier prompts, comparison

**Files:**
- Modify: `backend/core/services/llm_service.py` (defaults: `LOCAL_REPO`, `LOCAL_SUBFOLDER`, `LOCAL_DIR` → Global Constraints values)
- Modify: `backend/core/views.py` (`_build_system_prompt`, chatbot/paper `generate` calls, paper prompt)
- Modify: `backend/core/management/commands/download_llm.py` (help text sizes: 4.9 GB)
- Test: `backend/core/test_views_prompts.py`

**Interfaces:**
- Consumes: `generate(messages, temperature, max_tokens, calculator=True)`.
- Produces: `paper_token_budget(num_questions: int) -> int` in `views.py`.

- [ ] **Step 1: Write the failing tests**

```python
p = _build_system_prompt("GENERAL", "9th", "")
assert "step by step" in p.lower() and "not sure" in p.lower() and "latex" in p.lower()
r = _build_system_prompt("RAG", "9th", "NOTES TEXT")
assert "NOTES TEXT" in r and "only" in r.lower()
assert paper_token_budget(4) == 740 and paper_token_budget(10) == 1400 and paper_token_budget(30) == 1400
```

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement**
  - Prompts: GENERAL — answer step by step, plain text only (no LaTeX or Markdown tables), say "I'm not sure" rather than guess. RAG — answer only from the notes; if they don't cover it, say so. Paper prompt — answer guidelines must show working with the calculator; MCQ key letter must match the computed value.
  - `paper_token_budget(n) = min(300 + 110 * n, 1400)`; chat `max_tokens=700`.
  - Temperatures: chat (both modes) 0.2; paper 0.4.

- [ ] **Step 4: Run tests — expect PASS**

- [ ] **Step 5: Download** `manage.py download_llm` (≈ 4.9 GB, resumable; run in background). Expected: "Built-in AI model is ready." and `.complete` in `llm_model\phi-4-mini-int4`.

- [ ] **Step 6: New score:** `manage.py eval_accuracy --label phi4-calculator`. Expected: score ≥ baseline and no numeric item wrong because of arithmetic; if lower, inspect failures before continuing.

- [ ] **Step 7: Free space:** delete `backend\llm_model\phi-3.5-mini-int4` only after Step 6 passes.

### Task 5: End-to-end check and docs

**Files:**
- Modify: `SETUP.md` (model name Phi-4-mini-instruct, download ≈ 5 GB total, timings from Task 4/this task, `eval_accuracy` and calculator explained in section 1, troubleshooting)
- Regenerate: `SETUP.pdf` from `SETUP.md` (use the pdf skill)

- [ ] **Step 1:** Restart the `backend` preview; log shows "Built-in AI model ready" and "Search model ready".
- [ ] **Step 2:** Through the website: upload a text PDF as admin (toast "added to the knowledge base"), ask a notes-mode question about it, generate a 4-question easy paper. Expected: no `<<`/`>>` in either output; every `a ÷ b = c` correct; record timings.
- [ ] **Step 3:** Delete the test upload; update SETUP.md; regenerate SETUP.pdf; full test suite passes.
