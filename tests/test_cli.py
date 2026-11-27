"""Запуски CLI отдельным процессом и разделение потоков."""

from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest

import yaml

from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


def launch(text, *args, cwd=ROOT):
    """Запустить CLI с переданным stdin без shell-интерполяции."""
    return subprocess.run([sys.executable, "-B", str(ROOT/"main.py"),
                           *args], input=text, text=True, cwd=cwd,
                          capture_output=True, timeout=10)


class CliTests(unittest.TestCase):
    """Коды возврата, YAML в stdout и диагностика в stderr."""

    def test_success(self):
        """Успех не загрязняет YAML служебными сообщениями."""
        result = launch("A is 3 {.[A].,4}")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(yaml.safe_load(result.stdout), [3, 4])

    def test_syntax_error(self):
        """При синтаксической ошибке stdout остаётся пустым."""
        result = launch("A is {1 2}")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("строка 1", result.stderr)
        self.assertIn("столбец", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_semantic_error(self):
        """Поздняя ошибка не оставляет частичный YAML в stdout."""
        result = launch("A is 1 B is .[Missing].")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("неизвестная константа", result.stderr)

    def test_empty_stdin(self):
        """EOF без исходного текста считается ошибкой ввода."""
        self.assertEqual(launch("").returncode, 1)

    def test_help(self):
        """Справка доступна без исходной конфигурации."""
        result = launch("", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--help", result.stdout)

    def test_unknown_option(self):
        """Неизвестный параметр не игнорируется."""
        result = launch("1", "--input", "file.conf")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_module_launch(self):
        """Запуск пакета работает так же, как main.py."""
        result = subprocess.run([sys.executable, "-B", "-m", "src"],
                                input="{1,2}", text=True, cwd=ROOT,
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout), [1, 2])

    def test_another_directory(self):
        """Путь к грамматике не зависит от текущей папки терминала."""
        result = launch("A is 1", cwd=ROOT.parent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout), {"A": 1})

    def test_error_examples(self):
        """Все намеренно ошибочные примеры дают код 1 без traceback."""
        for source in (ROOT/"examples/errors").glob("*.conf"):
            with self.subTest(source=source.name):
                result = launch(source.read_text())
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)

    def test_bad_stream_encoding(self):
        """Ошибка декодирования stdin получает понятную диагностику."""
        result = subprocess.run([sys.executable, "-B", str(ROOT/"main.py")],
                                input=b"\xff", cwd=ROOT, capture_output=True,
                                env={"PYTHONIOENCODING": "utf-8:strict"},
                                timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"Traceback", result.stderr)

    def test_injected_streams(self):
        """CLI можно вызвать из Python с явными текстовыми потоками."""
        output, errors = StringIO(), StringIO()
        code = main([], StringIO("7"), output, errors)
        self.assertEqual(code, 0)
        self.assertEqual(yaml.safe_load(output.getvalue()), 7)
        self.assertEqual(errors.getvalue(), "")
