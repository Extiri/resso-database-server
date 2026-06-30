"""
Resso Query Language Parser

Examples:
  field = 'value'
  field != 'value'
  field contains 'value'
  field not contains 'value'
  field < 100
  field > 100
  field before '2026-01-01'
  field after '2026-01-01'
  field match wildcard 'pattern*'
  NOT condition
  condition AND condition
  condition OR condition
  ( group )

Universal fields: name, provider, tags, createdAt, lastOpenedAt, openCount, needsAttentionBy
Custom fields are template field names.
"""

import re
from datetime import datetime
from typing import Any


class QueryError(Exception):
    pass


class FilterNode:
    def evaluate(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> bool:
        raise NotImplementedError


class Condition(FilterNode):
    def __init__(self, field: str, op: str, value: Any):
        self.field = field
        self.op = op
        self.value = value

    def _get_field_value(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> Any:
        universal = {
            "name": asset.get("name"),
            "provider": asset.get("provider"),
            "createdat": asset.get("created_at"),
            "lastopenedat": asset.get("last_opened_at"),
            "opencount": asset.get("open_count"),
            "needsattentionby": asset.get("needs_attention_date"),
        }
        key = self.field.lower().replace(" ", "")
        if key in universal:
            return universal[key]

        if key == "tags":
            for fv in field_values:
                f = _find_field(fv.get("field_id"), template_fields)
                if f and f.get("type", "").lower() == "tags":
                    return fv.get("tag_list") or []
            return []

        for fv in field_values:
            f = _find_field(fv.get("field_id"), template_fields)
            if f and f.get("name", "").lower() == self.field.lower():
                if f.get("type") in ("date", "expirationDate"):
                    return fv.get("date_value")
                if f.get("type") == "tags":
                    return fv.get("tag_list") or []
                if f.get("type") == "boolean":
                    return fv.get("bool_value")
                if f.get("type") == "currency":
                    return fv.get("double_value")
                return fv.get("string_value")
        return None

    def evaluate(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> bool:
        val = self._get_field_value(asset, field_values, template_fields)

        if self.op in ("before", "after", "<", ">"):
            if isinstance(val, str):
                try:
                    val = datetime.fromisoformat(val.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    val = None
            if isinstance(self.value, str):
                try:
                    cmp_val = datetime.fromisoformat(self.value.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    cmp_val = self.value
            else:
                cmp_val = self.value
        else:
            cmp_val = self.value

        if self.op == "=":
            if val is None:
                return False
            return str(val).lower() == str(cmp_val).lower()
        elif self.op == "!=":
            if val is None:
                return True
            return str(val).lower() != str(cmp_val).lower()
        elif self.op == "contains":
            if val is None:
                return False
            if isinstance(val, list):
                return any(cmp_val.lower() in str(v).lower() for v in val)
            return str(cmp_val).lower() in str(val).lower()
        elif self.op == "not contains":
            if val is None:
                return True
            if isinstance(val, list):
                return not any(cmp_val.lower() in str(v).lower() for v in val)
            return str(cmp_val).lower() not in str(val).lower()
        elif self.op in ("<", ">"):
            if val is None or cmp_val is None:
                return False
            try:
                v = float(val) if not isinstance(val, datetime) else val.timestamp()
                cv = float(cmp_val) if not isinstance(cmp_val, datetime) else cmp_val.timestamp()
                return v < cv if self.op == "<" else v > cv
            except (ValueError, TypeError):
                return False
        elif self.op == "before":
            if val is None or cmp_val is None:
                return False
            if isinstance(val, datetime) and isinstance(cmp_val, datetime):
                return val < cmp_val
            return False
        elif self.op == "after":
            if val is None or cmp_val is None:
                return False
            if isinstance(val, datetime) and isinstance(cmp_val, datetime):
                return val > cmp_val
            return False
        elif self.op == "match wildcard":
            if val is None:
                return False
            pattern = re.escape(str(cmp_val)).replace(r"\*", ".*").replace(r"\?", ".")
            return bool(re.fullmatch(pattern, str(val), re.IGNORECASE))
        return False


class NotNode(FilterNode):
    def __init__(self, child: FilterNode):
        self.child = child

    def evaluate(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> bool:
        return not self.child.evaluate(asset, field_values, template_fields)


class AndNode(FilterNode):
    def __init__(self, left: FilterNode, right: FilterNode):
        self.left = left
        self.right = right

    def evaluate(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> bool:
        return self.left.evaluate(asset, field_values, template_fields) and \
            self.right.evaluate(asset, field_values, template_fields)


class OrNode(FilterNode):
    def __init__(self, left: FilterNode, right: FilterNode):
        self.left = left
        self.right = right

    def evaluate(self, asset: dict, field_values: list[dict], template_fields: list[dict]) -> bool:
        return self.left.evaluate(asset, field_values, template_fields) or \
            self.right.evaluate(asset, field_values, template_fields)


_TOKEN_SPEC = [
    ("NUMBER", r"\d+(\.\d+)?"),
    ("STRING", r"'[^']*'"),
    ("BOOL", r"(true|false)"),
    ("OP", r"[=!<>]=?|!=|contains|not\s+contains|match\s+wildcard|before|after"),
    ("LOGICAL", r"\b(AND|OR|NOT)\b"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("IDENT", r"[a-zA-Z_][a-zA-Z0-9_.]*"),
    ("SKIP", r"[ \t\r\n]+"),
]


def _tokenize(query: str) -> list[tuple[str, str]]:
    tokens = []
    pos = 0
    while pos < len(query):
        for name, pattern in _TOKEN_SPEC:
            m = re.match(pattern, query[pos:], re.IGNORECASE)
            if m:
                text = m.group(0)
                if name != "SKIP":
                    tokens.append((name, text.strip()))
                pos += len(text)
                break
        else:
            raise QueryError(f"Unexpected character at position {pos}: '{query[pos]}'")
    tokens.append(("EOF", ""))
    return tokens


class Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> tuple[str, str]:
        return self.tokens[self.pos]

    def advance(self) -> tuple[str, str]:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect(self, expected_type: str) -> tuple[str, str]:
        t = self.peek()
        if t[0] != expected_type:
            raise QueryError(f"Expected {expected_type}, got {t[0]} ('{t[1]}')")
        return self.advance()

    def parse(self) -> FilterNode:
        node = self._parse_or()
        self.expect("EOF")
        return node

    def _parse_or(self) -> FilterNode:
        left = self._parse_and()
        while self.peek()[0] == "LOGICAL" and self.peek()[1].upper() == "OR":
            self.advance()
            right = self._parse_and()
            left = OrNode(left, right)
        return left

    def _parse_and(self) -> FilterNode:
        left = self._parse_not()
        while self.peek()[0] == "LOGICAL" and self.peek()[1].upper() == "AND":
            self.advance()
            right = self._parse_not()
            left = AndNode(left, right)
        return left

    def _parse_not(self) -> FilterNode:
        if self.peek()[0] == "LOGICAL" and self.peek()[1].upper() == "NOT":
            self.advance()
            child = self._parse_primary()
            return NotNode(child)
        return self._parse_primary()

    def _parse_primary(self) -> FilterNode:
        if self.peek()[0] == "LPAREN":
            self.advance()
            node = self._parse_or()
            self.expect("RPAREN")
            return node
        return self._parse_condition()

    def _parse_condition(self) -> FilterNode:
        if self.peek()[0] != "IDENT":
            raise QueryError(f"Expected field name, got {self.peek()[0]} ('{self.peek()[1]}')")
        parts = [self.advance()[1]]
        while self.peek()[0] == "IDENT":
            parts.append(self.advance()[1])
        field = " ".join(parts)

        if self.peek()[0] != "OP":
            raise QueryError(f"Expected operator, got {self.peek()[0]} ('{self.peek()[1]}')")
        op = self.advance()[1].lower()

        val_tok = self.advance()
        if val_tok[0] == "STRING":
            value = val_tok[1][1:-1]
        elif val_tok[0] == "NUMBER":
            if "." in val_tok[1]:
                value = float(val_tok[1])
            else:
                value = int(val_tok[1])
        elif val_tok[0] == "BOOL":
            value = val_tok[1].lower() == "true"
        else:
            raise QueryError(f"Expected value, got {val_tok[0]} ('{val_tok[1]}')")

        return Condition(field, op, value)


def parse_query(query: str) -> FilterNode:
    tokens = _tokenize(query)
    parser = Parser(tokens)
    return parser.parse()


def _find_field(field_id, fields):
    if field_id is None:
        return None
    for f in fields:
        if f.get("id") == field_id:
            return f
    return None
