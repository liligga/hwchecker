"""
config.py - Конфигурация для браузера.

Содержит:
- Загрузку конфигурации из переменных окружения
- Валидацию конфигурации
"""

import os
from dotenv import load_dotenv
from hwchecker.config import get_logger

logger = get_logger(__name__)


def load_config(env_loader=None):
    """
    Загружает конфигурацию из переменных окружения.

    Args:
        env_loader: Функция для загрузки переменных окружения (по умолчанию load_dotenv)

    Returns:
        dict: Словарь с настройками приложения
    """
    if env_loader is not None:
        env_loader()
    return {
        "lms_url": os.getenv("LMS_URL"),
        "username": os.getenv("LMS_USERNAME"),
        "password": os.getenv("LMS_PASSWORD"),
        "my_github": os.getenv("MY_GITHUB", "liligga"),
        "headless": os.getenv("HEADLESS", "false").lower() == "true",
        "auto_download": os.getenv("AUTO_DOWNLOAD", "false").lower() == "true",
    }


def validate_config(config):
    """
    Проверяет наличие обязательных параметров конфигурации.

    Args:
        config: Словарь с настройками приложения

    Returns:
        tuple: (is_valid: bool, error_message: str)
    """
    logger.info(f"config: {config}")
    if not config.get("lms_url"):
        return False, "LMS_URL not found in .env file"
    return True, None
