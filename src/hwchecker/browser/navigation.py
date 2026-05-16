"""
navigation.py - Функции навигации по страницам браузера.

Содержит:
- Переход на страницы
- Выполнение входа
- Ожидание загрузки элементов
- Получение списка студентов
"""

import time
from .constants import (
    PAGE_LOAD_TIMEOUT_MS,
    SIDEBAR_WAIT_TIMEOUT_MS,
    NETWORKIDLE_TIMEOUT_MS,
    STUDENTS_URL,
    SELECTOR_USERNAME,
    SELECTOR_PASSWORD,
    SELECTOR_SUBMIT,
    SELECTOR_SIDEBAR,
    SELECTOR_STUDENT_LIST,
)
from hwchecker.config import get_logger

logger = get_logger(__name__)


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
        page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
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
        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle on students page: {e}")

    return student_urls
