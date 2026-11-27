"""CLI: исходный текст из stdin, YAML в stdout, ошибки в stderr."""

import argparse
import sys

from .compiler import to_yaml
from .errors import LanguageError


def arguments(argv=None):
    """Разобрать параметры справки без изменения контракта stdin/stdout."""
    parser = argparse.ArgumentParser(
        description="Учебный конфигурационный язык → YAML, вариант 4")
    return parser.parse_args(argv)


def main(argv=None, stdin=None, stdout=None, stderr=None):
    """Прочитать документ до EOF и вывести результат или диагностику."""
    arguments(argv)
    source = sys.stdin if stdin is None else stdin
    output = sys.stdout if stdout is None else stdout
    errors = sys.stderr if stderr is None else stderr
    try:
        result = to_yaml(source.read())
        output.write(result)
    except (LanguageError, OSError, UnicodeError) as error:
        print(f"Ошибка: {error}", file=errors)
        return 1
    return 0
