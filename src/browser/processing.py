"""
processing.py - Функции обработки домашних заданий.

Содержит:
- Получение домашних заданий со статусом new
- Сбор URL-ов домашних заданий
- Обработка домашних заданий и извлечение данных
- Запись результатов в JSON файл
"""

import json
import time
from pathlib import Path
from .constants import (
    SELECTOR_HOMEWORK_LIST,
    SELECTOR_HOMEWORK_CARD,
    SELECTOR_STATUS_NEW,
    HOMEWORK_WAIT_SECONDS,
    NETWORKIDLE_TIMEOUT_MS,
)
from .navigation import wait_for_sidebar
from .extraction import extract_student_name, extract_student_submission, extract_homework_number_from_card
from src.utils import transliterate_name
from src.config import get_logger

logger = get_logger(__name__)


def get_homeworks_with_status_new(
    page,
    homework_list_selector=None,
    homework_card_selector=None,
    status_new_selector=None,
):
    """
    Получает список карточек домашних заданий со статусом new.

    Args:
        page: Объект страницы Playwright
        homework_list_selector: Селектор списка домашних заданий
        homework_card_selector: Селектор карточки домашнего задания
        status_new_selector: Селектор статуса new

    Returns:
        list: Список локаторов карточек домашних заданий со статусом new
    """
    if homework_list_selector is None:
        homework_list_selector = SELECTOR_HOMEWORK_LIST
    if homework_card_selector is None:
        homework_card_selector = SELECTOR_HOMEWORK_CARD
    if status_new_selector is None:
        status_new_selector = SELECTOR_STATUS_NEW

    homework_list = page.locator(homework_list_selector)
    homework_cards = homework_list.locator(homework_card_selector).all()

    homeworks_with_new = []
    for card in homework_cards:
        status_element = card.locator(status_new_selector)
        if status_element.count() > 0:
            homeworks_with_new.append(card)

    return homeworks_with_new


def collect_homework_urls(
    page, student_urls, wait_sidebar_func=None, get_homeworks_func=None
):
    """
    Собирает URL-ы всех домашних заданий со статусом new со всех страниц студентов.

    Args:
        page: Объект страницы Playwright
        student_urls: Список URL-ов страниц студентов
        wait_sidebar_func: Функция для ожидания sidebar
        get_homeworks_func: Функция для получения домашних заданий со статусом new

    Returns:
        list: Список URL-ов домашних заданий со статусом new
    """
    if wait_sidebar_func is None:
        wait_sidebar_func = wait_for_sidebar
    if get_homeworks_func is None:
        get_homeworks_func = get_homeworks_with_status_new

    homework_urls = []

    for student_url in student_urls:
        page.goto(student_url)
        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle on {student_url}: {e}")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Failed to wait for sidebar on {student_url}: {error}")
            continue

        homework_cards = get_homeworks_func(page)
        logger.info(
            f"Found {len(homework_cards)} homeworks with 'new' status on {student_url}"
        )

        for card in homework_cards:
            hw_number = extract_homework_number_from_card(card)
            card.click()
            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(
                    f"Timeout waiting for networkidle after clicking homework: {e}"
                )

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after clicking homework: {error}"
                )
                continue

            homework_url = page.url
            homework_urls.append({"url": homework_url, "hw_number": hw_number})
            logger.info(f"Collected homework URL: {homework_url} (hw_number={hw_number})")

            page.goto(student_url)
            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(
                    f"Timeout waiting for networkidle after returning to student page: {e}"
                )

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after returning to student page: {error}"
                )
                continue

    return homework_urls


def process_homeworks_sequentially(
    page,
    homework_urls,
    my_github,
    wait_sidebar_func=None,
    wait_seconds=None,
    extract_name_func=None,
    extract_submission_func=None,
    output_file="submissions.json",
    submissions_dir="submissions",
    auto_download=False,
):
    """
    Обрабатывает домашние задания последовательно и извлекает данные о сдаче.

    Args:
        page: Объект страницы Playwright
        homework_urls: Список URL-ов домашних заданий
        my_github: Имя пользователя GitHub для фильтрации
        wait_sidebar_func: Функция для ожидания sidebar
        wait_seconds: Количество секунд ожидания на каждой странице домашнего задания
        extract_name_func: Функция для извлечения имени студента
        extract_submission_func: Функция для извлечения сдачи
        output_file: Имя файла для сохранения результатов
        submissions_dir: Директория для сохранения файлов
        auto_download: Если True, сразу скачивает файлы (для избежания истечения ссылок)

    Returns:
        list: Список словарей с данными о сдачах домашних заданий
    """
    if wait_sidebar_func is None:
        wait_sidebar_func = wait_for_sidebar
    if wait_seconds is None:
        wait_seconds = HOMEWORK_WAIT_SECONDS
    if extract_name_func is None:
        extract_name_func = extract_student_name
    if extract_submission_func is None:
        extract_submission_func = extract_student_submission

    output_path = Path(output_file)
    if output_path.exists():
        output_path.unlink()

    submissions = []
    submissions_dir_path = Path(submissions_dir)

    for item in homework_urls:
        if isinstance(item, dict):
            url = item["url"]
            hw_number = item.get("hw_number")
        else:
            url = item
            hw_number = None

        page.goto(url)
        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle on {url}: {e}")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Ошибка при ожидании sidebar на странице {url}: {error}")
            continue

        time.sleep(wait_seconds)
        logger.info(f"Посещено: {url}")

        student_name = extract_name_func(page)
        student_folder_name = transliterate_name(student_name) if student_name else None
        submission = extract_submission_func(page, my_github)

        result = {
            "homework_url": url,
            "student_name": student_name,
            "student_folder_name": student_folder_name,
            "submission_type": submission["type"],
            "submission_url": submission["url"],
            "hw_number": hw_number,
        }

        submissions.append(result)
        append_to_json_file(output_file, result)

        if (
            auto_download
            and submission["type"] == "file"
            and submission["url"]
            and student_name
        ):
            import asyncio
            from src.downloader import download_file, extract_filename_from_url

            filename = extract_filename_from_url(submission["url"])
            student_dir = submissions_dir_path / student_folder_name
            student_dir.mkdir(parents=True, exist_ok=True)
            dest_path = student_dir / filename
            logger.info(f"Скачивание файла: {filename} для {student_name} (папка: {student_folder_name})")

            async def _download():
                return await download_file(submission["url"], dest_path)

            success = asyncio.run(_download())
            if success:
                logger.info(f"Файл скачан: {dest_path}")
            else:
                logger.error(f"Не удалось скачать файл: {submission['url'][:60]}...")

        logger.info(
            f"Студент: {student_name}, Тип: {submission['type']} - {submission['url']}"
        )

    append_to_json_file(output_file, {"_complete": True})

    logger.info(f"Сохранено {len(submissions)} сдач в {output_file}")

    return submissions


def append_to_json_file(filepath, entry):
    """
    Атомарно добавляет запись в JSON-файл.

    Args:
        filepath: Путь к JSON файлу
        entry: Запись для добавления
    """
    filepath = Path(filepath)

    entries = []
    if filepath.exists():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                entries = json.load(f)
        except json.JSONDecodeError:
            entries = []

    entries.append(entry)

    temp_path = filepath.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

    temp_path.replace(filepath)
