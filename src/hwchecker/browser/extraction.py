"""
extraction.py - Функции извлечения данных со страниц.

Содержит:
- Извлечение имени студента
- Извлечение сдачи студента (GitHub ссылка или файл)
- Извлечение номера домашнего задания из карточки
"""

import re

from .constants import (
    SELECTOR_STUDENT_NAME,
    SELECTOR_HW_WRAPPER,
    SELECTOR_FILE_KEEPER,
)
from hwchecker.config import get_logger

logger = get_logger(__name__)


def extract_homework_number_from_card(card):
    """
    Извлекает номер домашнего задания из текста карточки.

    Поддерживает форматы: 'ДЗ 5', 'Задание 5', 'Homework 5', 'HW 5' → 5.
    Если явный префикс не найден — берёт первое встреченное число.

    Args:
        card: Локатор элемента карточки Playwright

    Returns:
        int or None: Номер задания или None если не удалось извлечь
    """
    try:
        text = card.inner_text()
        match = re.search(r'(?:дз|задани[ея]|homework|hw)[^\d]*(\d+)', text, re.IGNORECASE)
        if not match:
            match = re.search(r'\b(\d+)\b', text)
        return int(match.group(1)) if match else None
    except Exception as e:
        logger.error(f"Ошибка при извлечении номера ДЗ из карточки: {e}")
        return None


def extract_student_name(page, student_name_selector=None):
    """
    Извлекает имя студента со страницы домашнего задания.

    Args:
        page: Объект страницы Playwright
        student_name_selector: Селектор элемента с именем студента

    Returns:
        str: Имя студента или None, если не найдено
    """
    if student_name_selector is None:
        student_name_selector = SELECTOR_STUDENT_NAME

    try:
        student_name_element = page.locator(student_name_selector)
        if student_name_element.count() > 0:
            return student_name_element.first.inner_text().strip()
        return None
    except Exception as e:
        logger.error(f"Ошибка при извлечении имени студента: {e}")
        return None


def extract_homework_assignment_link(page, hw_wrapper_selector=None):
    """
    Извлекает ссылку на задание из первого _hwWrapper_ (не GitHub).

    Первый _hwWrapper_ содержит описание задания с внешней ссылкой (Notion и др.),
    в отличие от последнего — который содержит сдачу студента.

    Args:
        page: Объект страницы Playwright
        hw_wrapper_selector: Селектор контейнера с домашней работой

    Returns:
        str or None: URL ссылки на задание или None если не найдено
    """
    if hw_wrapper_selector is None:
        hw_wrapper_selector = SELECTOR_HW_WRAPPER
    try:
        hw_wrappers = page.locator(hw_wrapper_selector)
        if hw_wrappers.count() == 0:
            return None
        wrapper = hw_wrappers.nth(0)  # первый блок = описание задания
        links = wrapper.locator('a[target="_blank"][rel="noopener noreferrer"]')
        for i in range(links.count()):
            href = links.nth(i).get_attribute("href")
            if href and "github.com" not in href:
                return href
        return None
    except Exception as e:
        logger.error(f"Ошибка при извлечении ссылки на задание: {e}")
        return None


def extract_student_submission(
    page, my_github, hw_wrapper_selector=None, file_keeper_selector=None
):
    """
    Извлекает сдачу студента (ссылка на GitHub или файл) со страницы домашнего задания.

    Args:
        page: Объект страницы Playwright
        my_github: Имя пользователя GitHub для фильтрации
        hw_wrapper_selector: Селектор контейнера с домашней работой
        file_keeper_selector: Селектор контейнера с файлом

    Returns:
        dict: {"type": "github"|"file"|None, "url": str|None}
    """
    if hw_wrapper_selector is None:
        hw_wrapper_selector = SELECTOR_HW_WRAPPER
    if file_keeper_selector is None:
        file_keeper_selector = SELECTOR_FILE_KEEPER
    try:
        hw_wrappers = page.locator(hw_wrapper_selector)
        count = hw_wrappers.count()

        if count == 0:
            return {"type": None, "url": None}

        wrapper = hw_wrappers.nth(count - 1)

        github_links = wrapper.locator('a[href^="https://github.com"]')
        github_count = github_links.count()

        for i in range(github_count):
            link = github_links.nth(i)
            href = link.get_attribute("href")
            if href and my_github not in href:
                return {"type": "github", "url": href}

        file_keeper = wrapper.locator(file_keeper_selector)
        if file_keeper.count() > 0:
            file_link = file_keeper.locator("a[href]").first
            if file_link.count() > 0:
                href = file_link.get_attribute("href")
                if href:
                    return {"type": "file", "url": href}

        return {"type": None, "url": None}
    except Exception as e:
        logger.error(f"Ошибка при извлечении сдачи: {e}")
        return {"type": None, "url": None}
