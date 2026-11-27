"""Вычисление констант и корректность итогового YAML."""

from pathlib import Path
import unittest

import yaml

from src.compiler import evaluate, to_yaml
from src.errors import LanguageError

ROOT = Path(__file__).resolve().parents[1]


class CompilerTests(unittest.TestCase):
    """Подстановка чисел и массивов с проверкой семантических ошибок."""

    def test_scalar(self):
        """Итоговое число остаётся числом в YAML."""
        self.assertEqual(yaml.safe_load(to_yaml("123")), 123)

    def test_integer_size_limit(self):
        """Предел Python для десятичных чисел даёт ошибку языка."""
        with self.assertRaisesRegex(LanguageError, "запись числа"):
            to_yaml("9" * 5000)

    def test_excessive_nesting(self):
        """Превышение глубины YAML не оставляет сырой RecursionError."""
        with self.assertRaisesRegex(LanguageError, "глубина"):
            to_yaml("{" * 1200 + "1" + "}" * 1200)

    def test_leading_zero(self):
        """Ведущий ноль не меняет десятичный смысл числа."""
        self.assertEqual(evaluate("00012"), 12)

    def test_empty_array(self):
        """Пустой массив становится YAML-последовательностью."""
        self.assertEqual(to_yaml("{}"), "[]\n")

    def test_nested_array(self):
        """Структура вложенности сохраняется при сериализации."""
        self.assertEqual(yaml.safe_load(to_yaml("{1,{2,{}},3}")),
                         [1, [2, []], 3])

    def test_number_constant(self):
        """Константа вычисляется до формирования YAML."""
        self.assertEqual(evaluate("Port is 8080 .[Port]."), 8080)

    def test_array_constant(self):
        """Ссылка может возвращать целый массив."""
        self.assertEqual(evaluate("A is {1,{2}} .[A]."), [1, [2]])

    def test_nested_references(self):
        """Ссылки разрешены внутри массивов любой формы."""
        text = "A is 2 B is {.[A].,3} {.[B].,{.[A].}}"
        self.assertEqual(evaluate(text), [[2, 3], [2]])

    def test_declaration_document(self):
        """Объявления без итогового значения образуют YAML-отображение."""
        text = "A is 2 B is {.[A].,3}"
        self.assertEqual(yaml.safe_load(to_yaml(text)), {"A": 2, "B": [2, 3]})

    def test_explicit_root(self):
        """Итоговое значение задаёт корень вместо таблицы констант."""
        self.assertEqual(evaluate("A is 2 {.[A]., 3}"), [2, 3])

    def test_duplicate_constant(self):
        """Константу нельзя объявить второй раз."""
        with self.assertRaisesRegex(LanguageError, "уже объявлена"):
            evaluate("A is 1\nA is 2")

    def test_unknown_constant(self):
        """Имя должно быть объявлено до обращения к нему."""
        with self.assertRaisesRegex(LanguageError, "неизвестная"):
            evaluate("A is .[B].")

    def test_forward_reference(self):
        """Объявление ниже обращения не создаёт неявной зависимости."""
        with self.assertRaises(LanguageError):
            evaluate("A is .[B]. B is 1")

    def test_self_reference(self):
        """Самоссылка не вызывает бесконечного вычисления."""
        with self.assertRaises(LanguageError):
            evaluate("A is {.[A].}")

    def test_case_sensitive_names(self):
        """Разный регистр означает разные имена."""
        self.assertEqual(evaluate("A is 1 a is 2"), {"A": 1, "a": 2})

    def test_no_state_between_documents(self):
        """Константы одного запуска не доступны следующему."""
        evaluate("A is 1")
        with self.assertRaises(LanguageError):
            evaluate(".[A].")

    def test_references_do_not_alias(self):
        """Повторная ссылка не связывает два изменяемых массива."""
        result = evaluate("A is {1} {.[A].,.[A].}")
        result[0].append(2)
        self.assertEqual(result[1], [1])
        self.assertNotIn("&id", to_yaml("A is {1} {.[A].,.[A].}"))

    def test_yaml_keyword_as_name(self):
        """Имя on в YAML не превращается в логическое значение."""
        self.assertEqual(yaml.safe_load(to_yaml("on is 1")), {"on": 1})

    def test_semantic_error_position(self):
        """Неизвестная константа диагностируется на строке обращения."""
        with self.assertRaises(LanguageError) as caught:
            evaluate("A is 1\nB is .[Missing].")
        self.assertEqual(caught.exception.line, 2)
        self.assertEqual(caught.exception.column, 6)

    def test_web_example(self):
        """Пример веб-сервера совпадает с ожидаемой конфигурацией."""
        text = (ROOT/"examples/web.conf").read_text()
        expected = {"Port": 8080, "WorkerCount": 4,
                    "RetryDelays": [1, 2, 5],
                    "Server": [8080, 4, [1, 2, 5]]}
        self.assertEqual(yaml.safe_load(to_yaml(text)), expected)

    def test_lab_example(self):
        """Пример лаборатории сохраняет интервалы и вложенные диапазоны."""
        text = (ROOT/"examples/lab.conf").read_text()
        result = yaml.safe_load(to_yaml(text))
        bands = [[0, 25], [26, 50], [51, 100]]
        self.assertEqual(result["Thresholds"], bands)
        self.assertEqual(result["Experiment"], [10, [20, 40, 60], bands])

    def test_root_array_example(self):
        """Отдельный пример проверяет массив как корень документа."""
        text = (ROOT/"examples/array.conf").read_text()
        self.assertEqual(evaluate(text), [[10, 20], [30, [40, 50]], 10])
