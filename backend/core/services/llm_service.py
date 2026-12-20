# core/services/llm_service.py
"""
One entry point for text generation: generate(messages, ...).

All answers come from a model that runs inside the backend, on this computer's CPU:
Microsoft Phi-4-mini-instruct (int4 ONNX, about 4.9 GB) in backend/llm_model/.
No API key and no online service are used. `python manage.py download_llm` fetches the
model files once; after that the app works offline. Calculations the model makes are
computed exactly by calculator.py (see run_with_calculator).
"""
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from .calculator import CalcError, safe_eval, format_number, finish_answer

logger = logging.getLogger(__name__)

CALCULATOR_INSTRUCTIONS = (
    # Tested wording: "the exact result will be added for you" made Phi-4 stop after a sum and say
    # the result "will be calculated next"; "keep writing; the result appears" did not.
    "Calculator: you have an exact calculator. To use it, write the numbers to calculate between << "
    "and >> and keep writing; the result appears straight after >>, for example KE = <<0.5*2*3^2>> = 9 J, "
    "or a = <<20/5>> = 4 m/s^2. Use it on every line where you work out a number: never work out a "
    "number in your head, and always finish the answer yourself with the result and its units. Inside "
    "the markers use only numbers, + - * / ^ ( ) and sqrt(); no units or words. Copy each result "
    "exactly in later steps."
)

MODELS_ROOT = Path(__file__).resolve().parents[2] / 'llm_model'
LOCAL_REPO = os.environ.get('LOCAL_LLM_REPO', 'microsoft/Phi-4-mini-instruct-onnx')
LOCAL_SUBFOLDER = os.environ.get('LOCAL_LLM_SUBFOLDER', 'cpu_and_mobile/cpu-int4-rtn-block-32-acc-level-4')
LOCAL_DIR = Path(os.environ.get('LOCAL_LLM_DIR', MODELS_ROOT / 'phi-4-mini-int4'))
# Upper limit on any one answer; each caller asks for less (chat 700, papers up to 1400)
LOCAL_MAX_NEW_TOKENS = int(os.environ.get('LOCAL_LLM_MAX_TOKENS', '1400'))


class LLMUnavailable(Exception):
    """The built-in model could not produce an answer."""


# ── Download (one time) ────────────────────────────────────────────────────────

def download_local_model(progress=None):
    """Download the model's files into LOCAL_DIR (resumable; skips files already complete).
    Plain HTTP with Range requests, so an interrupted download continues where it stopped."""
    from filelock import FileLock

    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    if (LOCAL_DIR / '.complete').exists():
        return LOCAL_DIR
    # Only one process downloads; another one (e.g. the server while manage.py download_llm runs) waits
    with FileLock(str(LOCAL_DIR / '.download.lock')):
        return _download_files(progress)


def _download_files(progress):
    import httpx
    from huggingface_hub import HfApi

    marker = LOCAL_DIR / '.complete'
    if marker.exists():
        return LOCAL_DIR

    prefix = f'{LOCAL_SUBFOLDER}/'
    files = [(s.rfilename[len(prefix):], s.size)
             for s in HfApi().model_info(LOCAL_REPO, files_metadata=True).siblings
             if s.rfilename.startswith(prefix)]
    total = sum(size for _, size in files)
    done_before = 0

    for name, size in files:
        target = LOCAL_DIR / name
        if target.exists() and target.stat().st_size == size:
            done_before += size
            continue
        part = target.with_name(target.name + '.part')
        url = f'https://huggingface.co/{LOCAL_REPO}/resolve/main/{prefix}{name}'
        for attempt in range(20):
            have = part.stat().st_size if part.exists() else 0
            if have >= size:
                break
            try:
                headers = {'Range': f'bytes={have}-'} if have else {}
                with httpx.stream('GET', url, headers=headers, follow_redirects=True,
                                  timeout=httpx.Timeout(60, connect=30)) as r:
                    r.raise_for_status()
                    if have and r.status_code != 206:      # server ignored Range: start over
                        have = 0
                    with open(part, 'ab' if have else 'wb') as f:
                        for chunk in r.iter_bytes(1 << 20):
                            f.write(chunk)
                            have += len(chunk)
                            if progress:
                                progress(done_before + have, total)
            except (httpx.HTTPError, OSError) as e:
                logger.warning(f"Download of {name} interrupted ({e}); retrying ({attempt + 1}/20)")
                time.sleep(min(30, 2 ** attempt))
        if not part.exists() or part.stat().st_size != size:
            raise RuntimeError(f'Could not download {name} for the local model.')
        part.replace(target)
        done_before += size

    marker.write_text(LOCAL_REPO)
    return LOCAL_DIR


# ── Running the model (onnxruntime-genai) ──────────────────────────────────────

_local = None
_local_lock = threading.Lock()      # one generation at a time; the model uses every CPU core


def _load_local():
    global _local
    if _local is None:
        import onnxruntime_genai as og

        model_dir = download_local_model()
        t = time.time()
        model = og.Model(str(model_dir))
        _local = (og, model, og.Tokenizer(model))
        logger.warning(f"Built-in AI model ready (loaded in {time.time() - t:.0f}s).")
    return _local


def _phi3_prompt(messages):
    parts = [f"<|{m['role']}|>\n{m['content']}<|end|>\n" for m in messages]
    return ''.join(parts) + '<|assistant|>\n'


def _chat_prompt(tokenizer, messages):
    """The model's own chat format when its tokenizer knows it, else the Phi-3 format."""
    try:
        return tokenizer.apply_chat_template(json.dumps(messages), add_generation_prompt=True)
    except Exception:
        return _phi3_prompt(messages)


# One worked exchange shown before the real question: in testing, Phi-4-mini used the calculator
# on almost every line after seeing it, against about half the lines with the instructions alone.
CALCULATOR_EXAMPLE = [
    {'role': 'user', 'content': 'A 2 kg ball moves at 3 m/s. Find its kinetic energy.'},
    {'role': 'assistant', 'content': 'KE = 1/2 × m × v^2\nKE = <<0.5*2*3^2>> = 9 J\n\n'
                                     'The kinetic energy of the ball is 9 J.'},
]


def _with_calculator(messages):
    messages = [dict(m) for m in messages]
    if messages and messages[0]['role'] == 'system':
        messages[0]['content'] = messages[0]['content'].rstrip() + '\n\n' + CALCULATOR_INSTRUCTIONS
    else:
        messages.insert(0, {'role': 'system', 'content': CALCULATOR_INSTRUCTIONS})
    return messages[:1] + [dict(m) for m in CALCULATOR_EXAMPLE] + messages[1:]


def repetition_loop_start(text: str, min_period: int = 20, max_period: int = 300,
                          repeats: int = 3) -> Optional[int]:
    """If text ends with one block of 20–300 characters written `repeats` times in a row (a small
    model stuck in a loop), the index where the second copy starts, so one copy is kept; else None.
    Short repeats ("the the", "= 0.333") are ordinary text and are left alone."""
    n = len(text)
    window = text[n - repeats * min_period:] if n >= repeats * min_period else ''
    # a tail that repeats in short units (blanks "_____", "= 2 = 2 = 2") is not a loop: leave it
    if not window or any(window[q:] == window[:-q] for q in range(1, min_period)):
        return None
    for p in range(min_period, min(max_period, n // repeats) + 1):
        tail = text[n - p:]
        if all(text[n - (k + 1) * p:n - k * p] == tail for k in range(1, repeats)):
            return n - (repeats - 1) * p
    return None


def run_with_calculator(next_piece: Callable[[], Optional[str]], inject: Callable[[str], None],
                        max_injections: int = 50) -> str:
    """Collect the model's text piece by piece. Each time a <<expression>> closes, evaluate it
    exactly and hand ' = result' to the model (inject) so it continues from the true value.
    Stops early if the model starts repeating itself (in testing, a paper's last answer repeated
    one phrase until the length limit: a minute of wasted writing).
    Returns the raw text, markers and injected results included."""
    text, handled, injections = '', 0, 0
    while (piece := next_piece()) is not None:
        text += piece
        loop = repetition_loop_start(text)
        if loop is not None:
            logger.warning("Built-in model started repeating itself; stopped it")
            return text[:loop].rstrip()
        while injections < max_injections:
            start = text.find('<<', handled)
            end = text.find('>>', start + 2) if start != -1 else -1
            if end == -1:
                break
            handled = end + 2
            try:
                value = safe_eval(text[start + 2:end])
            except CalcError:
                continue
            # The model receives the result after the whole piece it just wrote ('>>.' or '>>\n'
            # can be one piece), so the text records it there too: it must match what the model
            # continues from. render_markers tidies '<<a>>. = 4' into 'a = 4.' for the student.
            result = ' = ' + format_number(value)
            inject(result)
            text += result
            handled = len(text)
            injections += 1
    return text


def _run_local(messages, temperature, max_tokens, calculator, on_text=None):
    with _local_lock:
        og, model, tokenizer = _load_local()
        if calculator:
            messages = _with_calculator(messages)
        input_tokens = tokenizer.encode(_chat_prompt(tokenizer, messages))
        budget = min(max_tokens, LOCAL_MAX_NEW_TOKENS)

        params = og.GeneratorParams(model)
        params.set_search_options(
            max_length=len(input_tokens) + budget + 400,     # room for injected calculator results
            do_sample=temperature > 0, temperature=max(temperature, 0.01),
            top_p=0.9, top_k=40,
        )
        generator = og.Generator(model, params)
        t0 = time.time()
        generator.append_tokens(input_tokens)         # reading the prompt: ~0.04 s per token on a laptop CPU
        stream = tokenizer.create_stream()
        produced = [0]

        def next_piece():
            if generator.is_done() or produced[0] >= budget:
                return None
            generator.generate_next_token()
            produced[0] += 1
            piece = stream.decode(generator.get_next_tokens()[0])
            if on_text and piece:
                on_text(piece)
            return piece

        def inject(s):
            generator.append_tokens(tokenizer.encode(s))
            if on_text:
                on_text(s)

        logger.warning(f"Built-in model: read {len(input_tokens)} prompt tokens in {time.time() - t0:.0f}s")
        t = time.time()
        raw = run_with_calculator(next_piece, inject, max_injections=50 if calculator else 0)
        del generator
        logger.warning(f"Built-in model: {produced[0]} tokens in {time.time() - t:.0f}s")
        return raw.strip()


# ── Public API ─────────────────────────────────────────────────────────────────

def generate(messages, temperature=0.7, max_tokens=2048, calculator=True, on_text=None):
    """messages: [{'role': 'system'|'user'|'assistant', 'content': str}, ...] -> answer text.
    With calculator=True the model's calculations are computed exactly (see calculator.py).
    on_text, if given, receives each piece of raw text as it is written (calculator results
    included), so the website can show the answer while it is being written; the returned
    text is the finished, checked answer."""
    try:
        raw = _run_local(messages, temperature, max_tokens, calculator, on_text=on_text)
        return finish_answer(raw) if calculator else raw
    except Exception as e:
        logger.exception("Built-in model failed")
        raise LLMUnavailable(f'The built-in AI model could not run: {e}') from e


def warm_up():
    """At server start, in the background: load the model (and the search model) now,
    so the first question or upload doesn't wait for them."""
    threading.Thread(target=_warm_up, daemon=True).start()


def _warm_up():
    try:
        with _local_lock:
            _load_local()
    except Exception as e:
        logger.warning(f"Built-in model warm-up failed: {e}")
    try:
        from .vector_store import get_embedder
        get_embedder()
    except Exception as e:
        logger.warning(f"Search model warm-up failed: {e}")
