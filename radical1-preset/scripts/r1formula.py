"""Radical1 1.0's formula language: a parser that accepts what Radical1 accepts and reports the
names a formula reads and the functions it calls."""

import re
from dataclasses import dataclass, field

BUILTINS = {("noise", 1), ("exp", 1), ("log", 1), ("abs", 1), ("arg", 1), ("conj", 1), ("Re", 1), ("Im", 1),
            ("sin", 1), ("cos", 1), ("tanh", 1), ("round", 1), ("limit", 1), ("max", 2), ("min", 2)}
CONSTANTS = {"pi", "e"}

TOKEN = re.compile(r"""
    (?P<comment>\#[^\n]*\n?)
  | (?P<newline>\n)
  | (?P<space>[ \t\r\f\v]+)
  | (?P<number>[0-9](?:[0-9A-Za-z_.]|(?<=[eE])[+-])*)
  | (?P<name>[A-Za-z][A-Za-z0-9_]*)
  | (?P<op>\*\*|==|[-+*/%<>=(),])
""", re.X)
NUMBER = re.compile(r"(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?j?")


class FormulaError(ValueError):
    pass


@dataclass
class Formula:
    variables: set = field(default_factory=set)  # names the formula reads, minus its own assignments
    calls: set = field(default_factory=set)      # (name, arity) of every call that isn't a built-in


@dataclass
class Token:
    kind: str
    text: str
    pos: int
    glued: bool = False  # nothing between this token and the one before


def tokenize(text):
    tokens, depth, pos, prev_end = [], 0, 0, -1
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            hint = {"^": "; powers are written **", ".": "; write 0.5, not .5"}.get(text[pos], "")
            raise FormulaError(f"{text[pos]!r} at {where(text, pos)} is not part of the language{hint}")
        kind, piece = m.lastgroup, m.group()
        if kind == "number" and not NUMBER.fullmatch(piece):
            raise FormulaError(f"{piece!r} at {where(text, pos)} is not a number (write 0.5, not .5 or 05; "
                               f"exponents are 1e-3; a number can't run into a name)")
        if kind in ("comment", "newline"):
            if depth == 0:
                tokens.append(Token("newline", "\n", pos))
        elif kind != "space":
            if piece == "(":
                depth += 1
            elif piece == ")":
                depth = max(0, depth - 1)
            tokens.append(Token(kind, piece, pos, glued=pos == prev_end))
        pos = m.end()
        if kind not in ("space", "comment", "newline"):
            prev_end = pos
    tokens.append(Token("eof", "", len(text)))
    return tokens


def where(text, pos):
    line = text.count("\n", 0, pos) + 1
    return f"line {line}, column {pos - (text.rfind(chr(10), 0, pos) + 1) + 1}"


class Parser:
    def __init__(self, text):
        self.text = text
        self.tokens = tokenize(text)
        self.i = 0
        self.calls = set()

    def peek(self, offset=0):
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def fail(self, expected):
        tok = self.peek()
        found = {"eof": "the end", "newline": "the end of the line"}.get(tok.kind, repr(tok.text))
        raise FormulaError(f"expected {expected} at {where(self.text, tok.pos)}, found {found}")

    def expect(self, text):
        if self.peek().text != text:
            self.fail(repr(text))
        return self.take()

    def program(self):
        self.skip_newlines()
        assignments = []
        while self.peek().kind == "name" and self.peek(1).text == "=":
            name = self.take().text
            self.take()
            if name in CONSTANTS:
                raise FormulaError(f"{name!r} is a constant; it can't be assigned")
            if name in (a for a, _ in assignments):
                raise FormulaError(f"{name!r} is assigned twice; give each value its own name")
            assignments.append((name, self.expression()))
            self.end_of_statement()
        if self.peek().kind == "eof":
            self.fail("an expression (the last line is the result)")
        variables = self.expression()
        self.end_of_statement()
        if self.peek().kind != "eof":
            self.fail("the end: only the last line may be an expression without a name")
        for name, value in reversed(assignments):
            variables = value | (variables - {name})
        return Formula(variables, self.calls)

    def skip_newlines(self):
        while self.peek().kind == "newline":
            self.take()

    def end_of_statement(self):
        if self.peek().kind not in ("newline", "eof"):
            self.fail("an operator or the end of the line")
        self.skip_newlines()

    def expression(self):
        variables = self.sum()
        if self.peek().text in ("==", "<", ">"):
            self.take()
            variables |= self.sum()
            if self.peek().text in ("==", "<", ">"):
                raise FormulaError(f"comparisons don't chain, at {where(self.text, self.peek().pos)}; "
                                   f"multiply them: (a < b) * (b < c)")
        return variables

    def sum(self):
        variables = self.product()
        while self.peek().text in ("+", "-"):
            self.take()
            variables |= self.product()
        return variables

    def product(self):
        variables = self.prefix()
        while self.peek().text in ("*", "/", "%"):
            self.take()
            variables |= self.prefix()
        return variables

    def prefix(self):
        if self.peek().text == "-":
            self.take()
            return self.prefix()
        return self.power()

    def power(self):
        variables = self.atom()
        if self.peek().text == "**":
            self.take()
            variables |= self.power()
        return variables

    def atom(self):
        tok = self.peek()
        if tok.text == "(":
            self.take()
            variables = self.expression()
            self.expect(")")
            return variables
        if tok.text == "-" and self.peek(1).kind == "number" and self.peek(1).glued:
            self.i += 2
            return set()
        if tok.kind == "number":
            self.take()
            return set()
        if tok.kind == "name":
            self.take()
            if self.peek().text != "(":
                return set() if tok.text in CONSTANTS else {tok.text}
            self.take()
            variables, arity = set(), 0
            if self.peek().text != ")":
                variables |= self.expression()
                arity = 1
                if self.peek().text == ",":
                    self.take()
                    variables |= self.expression()
                    arity = 2
            if self.peek().text == ",":
                raise FormulaError(f"{tok.text}() takes at most two arguments")
            self.expect(")")
            if (tok.text, arity) not in BUILTINS:
                self.calls.add((tok.text, arity))
            return variables
        self.fail("a number, a name or '('")


def parse(text: str) -> Formula:
    """Raises FormulaError where Radical1 would refuse the formula."""
    return Parser(text).program()
