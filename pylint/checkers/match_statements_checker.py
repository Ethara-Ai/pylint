# Licensed under the GPL: https://www.gnu.org/licenses/old-licenses/gpl-2.0.html
# For details: https://github.com/pylint-dev/pylint/blob/main/LICENSE
# Copyright (c) https://github.com/pylint-dev/pylint/blob/main/CONTRIBUTORS.txt

"""Match statement checker for Python code."""

from __future__ import annotations

from typing import TYPE_CHECKING

import astroid.exceptions
from astroid import nodes

from pylint.checkers import BaseChecker
from pylint.checkers.utils import only_required_for_messages, safe_infer
from pylint.interfaces import HIGH, INFERENCE

if TYPE_CHECKING:
    from pylint.lint import PyLinter


# List of builtin classes which match self
# https://docs.python.org/3/reference/compound_stmts.html#class-patterns
MATCH_CLASS_SELF_NAMES = {
    "builtins.bool",
    "builtins.bytearray",
    "builtins.bytes",
    "builtins.dict",
    "builtins.float",
    "builtins.frozenset",
    "builtins.int",
    "builtins.list",
    "builtins.set",
    "builtins.str",
    "builtins.tuple",
}


class MatchStatementChecker(BaseChecker):
    name = "match_statements"
    msgs = {
        "E1901": (
            "The name capture `case %s` makes the remaining patterns unreachable. "
            "Use a dotted name (for example an enum) to fix this.",
            "bare-name-capture-pattern",
            "Emitted when a name capture pattern is used in a match statement "
            "and there are case statements below it.",
        ),
        "E1902": (
            "`__match_args__` must be a tuple of strings.",
            "invalid-match-args-definition",
            "Emitted if `__match_args__` isn't a tuple of strings required for match.",
        ),
        "E1903": (
            "%s expects %d positional sub-patterns (given %d)",
            "too-many-positional-sub-patterns",
            "Emitted when the number of allowed positional sub-patterns exceeds the "
            "number of allowed sub-patterns specified in `__match_args__`.",
        ),
        "E1904": (
            "Multiple sub-patterns for attribute %s",
            "multiple-class-sub-patterns",
            "Emitted when there is more than one sub-pattern for a specific "
            "attribute in a class pattern.",
        ),
        "R1905": (
            "Use '%s() as %s' instead",
            "match-class-bind-self",
            "Match class patterns are faster if the name binding happens "
            "for the whole pattern and any lookup for `__match_args__` "
            "can be avoided.",
        ),
        "R1906": (
            "Use keyword attributes instead of positional ones (%s)",
            "match-class-positional-attributes",
            "Keyword attributes are more explicit and slightly faster "
            "since CPython can skip the `__match_args__` lookup.",
        ),
    }

    @only_required_for_messages("invalid-match-args-definition")
    def visit_assignname(self, node: nodes.AssignName) -> None:
        pass

    @only_required_for_messages("bare-name-capture-pattern")
    def visit_match(self, node: nodes.Match) -> None:
        """Check if a name capture pattern prevents the other cases from being
        reached.
        """
        pass

    @only_required_for_messages("match-class-bind-self")
    def visit_matchas(self, node: nodes.MatchAs) -> None:
        pass

    @staticmethod
    def get_match_args_for_class(node: nodes.NodeNG) -> list[str] | None:
        """Infer __match_args__ from class name."""
        pass

    def check_duplicate_sub_patterns(
        self, name: str, node: nodes.NodeNG, *, attrs: set[str], dups: set[str]
    ) -> None:
        """Track attribute names and emit error if name is given more than once."""
        pass

    @only_required_for_messages(
        "match-class-positional-attributes",
        "multiple-class-sub-patterns",
        "too-many-positional-sub-patterns",
    )
    def visit_matchclass(self, node: nodes.MatchClass) -> None:
        pass


def register(linter: PyLinter) -> None:
    linter.register_checker(MatchStatementChecker(linter))
