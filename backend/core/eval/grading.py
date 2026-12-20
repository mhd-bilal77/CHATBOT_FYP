# core/eval/grading.py
"""Marks one answer from the built-in model against a question with a known answer."""
import re

_NUMBER = re.compile(r'-?\d+(?:,\d{3})*(?:\.\d+)?')


def _numbers(text: str):
    text = re.sub(r'\^\s*-?\d+|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+', ' ', text)      # unit powers: m/s^2, cm³
    text = re.sub(r'(?<=[A-Za-z])\d+', ' ', text)                 # digits glued to units/formulas: s2, H2O
    return [float(n.replace(',', '')) for n in _NUMBER.findall(text)]


def grade(answer: str, item: dict) -> bool:
    """expect_number: the last number on the FIRST 'Final answer:' line, ignoring numbers that only
    repeat the question, is within `tolerance` (relative, default 1%). The model often goes on to
    ask and answer a follow-up question, so later lines and later 'Final answer:' lines don't count.
    Without such a line, the last number of the whole answer is used.
    expect_any: any keyword appears."""
    if 'expect_number' in item:
        given = set(_numbers(item.get('question', '')))

        def result_numbers(line):
            line = re.sub(r'\([^()]*\)', ' ', line)               # bracketed working: (36 g ÷ 18 g/mol)
            return [n for n in _numbers(line) if n not in given]

        numbers = []
        # a line that starts with 'Final answer' (markdown bold allowed); the answer may be on it
        # or on the next non-empty line
        match = re.search(r'^\W*final answer\W*(.*)((?:\n\s*)*)(.*)', answer, flags=re.I | re.M)
        if match:
            numbers = result_numbers(match.group(1)) or result_numbers(match.group(3))
        if not numbers:
            numbers = _numbers(answer)
        if not numbers:
            return False
        expected = float(item['expect_number'])
        # 0.2%: allows ordinary rounding (73 for 72.9) but not arithmetic slips (106616 for 107016)
        return abs(numbers[-1] - expected) <= item.get('tolerance', 0.002) * max(1.0, abs(expected))
    return any(k.lower() in answer.lower() for k in item.get('expect_any', []))
