# Built-in AI accuracy upgrade — design

Date: 2026-12-20 · Size: small change · Status: awaiting approval

## Intent

The chatbot and practice-paper generator run fully offline on a built-in model (Phi-3.5-mini). It makes
visible mistakes, e.g. an answer key that said 20 ÷ 5 = 10. The project will be demonstrated and
examined, so wrong answers are costly. Goal: as few mistakes as a laptop-sized model allows, with
arithmetic that is always exact. No model can be guaranteed mistake-free; this reduces mistakes, and
removes arithmetic slips entirely.

## Goals

- Replace Phi-3.5-mini with **Phi-4-mini-instruct** (Microsoft, int4 CPU ONNX, 4.9 GB): stronger at maths
  and general answers.
- **Calculator:** every calculation the model makes is computed exactly by the backend, not by the model.
- Steadier answers: lower randomness for factual answers; clearer instructions per mode.
- Still fully offline after the one-time download; no API keys.
- Keep waits reasonable: chat answer ≈ 1–1.5 min, practice paper ≈ 3 min on this laptop.

## Non-goals

- A second "self-check" pass over answer keys (option 3: rejected by the user for the extra wait).
- Other parts of the site (Videos page placeholders, styling): untouched unless asked separately.
- GPU acceleration (this laptop's Radeon graphics isn't usable by onnxruntime-genai on Windows CPU build).

## Anti-goals (failure even if it "works")

- Calculator markers or raw tokens showing up in what students see.
- Any network call at run time.
- Breaking uploads, the local knowledge base, or existing data.

## Constraints

- AMD Ryzen 7 5850U (8 cores), 11.8 GB RAM, ~20 GB free disk, CPU only.
- onnxruntime-genai 0.20 (supports appending tokens mid-generation, which the calculator relies on).
- Frontend has no request timeout, so longer answers don't break the pages.

## Approaches considered

1. **Upgrade model + calculator** — chosen. Better reasoning overall and exact arithmetic, ~20–30% slower.
2. Upgrade + calculator + self-check pass — fewest mistakes, but a paper takes ~5 min. Rejected for the wait.
3. A 7B-class model — better still, but too slow and too large for 11.8 GB RAM on CPU. Ruled out.

## Design

**Model.** Download `microsoft/Phi-4-mini-instruct-onnx`, folder
`cpu_and_mobile/cpu-int4-rtn-block-32-acc-level-4`, into `backend/llm_model/phi-4-mini-int4/` with the
existing resumable downloader (`manage.py download_llm`). Prompt in Phi-4's chat format. Once the new model
passes the tests, delete `backend/llm_model/phi-3.5-mini-int4/` to free 2.8 GB (builder's call).

**Calculator.** The system prompt tells the model to write each calculation as `<<expression>>`.
While generating, when the model closes a marker, the backend evaluates the expression with a safe
evaluator (numbers, + − × ÷, powers, brackets, square root, common functions, π; no other code), appends
`= result` to the model's text, and lets it continue from the exact value. Shown to the student as
`20 ÷ 5 = 4`, never as markers.

**Safety net.** After generation, plain-text sums the model wrote without the marker
(e.g. `20/5 = 10`) are re-checked; a wrong result is corrected in place.

**Steadier answers.** Lower sampling randomness (chat ≈ 0.2, paper ≈ 0.4 to keep question variety).
Tighter instructions: show working step by step; in notes mode answer only from the notes and say so if
the notes don't cover it; in general mode say when unsure rather than guess.

**Proof it's better.** A small accuracy check: ~12 class 9/10 questions with known answers
(arithmetic word problems, physics/chemistry formulas, definitions) run against old and new setups;
results reported side by side. Unit tests for the evaluator and the post-check. End-to-end check
through the website (upload → chat → paper).

**Docs.** SETUP.md updated (model name, size, timings); SETUP.pdf regenerated to match.

## Left to the builder

Exact marker detection during token streaming, the evaluator's function list, regexes for the safety
net, final temperature values, and the accuracy question set.
