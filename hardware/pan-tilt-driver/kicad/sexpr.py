"""Minimal S-expression reader/writer for KiCad files."""

import re

_TOKEN = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+)')


class Sym(str):
    """Unquoted atom."""


def parse(text):
    stack = [[]]
    pos = 0
    while True:
        m = _TOKEN.match(text, pos)
        if not m:
            break
        tok = m.group(1)
        pos = m.end()
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif tok.startswith('"'):
            stack[-1].append(re.sub(r'\\(.)', lambda m: {"n": "\n", "t": "\t"}.get(
                m.group(1), m.group(1)), tok[1:-1]))
        else:
            stack[-1].append(Sym(tok))
    return stack[0]


def dump(node, indent=0):
    if not isinstance(node, list):
        if isinstance(node, Sym):
            return str(node)
        if isinstance(node, (int, float)):
            return _num(node)
        return '"' + str(node).replace("\\", "\\\\").replace('"', '\\"').replace(
            "\n", "\\n").replace("\t", "\\t") + '"'
    pad = "\t" * indent
    simple = all(not isinstance(x, list) for x in node)
    if simple:
        return "(" + " ".join(dump(x) for x in node) + ")"
    parts = []
    head = []
    for x in node:
        if isinstance(x, list):
            break
        head.append(dump(x))
    out = "(" + " ".join(head)
    for x in node[len(head):]:
        if isinstance(x, list):
            out += "\n" + pad + "\t" + dump(x, indent + 1)
        else:
            out += " " + dump(x)
    return out + "\n" + pad + ")"


def _num(v):
    if isinstance(v, int):
        return str(v)
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None
