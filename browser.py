import os
import sys
import time
import logging
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

PAGE_LOAD_TIMEOUT_MS = 70000
INITIAL_DELAY_SECONDS = 2
SIDEBAR_WAIT_TIMEOUT_MS = 10000
HOMEWORK_WAIT_SECONDS = 1
STUDENTS_URL = "https://online.geeks.kg/students"
SELECTOR_USERNAME = 'input[name="login"]'
SELECTOR_PASSWORD = 'input[name="password"]'
SELECTOR_SUBMIT = 'button[type="submit"]'
SELECTOR_SIDEBAR = 'div[class^="_sidebar_"]'
SELECTOR_STUDENT_LIST = 'ul[class^="_list"]'
SELECTOR_HOMEWORK_LIST = 'div[class^="_list_"]'
SELECTOR_HOMEWORK_CARD = 'div[class*="_homework_"]'
SELECTOR_STATUS_NEW = 'div[class*="_statusNew_"]'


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
        "headless": os.getenv("HEADLESS", "false").lower() == "true",
    }


def validate_config(config):
    """
    Проверяет наличие обязательных параметров конфигурации.

    Args:
        config: Словарь с настройками приложения

    Returns:
        tuple: (is_valid: bool, error_message: str)
    """
    if not config.get("lms_url"):
        return False, "LMS_URL not found in .env file"
    return True, None


def navigate_to_page(page, url):
    """
    Переходит на указанную веб-страницу и ожидает загрузки.

    Args:
        page: Объект страницы Playwright
        url: URL страницы для навигации

    Returns:
        tuple: (success: bool, error: str)
    """
    try:
        page.goto(url, timeout=PAGE_LOAD_TIMEOUT_MS, wait_until="domcontentloaded")
        return True, None
    except Exception as e:
        return False, str(e)


def perform_login(page, username, password):
    """
    Выполняет вход в систему.

    Args:
        page: Объект страницы Playwright
        username: Имя пользователя
        password: Пароль

    Returns:
        tuple: (success: bool, error: str)
    """
    try:
        page.fill(SELECTOR_USERNAME, username)
        page.fill(SELECTOR_PASSWORD, password)
        page.click(SELECTOR_SUBMIT)
        return True, None
    except Exception as e:
        return False, str(e)


def wait_for_login_success(page):
    """
    Ожидает появления sidebar, подтверждающего успешный вход.

    Args:
        page: Объект страницы Playwright

    Returns:
        tuple: (success: bool, error: str)
    """
    try:
        page.wait_for_selector(SELECTOR_SIDEBAR, timeout=SIDEBAR_WAIT_TIMEOUT_MS)
        return True, None
    except Exception as e:
        return False, f"Sidebar not found: {str(e)}"


def get_students_from_list(page):
    """
    Получает список локаторов студентов со страницы.

    Args:
        page: Объект страницы Playwright

    Returns:
        list: Список локаторов элементов <li> со студентами
    """
    student_list = page.locator(SELECTOR_STUDENT_LIST)
    return student_list.locator("li").all()


def get_student_names(students):
    """
    Извлекает имена студентов из локаторов.

    Args:
        students: Список локаторов элементов <li>

    Returns:
        list: Список имен студентов
    """
    return [student.inner_text() for student in students]


def wait_for_sidebar(page):
    """
    Ожидает появления sidebar.

    Args:
        page: Объект страницы Playwright

    Returns:
        tuple: (success: bool, error: str)
    """
    try:
        page.wait_for_selector(SELECTOR_SIDEBAR, timeout=SIDEBAR_WAIT_TIMEOUT_MS)
        return True, None
    except Exception as e:
        return False, f"Sidebar not found: {str(e)}"


def navigate_to_student_page(page, student):
    """
    Переходит на страницу студента.

    Args:
        page: Объект страницы Playwright
        student: Локатор элемента <li> студента

    Returns:
        tuple: (url: str, error: str)
    """
    try:
        student.click()
        page.wait_for_load_state("networkidle")
        return page.url, None
    except Exception as e:
        return None, str(e)


def get_student_urls(page, students, navigate_student_func=None):
    """
    Получает URL-ы страниц всех студентов.

    Args:
        page: Объект страницы Playwright
        students: Список локаторов элементов <li> студентов
        navigate_student_func: Функция для навигации на страницу студента

    Returns:
        list: Список URL-ов студентов
    """
    if navigate_student_func is None:
        navigate_student_func = navigate_to_student_page

    student_urls = []
    students_page_url = page.url

    for student in students:
        url, error = navigate_student_func(page, student)
        if url:
            student_urls.append(url)
            logger.info(f"Collected student URL: {url}")
        else:
            logger.error(f"Failed to navigate to student: {error}")

        page.goto(students_page_url)
        page.wait_for_load_state("networkidle")

    return student_urls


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
        page.wait_for_load_state("networkidle")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Failed to wait for sidebar on {student_url}: {error}")
            continue

        homework_cards = get_homeworks_func(page)
        logger.info(
            f"Found {len(homework_cards)} homeworks with 'new' status on {student_url}"
        )

        for card in homework_cards:
            card.click()
            page.wait_for_load_state("networkidle")

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after clicking homework: {error}"
                )
                continue

            homework_url = page.url
            homework_urls.append(homework_url)
            logger.info(f"Collected homework URL: {homework_url}")

            page.goto(student_url)
            page.wait_for_load_state("networkidle")

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after returning to student page: {error}"
                )
                continue

    return homework_urls


def process_homeworks_sequentially(
    page, homework_urls, wait_sidebar_func=None, wait_seconds=None
):
    """
    Обрабатывает домашние задания последовательно.

    Args:
        page: Объект страницы Playwright
        homework_urls: Список URL-ов домашних заданий
        wait_sidebar_func: Функция для ожидания sidebar
        wait_seconds: Количество секунд ожидания на каждой странице домашнего задания
    """
    if wait_sidebar_func is None:
        wait_sidebar_func = wait_for_sidebar
    if wait_seconds is None:
        wait_seconds = HOMEWORK_WAIT_SECONDS

    for url in homework_urls:
        page.goto(url)
        page.wait_for_load_state("networkidle")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Failed to wait for sidebar on homework page {url}: {error}")
            continue

        time.sleep(wait_seconds)
        logger.info(f"visited hwurl: {url}")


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

        page.wait_for_load_state("networkidle")
        logger.info("Page loaded")

        time.sleep(INITIAL_DELAY_SECONDS)

        try:
            success, error = perform_login(page, config["username"], config["password"])
            if not success:
                logger.error(f"Login failed: {error}")
                browser.close()
                return

            page.wait_for_load_state("networkidle")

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

            page.wait_for_load_state("networkidle")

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
                student_urls = get_student_urls(page, students)
                logger.info(f"Collected {len(student_urls)} student URLs")

                logger.info("\nCollecting homework URLs with 'new' status...")
                homework_urls = collect_homework_urls(page, student_urls)
                logger.info(f"\nTotal collected homework URLs: {len(homework_urls)}")

                if homework_urls:
                    logger.info("\nProcessing homework pages sequentially...")
                    process_homeworks_sequentially(page, homework_urls)
                    logger.info("Processed all homework pages")
                else:
                    logger.info("No homeworks with 'new' status found")

        except Exception as e:
            logger.error(f"Error: {e}")

        logger.info("\nBrowser is open. Press Enter to close it...")
        input()

        browser.close()
        logger.info("Browser closed")


def main(config=None, env_loader=load_dotenv):
    """
    Основная функция для запуска браузера и навигации по студентам.

    Args:
        config: Словарь с настройками приложения (если None, загружается из переменных окружения)
        env_loader: Функция для загрузки переменных окружения (для тестирования)
    """
    if config is None:
        config = load_config(env_loader)

    is_valid, error = validate_config(config)
    if not is_valid:
        logger.error(f"Error: {error}")
        logger.error("Please copy .env.example to .env and fill in your credentials")
        return

    run_browsing_session(config)


if __name__ == "__main__":
    main()
