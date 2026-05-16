import threading
import time

from dotenv import load_dotenv

from hwchecker.application.use_cases.collect_stats import count_stats
from hwchecker.application.use_cases.process_assignments import process_assignments
from hwchecker.browser import main as browser_main
from hwchecker.config import setup_logging


def run_browser(fetch_notion=True):
    print("\nЗапуск браузера...")
    try:
        from hwchecker.browser.config import load_config

        config = load_config(env_loader=load_dotenv)
        config["fetch_notion"] = fetch_notion
        browser_main(config=config)
    except Exception as e:
        print(f"Ошибка при запуске браузера: {e}")


def run_parallel(json_path="submissions.json", submissions_dir="submissions"):
    setup_logging()
    print("\n=== Параллельный режим ===")
    print(f"JSON: {json_path}")
    print(f"Директория: {submissions_dir}")

    downloader_started = False

    def run_downloader_thread():
        nonlocal downloader_started
        downloader_started = True
        try:
            from hwchecker.downloader import main as downloader_main

            downloader_main(json_path, submissions_dir, watch=True)
        except Exception as e:
            print(f"[Загрузчик] Ошибка: {e}")

    downloader_thread = threading.Thread(target=run_downloader_thread, daemon=False)
    downloader_thread.start()

    time.sleep(1)

    if not downloader_started:
        print("Предупреждение: загрузчик не запустился")

    print("\n[Браузер] Запуск...")
    try:
        browser_main()
    except Exception as e:
        print(f"[Браузер] Ошибка: {e}")

    print("[Браузер] Завершён, ожидание загрузчика...")
    downloader_thread.join()

    print("\n=== Сбор и загрузка завершены ===")

    count_stats(json_path)

    user_input = input("Запустить обработку заданий? (y/n): ").strip().lower()
    if user_input == "y":
        process_assignments()
