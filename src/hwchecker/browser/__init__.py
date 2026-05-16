"""
browser - Подпакет для работы с браузером и сбора домашних заданий.

Содержит:
- constants: Константы для браузера (таймауты, селекторы)
- config: Загрузка и валидация конфигурации
- navigation: Функции навигации по страницам
- extraction: Функции извлечения данных со страниц
- processing: Функции обработки домашних заданий
- session: Управление сессией браузера
"""

from .session import main
from .config import load_config

__all__ = ["main", "load_config"]
