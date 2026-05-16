"""
config.py - Центральная конфигурация проекта.

Содержит:
- Настройку кодировки stdout для Windows
- Настройку логирования
- Общие константы
"""

import sys
import io
import logging

_ENCODING_FIXED = False
_LOGGING_CONFIGURED = False


def fix_stdout_encoding():
    """
    Исправляет кодировку stdout для Windows (UTF-8).
    Безопасно вызывать несколько раз.
    """
    global _ENCODING_FIXED
    if _ENCODING_FIXED:
        return
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    _ENCODING_FIXED = True


def setup_logging(level=logging.INFO):
    """
    Настраивает логирование для всего проекта.

    Args:
        level: Уровень логирования
    """
    global _LOGGING_CONFIGURED
    if _LOGGING_CONFIGURED:
        return
    fix_stdout_encoding()
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    _LOGGING_CONFIGURED = True


def get_logger(name):
    """
    Возвращает логгер с указанным именем.

    Args:
        name: Имя логгера (обычно __name__)

    Returns:
        logging.Logger: Настроенный логгер
    """
    fix_stdout_encoding()
    return logging.getLogger(name)


fix_stdout_encoding()
