"""Release only model-proposed, independently verified affine proof steps."""
import json
import re
from fractions import Fraction
from tutor.engine import affine
from tutor.service import linear_input, parse_eq, tidy

OPS = {
    'add': ('दोन्ही बाजूंना मिळवा', 'दोनों पक्षों में जोड़ें'),
    'subtract': ('दोन्ही बाजूंमधून वजा करा', 'दोनों पक्षों से घटाएँ'),
    'multiply': ('दोन्ही बाजूंना गुणा', 'दोनों पक्षों को गुणा करें'),
    'divide': ('दोन्ही बाजूंना भागा', 'दोनों पक्षों को भाग दें'),
}
MAX_PART = 10**9


def rational(value):
    if not isinstance(value, str) or not re.fullmatch(r'-?[0-9]{1,10}(?:/[1-9][0-9]{0,9})?', value):
        raise ValueError('rational')
    number = Fraction(value)
    if abs(number.numerator) > MAX_PART or number.denominator > MAX_PART:
        raise ValueError('bound')
    return number


def pack(sides):
    return [[str(n) for n in side] for side in sides]


def unpack(sides):
    if not isinstance(sides, list) or len(sides) != 2 or any(not isinstance(s, list) or len(s) != 2 for s in sides):
        raise ValueError('sides')
    return tuple(tuple(rational(n) for n in side) for side in sides)


def input_for(data):
    """No natural-language input, identity or learner text crosses the gateway."""
    if data['topic'] != 'linear':
        return None
    eq, claim = linear_input(tidy(data['question']), data['language'])
    if not eq or claim is not None or not parse_eq(eq):
        return None
    left, right = (affine(s) for s in eq.split('='))
    if left[0] == right[0] or (left[0] == 1 and left[1] == 0 and right[0] == 0):
        return None
    sides = pack((left, right))
    try:
        unpack(sides)
    except ValueError:
        return None
    return {'contract_version': 1, 'language': data['language'], 'sides': sides}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate')
        result[key] = value
    return result


def transform(sides, op, operand):
    if op == 'add':
        return tuple((a, b + operand) for a, b in sides)
    if op == 'subtract':
        return tuple((a, b - operand) for a, b in sides)
    if op == 'multiply' and operand:
        return tuple((a * operand, b * operand) for a, b in sides)
    if op == 'divide' and operand:
        return tuple((a / operand, b / operand) for a, b in sides)
    # Adding/subtracting a multiple of x is a separate verified operation.
    if op == 'subtract_x':
        return tuple((a - operand, b) for a, b in sides)
    if op == 'add_x':
        return tuple((a + operand, b) for a, b in sides)
    raise ValueError('operation')


def equation(sides):
    def side(a, b):
        return str(b) if not a else f'{a}x + ({b})' if b else f'{a}x'
    return ' = '.join(side(*s) for s in sides)


def verify(proof, request):
    if not isinstance(proof, str) or not 0 < len(proof) <= 8192:
        raise ValueError('proof_bound')
    data = json.loads(proof, object_pairs_hook=unique)
    if type(data) is not dict or set(data) != {'steps'} or not isinstance(data['steps'], list) or not 1 <= len(data['steps']) <= 6:
        raise ValueError('proof_shape')
    current = unpack(request['sides'])
    (a,b),(c,d) = current
    expected = (d-b)/(a-c)
    final = ((Fraction(1), Fraction(0)), (Fraction(0), expected))
    seen = {current}
    lang = request['language']
    lines = [equation(current)]
    labels = OPS | {
        'subtract_x': ('दोन्ही बाजूंमधून वजा करा', 'दोनों पक्षों से घटाएँ'),
        'add_x': ('दोन्ही बाजूंना मिळवा', 'दोनों पक्षों में जोड़ें'),
    }
    for step in data['steps']:
        if type(step) is not dict or set(step) != {'op','value','sides'} or not isinstance(step['op'],str) or step['op'] not in labels:
            raise ValueError('step_shape')
        operand = rational(step['value'])
        nxt = unpack(step['sides'])
        if current == final or nxt in seen or nxt != transform(current, step['op'], operand):
            raise ValueError('step_not_valid')
        seen.add(nxt)
        op = step['op']
        suffix = 'x' if op.endswith('_x') else ''
        lines.extend([f'{labels[op][lang == "hi"]}: {operand}{suffix}',equation(nxt)])
        current = nxt
    if current != final:
        raise ValueError('incomplete')
    lines.append(('तपासणी:' if lang == 'mr' else 'जाँच:') + f' {a}×({expected}) + ({b}) = {c}×({expected}) + ({d}) = {a*expected+b}')
    lines.append(f'उत्तर: x = {expected}')
    return '\n'.join(lines)
