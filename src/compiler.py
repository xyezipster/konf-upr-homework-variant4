"""Преобразование учебного языка в стандартный YAML."""

import yaml
from lark.exceptions import VisitError

from .errors import LanguageError
from .evaluator import Evaluator
from .parser import parse


def evaluate(text):
    """Разобрать документ и вычислить все обращения к константам."""
    try:
        return Evaluator().transform(parse(text))
    except VisitError as error:
        if isinstance(error.orig_exc, LanguageError):
            raise error.orig_exc from error
        if isinstance(error.orig_exc, RecursionError):
            raise LanguageError("слишком большая глубина вложенности") \
                from error
        raise


def to_yaml(text):
    """Сформировать YAML целиком, не выводя частичный результат."""
    try:
        return yaml.safe_dump(evaluate(text), allow_unicode=True,
                              sort_keys=False, default_flow_style=False)
    except RecursionError as error:
        raise LanguageError("слишком большая глубина вложенности") from error
