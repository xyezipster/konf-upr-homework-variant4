"""Вычисление констант при обходе дерева Lark."""

from copy import deepcopy

from lark import Transformer_NonRecursive, v_args

from .errors import LanguageError

DECLARATION = object()


@v_args(meta=True)
class Evaluator(Transformer_NonRecursive):
    """Вычислить числа, массивы и ссылки в порядке объявления."""

    def __init__(self):
        """Создать отдельную таблицу констант для одного документа."""
        super().__init__()
        self.constants = {}

    def number(self, meta, children):
        """Преобразовать десятичную запись в неотрицательное целое."""
        try:
            return int(children[0])
        except ValueError as error:
            raise LanguageError("слишком длинная запись числа",
                                meta.line, meta.column) from error

    def array(self, meta, children):
        """Собрать массив из уже вычисленных вложенных значений."""
        return list(children)

    def reference(self, meta, children):
        """Подставить копию ранее объявленного значения константы."""
        name = str(children[0])
        if name not in self.constants:
            raise LanguageError(f"неизвестная константа: {name}",
                                meta.line, meta.column)
        return deepcopy(self.constants[name])

    def declaration(self, meta, children):
        """Сохранить константу, запретив повторное объявление имени."""
        name, value = str(children[0]), children[1]
        if name in self.constants:
            raise LanguageError(f"константа уже объявлена: {name}",
                                meta.line, meta.column)
        self.constants[name] = value
        return DECLARATION

    def start(self, meta, children):
        """Вернуть итоговое значение либо словарь объявленных констант."""
        values = [value for value in children if value is not DECLARATION]
        return values[0] if values else self.constants
