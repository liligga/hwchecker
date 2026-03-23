"""
constants.py - Константы для работы браузера.

Содержит:
- Таймауты для загрузки страниц
- CSS селекторы для элементов страницы
- URL-ы страниц
"""

PAGE_LOAD_TIMEOUT_MS = 70000
INITIAL_DELAY_SECONDS = 2
SIDEBAR_WAIT_TIMEOUT_MS = 10000
HOMEWORK_WAIT_SECONDS = 1
NETWORKIDLE_TIMEOUT_MS = 60000

STUDENTS_URL = "https://online.geeks.kg/students"

SELECTOR_USERNAME = 'input[name="login"]'
SELECTOR_PASSWORD = 'input[name="password"]'
SELECTOR_SUBMIT = 'button[type="submit"]'
SELECTOR_SIDEBAR = 'div[class^="_sidebar_"]'
SELECTOR_STUDENT_LIST = 'ul[class^="_list"]'
SELECTOR_HOMEWORK_LIST = 'div[class^="_list_"]'
SELECTOR_HOMEWORK_CARD = 'div[class*="_homework_"]'
SELECTOR_STATUS_NEW = 'div[class*="_statusNew_"]'
SELECTOR_HW_WRAPPER = 'div[class^="_hwWrapper_"]'
SELECTOR_FILE_KEEPER = 'div[class^="_fileKeeper_"]'
SELECTOR_STUDENT_NAME = 'p[class*="_textStudent_"]'
