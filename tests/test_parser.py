"""Проверки всех синтаксических конструкций варианта 4."""

import unittest

from lark import Tree

from src.errors import LanguageError
from src.parser import parse


class ParserTests(unittest.TestCase):
    """Границы допустимых чисел, имён, массивов и ссылок."""

    def test_integer_forms(self):
        """Ноль, ведущие нули и десятичные цифры разрешены."""
        for text in ("0", "0012", "123456", "١٢"):
            with self.subTest(text=text):
                self.assertIsInstance(parse(text), Tree)

    def test_names(self):
        """Имя начинается с латинской буквы и допускает цифры и _."""
        for name in ("a", "Z", "Web_port2", "a_B9", "is"):
            with self.subTest(name=name):
                self.assertIsInstance(parse(f"{name} is 1"), Tree)

    def test_nested_arrays(self):
        """Вложенные и пустые массивы разбираются грамматикой."""
        self.assertIsInstance(parse("{{}, {1, {2, 3}}, 4}"), Tree)

    def test_declarations_and_root(self):
        """После объявлений допускается одно итоговое значение."""
        self.assertIsInstance(parse("A is 1 B is {.[A].} .[B]."), Tree)

    def test_whitespace(self):
        """Пробелы, переводы строк и табуляции разделяют конструкции."""
        self.assertIsInstance(parse("\t A\tis\n {1,\r\n2}\n"), Tree)

    def test_invalid_numbers(self):
        """Знаки, дроби и экспоненты не входят в синтаксис варианта."""
        for text in ("-1", "+2", "1.5", "1e3", "0x10"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_invalid_names(self):
        """Подчёркивание в начале и нелатинские имена запрещены."""
        for text in ("_x is 1", "1x is 2", "имя is 1", "a-b is 3"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_invalid_arrays(self):
        """Нужны парные скобки и запятые без пустых элементов."""
        for text in ("{1 2}", "{1,}", "{,1}", "{1,,2}", "{1", "[1]"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_invalid_references(self):
        """Точки и квадратные скобки обращения обязательны."""
        for text in (".[A]", "[A].", ".[].", ".[1].", "A"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_other_syntax_is_rejected(self):
        """Комментарии, строки и чужие формы объявления не разрешены."""
        for text in ('"abc"', "# comment\n1", "x = 1", "x is 1;"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_incomplete_declaration(self):
        """Отсутствие значения после is диагностируется."""
        with self.assertRaises(LanguageError):
            parse("A is")

    def test_empty_document(self):
        """Пустой ввод не превращается в ложный успешный результат."""
        for text in ("", "  \n\t"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(LanguageError, "пустой"):
                    parse(text)

    def test_root_is_last(self):
        """Несколько корневых значений и объявления после них запрещены."""
        for text in ("1 2", "{1} A is 2"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)

    def test_error_has_coordinates(self):
        """У синтаксической ошибки есть номер строки и столбца."""
        with self.assertRaises(LanguageError) as caught:
            parse("A is 1\nB is {1 2}")
        self.assertEqual(caught.exception.line, 2)
        self.assertIsInstance(caught.exception.column, int)

    def test_keyword_boundary(self):
        """is не должен поглощать начало имени или числа."""
        for text in ("A is1", "A island 2"):
            with self.subTest(text=text):
                with self.assertRaises(LanguageError):
                    parse(text)
