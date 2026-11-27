"""Синтаксический разбор средствами Lark по отдельной грамматике."""

from functools import lru_cache
from pathlib import Path

from lark import Lark
from lark.exceptions import UnexpectedInput

from .errors import LanguageError


@lru_cache(maxsize=1)
def language_parser():
    """Один раз построить LALR-парсер с координатами узлов дерева."""
    grammar = Path(__file__).with_name("grammar.lark").read_text("utf-8")
    return Lark(grammar, parser="lalr", propagate_positions=True,
                maybe_placeholders=False)


def parse(text):
    """Разобрать весь документ либо сообщить позицию ошибки."""
    if not text.strip():
        raise LanguageError("пустой документ", 1, 1)
    try:
        return language_parser().parse(text)
    except UnexpectedInput as error:
        raise LanguageError("синтаксическая ошибка", error.line,
                            error.column) from error
