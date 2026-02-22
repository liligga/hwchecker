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
STUDENTS_URL = "https://online.geeks.kg/students"
SELECTOR_USERNAME = 'input[name="login"]'
SELECTOR_PASSWORD = 'input[name="password"]'
SELECTOR_SUBMIT = 'button[type="submit"]'
SELECTOR_SIDEBAR = 'div[class^="_sidebar_"]'
SELECTOR_STUDENT_LIST = 'ul[class^="_list"]'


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


def run_browsing_session(config):
    """
    Запускает сессию браузера и выполняет навигацию по студентам.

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
            logger.info("Navigated to students page")

            students = get_students_from_list(page)
            student_names = get_student_names(students)
            logger.info(f"Found {len(students)} students")
            for i, name in enumerate(student_names):
                logger.info(f"Student {i + 1}: {name}")

            if students:
                logger.info("\nClicking on first student...")
                url, error = navigate_to_student_page(page, students[0])
                if url:
                    logger.info(f"Navigated to student page: {url}")
                else:
                    logger.error(f"Failed to navigate: {error}")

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
