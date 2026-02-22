import os
import time
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()


def navigate_to_page(page, url):
    """
    Переход на указанную веб-страницу.

    Args:
        page: Объект страницы Playwright
        url: URL для навигации

    Returns:
        bool: True если навигация успешна, False в противном случае
    """
    try:
        # timeout - in miliseconds
        page.goto(url, timeout=70000, wait_until="domcontentloaded")
        print(f"Navigated to {url}")
        return True
    except Exception as e:
        print(f"Navigation failed: {e}")
        return False


def main():
    """
    Основная функция для запуска браузера и авторизации в LMS.

    Читает учетные данные из переменных окружения,
    запускает браузер, переходит на страницу LMS и выполняет вход.
    """
    lms_url = os.getenv("LMS_URL")
    username = os.getenv("LMS_USERNAME")
    password = os.getenv("LMS_PASSWORD")
    headless = os.getenv("HEADLESS", "false").lower() == "true"

    if not lms_url:
        print("Error: LMS_URL not found in .env file")
        print("Please copy .env.example to .env and fill in your credentials")
        return

    print(f"LMS URL: {lms_url}")
    print(f"Headless mode: {headless}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()

        if not navigate_to_page(page, lms_url):
            browser.close()
            return

        page.wait_for_load_state("networkidle")
        print("Page loaded")

        time.sleep(2)

        try:
            page.fill('input[type="text"]', username)
            page.fill('input[type="password"]', password)

            page.click('button[type="submit"]')
            print("Login form submitted")

            page.wait_for_load_state("networkidle")
            print("Login completed (waiting for you to inspect)")

        except Exception as e:
            print(f"Login failed: {e}")

        print("\nBrowser is open. Press Enter to close it...")
        input()

        browser.close()
        print("Browser closed")


if __name__ == "__main__":
    main()
