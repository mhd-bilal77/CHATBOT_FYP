# core/services/calculator.py
"""
Exact arithmetic for the built-in AI model.

The model is told to write each calculation as <<expression>>. llm_service evaluates it here
and gives the model the exact result, so the model never does arithmetic in its head.

  safe_eval            evaluate a pure numeric expression (no names, no code)
  format_number        show a result the way a student would write it
  render_markers       turn the model's raw text (with markers) into what students see
  fix_plain_arithmetic correct sums the model wrote without markers, e.g. "20/5 = 10"
"""
import ast
import math
import operator
import re

__all__ = ['CalcError', 'safe_eval', 'format_number', 'render_markers', 'fix_plain_arithmetic',
           'finish_answer']


class CalcError(ValueError):
    """The text is not a numeric expression this calculator accepts."""


def _deg(f):
    return lambda x: f(math.radians(x))


def _inv_deg(f):
    return lambda x: math.degrees(f(x))


_FUNCS = {
    'sqrt': math.sqrt,
    'sin': _deg(math.sin), 'cos': _deg(math.cos), 'tan': _deg(math.tan),     # degrees, as in class 9/10
    'asin': _inv_deg(math.asin), 'acos': _inv_deg(math.acos), 'atan': _inv_deg(math.atan),
    'log': math.log10, 'ln': math.log,
    'abs': abs, 'round': round,
}
_CONSTS = {'pi': math.pi, 'π': math.pi, 'e': math.e}
_BINOPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MAX_EXPONENT = 100


# Units written after a number ('1,250 kg', '18 m/s', '4200 J/(kg °C)', '9.8 m/s^2') don't change
# its value; the model often writes them inside the markers, so they are dropped before evaluating.
_UNIT_WORD = r'[A-Za-zΩµ°][A-Za-zΩµ°]*(?:\^-?\d+|[²³])?'
_UNIT = rf'{_UNIT_WORD}(?:\s*/\s*\(?{_UNIT_WORD}(?:\s+{_UNIT_WORD})*\)?|\s+{_UNIT_WORD})*'
_NAMES = r'(?:sqrt|sin|cos|tan|asin|acos|atan|log|ln|abs|round|pi|e)\b'
_NUMBER_UNIT = re.compile(
    rf'(\d+(?:,\d{{3}})*(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(?!{_NAMES})(?![eE][+-]?\d){_UNIT}')


def _normalise(expr: str) -> str:
    s = expr.strip()
    for a, b in (('×', '*'), ('÷', '/'), ('−', '-'), ('–', '-'), ('π', 'pi')):
        s = s.replace(a, b)
    s = _NUMBER_UNIT.sub(r'\1', s)
    s = s.replace('^', '**')
    s = s.replace('√(', 'sqrt(')
    s = re.sub(r'√\s*(\d+(?:\.\d+)?)', r'sqrt(\1)', s)
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)                 # 1,200 -> 1200
    s = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'(\1/100)', s)              # 20% -> (20/100)
    return s


def _round(x, ndigits=0):
    # ndigits is limited: round(5, -10**7) builds a ten-million-digit number
    if ndigits != int(ndigits) or not 0 <= ndigits <= 10:
        raise CalcError('round() keeps 0 to 10 decimals')
    return round(x, int(ndigits))


def _eval(node):
    # Everything is computed in floats: big-integer arithmetic (nested powers like
    # ((9**100)**100)**100) could otherwise run for minutes while the model waits.
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > _MAX_EXPONENT:
            raise CalcError('exponent too large')
        return _BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCS and not node.keywords):
        func = _round if node.func.id == 'round' else _FUNCS[node.func.id]
        return float(func(*[_eval(a) for a in node.args]))
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    raise CalcError(f'not allowed in a calculation: {type(node).__name__}')


def safe_eval(expr: str) -> float:
    s = _normalise(expr or '')
    if not s:
        raise CalcError('empty expression')
    try:
        value = _eval(ast.parse(s, mode='eval'))
        if isinstance(value, complex) or not math.isfinite(value):
            raise CalcError('result is not a finite real number')
        return float(value)
    except CalcError:
        raise
    except (SyntaxError, ArithmeticError, ValueError, TypeError, MemoryError, RecursionError) as e:
        raise CalcError(str(e) or type(e).__name__) from e


def format_number(x: float) -> str:
    if abs(x) >= 1e9 or 0 < abs(x) < 1e-4:
        return f'{x:.3g}'
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    text = f'{round(x, 4):.4f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


_NUM = r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?'


def _pretty(expr: str) -> str:
    s = expr.strip().replace('**', '^')
    s = re.sub(r'(?<=[A-Za-zΩµ°])/(?=[A-Za-zΩµ°(])', '\x01', s)    # a unit's slash: m/s, J/(kg °C)
    s = re.sub(r'\s*/\s*', ' ÷ ', s).replace('\x01', '/')
    return re.sub(r'\s*\*\s*', ' × ', s)


# A calculator marker with its injected result. The result is handed to the model after the
# whole text piece that closed the marker, so punctuation or a line break the model wrote in that
# piece can sit between '>>' and '= result' ('<<20/5>>. = 4'); it is moved after the result.
_MARKER_RESULT = re.compile(
    rf'<<([^<>]*?)>>(?P<punct>[.,;:!?]*)(?P<space>\s*)=\s*({_NUM})(?:\s*=\s*{_NUM})?')
# What can appear inside a calculator marker; anything else (C++ 'cout << x;') is left alone
_MATHLIKE = r'[\d\s.,+\-*/^()%√π×÷−–a-z]*'


def _render(text: str, fixes: list) -> str:
    def shown(m):
        tail = m.group('punct') + ('\n' if '\n' in m.group('space') else '')
        written = m.group(4)
        try:
            exact = format_number(safe_eval(m.group(1)))
        except CalcError:
            exact = written
        # The model sometimes types on after the injected result ('= 107016' + '.8'): the digits
        # it glued on are not the calculator's, so show the exact result and note the bad number
        if written != exact and written.startswith(exact):
            fixes.append((written, exact))
            written = exact
        return f'{_pretty(m.group(1))} = {written}{tail}'

    # <<expr>> = result [= anything the model repeated]  ->  expr = result
    text = _MARKER_RESULT.sub(shown, text)
    # markers the calculator could not evaluate: keep the text, drop the markers
    text = re.sub(rf'<<({_MATHLIKE})>>', r'\1', text)
    return re.sub(rf'<<({_MATHLIKE})$', r'\1', text)        # marker cut off by the length limit


def render_markers(text: str) -> str:
    return _render(text, [])


_PLAIN_NUM = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'      # 12, 2.5, 1,250
_PLAIN_SUM = re.compile(
    rf'(?<![\w.,\-])({_PLAIN_NUM}(?:\s*[+\-*/×÷]\s*{_PLAIN_NUM})+)\s*=\s*(-?{_PLAIN_NUM})'
    r'(?![\w²³^]|[.,]\d|\s*[+×*/÷^]|\s*-\s*\d)')
_LIST_MARK = re.compile(r'^\s*(?:[-*•]|\d+[.)])?\s*$')


def _starts_a_sum(before: str) -> bool:
    """True when the text before a candidate sum shows it is a whole sum, not the tail of a longer
    expression such as ½ × 2 × 9, x/2 + 3, 0^2 + 2 × 5 or 10:30 - 2."""
    line = before.rsplit('\n', 1)[-1]
    if _LIST_MARK.match(line):                        # start of a line or of a list item
        return True
    stripped = line.rstrip()
    if stripped == line:                              # glued to what comes before: '10:30', 'x/2'
        return False
    # 'a = 20/5 = 10', 'Step 2: 20/5 = 10', 'so 20/5 = 10'
    return stripped[-1] in '=:' or stripped[-1].isalpha()


_RANGE = re.compile(r'\d+-\d+')                       # 'pages 10-20', not a subtraction


_RESULT_END = r'(?![\w²³^]|[.,]\d|\s*[+×*/÷^]|\s*-\s*\d)'
# 'KE = 0.225 * 324' on one line and 'KE = 73.38 J' on the next. Between them only blank lines and
# up to two short labels ending in ':' ('Calculate the area:'); a sentence between may mean the
# later result is about something else, so it stops the check.
# The sum is the whole right-hand side of its line, so powers, brackets and units are safe to include
# here ('Area = 3.1416 × 7^2', 'KE = 1/2 * 0.45 * (18)^2', '3.1416 × (7 cm)^2'), unlike in a sum
# found mid-sentence. safe_eval ignores the units.
_TERM = rf'\(*[ \t]*{_PLAIN_NUM}(?:[ \t]*{_UNIT_WORD})?[ \t]*\)*'
_LABEL_LINE = r'(?:[ \t]*|[^\n=\d]{1,60}:[ \t]*)\n'
_TWO_LINE_SUM = re.compile(
    rf'^([ \t]*(?P<var>[A-Za-zΔ][\w]*)[ \t]*=[ \t]*)'
    rf'(?P<sum>{_TERM}(?:[ \t]*[+\-*/×÷^][ \t]*{_TERM})+)[ \t]*\n'
    rf'(?P<gap>(?:[ \t]*\n)*(?:{_LABEL_LINE}){{0,2}}(?:[ \t]*\n)*[ \t]*(?P=var)[ \t]*=[ \t]*)'
    rf'(?P<res>-?{_PLAIN_NUM}){_RESULT_END}',
    re.MULTILINE)


def _wrong(value: float, written: str) -> bool:
    """True when the written result is not the value, allowing for the decimals the model chose."""
    written = written.replace(',', '')
    decimals = len(written.split('.')[1]) if '.' in written else 0
    return round(value, decimals) != round(float(written), decimals)


def _fix(text: str, fixes: list) -> str:
    def check(m):
        if not _starts_a_sum(m.string[:m.start()]) or _RANGE.fullmatch(m.group(1)):
            return m.group(0)
        try:
            value = safe_eval(m.group(1))
        except CalcError:
            return m.group(0)
        if not _wrong(value, m.group(2)):
            return m.group(0)
        fixes.append((m.group(2), format_number(value)))
        return m.group(0)[:m.start(2) - m.start(0)] + format_number(value)

    def check_two_lines(m):
        try:
            value = safe_eval(m.group('sum'))
        except CalcError:
            return m.group(0)
        if _RANGE.fullmatch(m.group('sum')) or not _wrong(value, m.group('res')):
            return m.group(0)
        fixes.append((m.group('res'), format_number(value)))
        return m.group(0)[:m.start('res') - m.start(0)] + format_number(value)

    text = _PLAIN_SUM.sub(check, text)
    return _TWO_LINE_SUM.sub(check_two_lines, text)


def fix_plain_arithmetic(text: str) -> str:
    return _fix(text, [])


def _carry_corrections(text: str, fixes: list) -> str:
    """The model usually repeats a wrong result later ('Final answer: 73.38 J'). Replace those repeats
    too, but only for numbers with 3 or more digits: '10' is too common to replace everywhere."""
    for wrong, right in fixes:
        if sum(c.isdigit() for c in wrong) >= 3:
            text = re.sub(rf'(?<![\d.,]){re.escape(wrong)}(?![\d]|[.,]\d)', right, text)
    return text


def finish_answer(raw: str) -> str:
    """The model's raw text (markers and injected results) -> what the student sees. Results the
    calculator computed are exact, so they are kept out of the plain-arithmetic check."""
    spans, fixes = [], []

    def hide(m):
        spans.append(m.group(0))
        return chr(0xE000 + len(spans) - 1)           # private-use character, no digits

    hidden = _MARKER_RESULT.sub(hide, raw)
    checked = _fix(hidden, fixes)
    restored = re.sub('[\uE000-\uF8FF]', lambda m: spans[ord(m.group(0)) - 0xE000], checked)
    return _carry_corrections(_render(restored, fixes), fixes)
