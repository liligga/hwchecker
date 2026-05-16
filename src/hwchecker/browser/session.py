"""
session.py - Управление сессией браузера.

Содержит:
- Запуск загрузчика в отдельном потоке
- Управление сессией браузера
- Главная функция для запуска браузера
"""

import time
import threading
from playwright.sync_api import sync_playwright
from .constants import (
    PAGE_LOAD_TIMEOUT_MS,
    INITIAL_DELAY_SECONDS,
    SIDEBAR_WAIT_TIMEOUT_MS,
    NETWORKIDLE_TIMEOUT_MS,
    STUDENTS_URL,
    SELECTOR_USERNAME,
)
from .config import load_config, validate_config
from .navigation import (
    navigate_to_page,
    perform_login,
    wait_for_login_success,
    get_students_from_list,
    get_student_names,
    wait_for_sidebar,
)
from .processing import (
    collect_homework_urls,
    process_homeworks_sequentially,
    append_to_json_file,
)
from .navigation import (
    get_student_urls as _get_student_urls,
)
from hwchecker.config import get_logger

logger = get_logger(__name__)


def start_downloader_thread(
    json_path="submissions.json", submissions_dir="submissions"
):
    """
    Запускает загрузчик в отдельном потоке.

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
    """
    from hwchecker.downloader import main as downloader_main

    def run_downloader():
        logger.info("Запуск загрузчика в фоновом режиме...")
        downloader_main(json_path, submissions_dir)

    thread = threading.Thread(target=run_downloader, daemon=True)
    thread.start()
    return thread


def run_browsing_session(config):
    """
    Запускает сессию браузера и собирает URL-ы домашних заданий.

    Args:
        config: Словарь с настройками приложения
    """
    logger.info(f"LMS URL: {config['lms_url']}")
    logger.info(f"Headless mode: {config['headless']}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config["headless"])
        page = browser.new_page()

        success, error = navigate_to_page(page, config["lms_url"])
        if not success:
            logger.error(f"Navigation failed: {error}")
            browser.close()
            return

        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle: {e}")
        logger.info("Page loaded")

        time.sleep(INITIAL_DELAY_SECONDS)

        try:
            success, error = perform_login(page, config["username"], config["password"])
            if not success:
                logger.error(f"Login failed: {error}")
                browser.close()
                return

            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(f"Timeout waiting for networkidle after login: {e}")

            success, error = wait_for_login_success(page)
            if not success:
                logger.error(f"Login verification failed: {error}")
                logger.info("Checking if login form is still present...")
                login_form = page.locator(SELECTOR_USERNAME)
                if login_form.count() > 0:
                    logger.info("Login form still present - authentication failed")
                browser.close()
                return

            logger.info("Login completed - sidebar loaded")

            success, error = navigate_to_page(page, STUDENTS_URL)
            if not success:
                logger.error(f"Failed to navigate to students page: {error}")
                browser.close()
                return

            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(f"Timeout waiting for networkidle on students page: {e}")

            success, error = wait_for_sidebar(page)
            if not success:
                logger.error(f"Failed to wait for sidebar on students page: {error}")
                browser.close()
                return

            logger.info("Navigated to students page - sidebar loaded")

            students = get_students_from_list(page)
            student_names = get_student_names(students)
            logger.info(f"Found {len(students)} students")
            for i, name in enumerate(student_names):
                logger.info(f"Student {i + 1}: {name}")

            if students:
                logger.info("\nCollecting student URLs...")
                student_urls = _get_student_urls(page, students)
                logger.info(f"Collected {len(student_urls)} student URLs")

                logger.info("\nCollecting homework URLs with 'new' status...")
                homework_urls = collect_homework_urls(page, student_urls)
                logger.info(f"\nTotal collected homework URLs: {len(homework_urls)}")

                if homework_urls:
                    logger.info("\nProcessing homework pages sequentially...")
                    process_homeworks_sequentially(
                        page,
                        homework_urls,
                        config["my_github"],
                        auto_download=config.get("auto_download", False),
                        fetch_notion=config.get("fetch_notion", True),
                    )
                    logger.info("Processed all homework pages")

                    if config.get("auto_download"):
                        logger.info("Файлы уже загружены в процессе сбора")
                else:
                    logger.info("No homeworks with 'new' status found")

        except Exception as e:
            logger.error(f"Error: {e}")

        logger.info("\nBrowser is open. Press Enter to close it...")
        input()

        browser.close()
        logger.info("Browser closed")


def main(config=None, env_loader=None):
    """
    Основная функция для запуска браузера и навигации по студентам.

    Args:
        config: Словарь с настройками приложения (если None, загружается из переменных окружения)
        env_loader: Функция для загрузки переменных окружения (для тестирования)
    """
    if config is None:
        config = load_config(env_loader)

    logger.info(f"config: {config}")
    print(f"config: {config}")
    is_valid, error = validate_config(config)
    if not is_valid:
        logger.error(f"Error: {error}")
        logger.error("Please copy .env.example to .env and fill in your credentials")
        return

    run_browsing_session(config)


if __name__ == "__main__":
    main()
