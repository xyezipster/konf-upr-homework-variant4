"""Диагностика ошибок исходного текста."""


class LanguageError(ValueError):
    """Ошибка языка с позицией в исходном документе."""

    def __init__(self, message, line=None, column=None):
        """Сохранить понятное сообщение и доступную позицию."""
        self.line = line
        self.column = column
        if line is not None and column is not None:
            message = f"строка {line}, столбец {column}: {message}"
        super().__init__(message)
