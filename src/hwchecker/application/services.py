import json
import threading
import time
from pathlib import Path

from dotenv import load_dotenv

from hwchecker.browser import main as browser_main
from hwchecker.clean import clean_files
from hwchecker.config import setup_logging
from hwchecker.generate_html import main as generate_html_report
from hwchecker.utils import (
    generate_prompts,
    generate_student_combined_prompts,
    get_available_assignments,
    get_students_for_assignment,
    get_students_with_work,
    process_assignment,
)


def run_browser(fetch_notion=True):
    print("\nЗапуск браузера...")
    try:
        from hwchecker.browser.config import load_config

        config = load_config(env_loader=load_dotenv)
        config["fetch_notion"] = fetch_notion
        browser_main(config=config)
    except Exception as e:
        print(f"Ошибка при запуске браузера: {e}")


def run_downloader(json_path="submissions.json", submissions_dir="submissions"):
    print("\nЗапуск загрузчика...")
    print(f"JSON: {json_path}")
    print(f"Директория: {submissions_dir}")
    try:
        from hwchecker.downloader import main as downloader_main

        downloader_main(json_path, submissions_dir)
    except Exception as e:
        print(f"Ошибка при запуске загрузчика: {e}")


def process_assignments(assignment_number=None, student_name=None):
    print("\nОбработка заданий...")

    if assignment_number:
        assignments = [assignment_number]
    else:
        assignments = get_available_assignments()

    if not assignments:
        print("Задания не найдены в директории homeworks/")
        return

    print(f"Задания для обработки: {', '.join(map(str, assignments))}")

    for num in assignments:
        process_assignment(num, student_name=student_name)
    print("Проверка завершена")


def generate_all_prompts():
    print("\nГенерация промптов...")

    assignments = get_available_assignments()
    if not assignments:
        print("Задания не найдены в директории homeworks/")
        return

    print(f"Доступные задания: {', '.join(map(str, assignments))}")

    total_prompts = 0
    for assignment_number in assignments:
        count = generate_prompts(assignment_number)
        total_prompts += count

    print(f"\nВсего создано промптов по заданиям: {total_prompts}")

    print("\nГенерация объединённых промптов (all.md)...")
    students = get_students_with_work()
    combined_count = 0
    for student_name in students:
        if generate_student_combined_prompts(student_name):
            combined_count += 1

    print(f"Объединённых промптов создано: {combined_count}")


def count_stats(json_path="submissions.json", prompts_dir="prompts"):
    print("\n=== Статистика ===")

    submission_count = 0
    unique_students = set()
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data and isinstance(data, list):
            entries = [e for e in data if not (isinstance(e, dict) and "_complete" in e)]
            submission_count = len(entries)
            unique_students = {e.get("student_folder_name") or e.get("student_name") for e in entries}
    except FileNotFoundError:
        print(f"Файл {json_path} не найден")
        return
    except json.JSONDecodeError:
        print(f"Ошибка чтения {json_path}")
        return

    student_count = len(unique_students - {None})

    prompt_count = 0
    prompt_student_count = 0
    prompts_path = Path(prompts_dir)
    if prompts_path.exists():
        for student_dir in prompts_path.iterdir():
            if not student_dir.is_dir():
                continue
            hw_prompts = [f for f in student_dir.glob("*.md") if f.name != "all.md"]
            if hw_prompts:
                prompt_student_count += 1
                prompt_count += len(hw_prompts)

    print(f"\nНайдено сдач в LMS: {submission_count} | Студентов: {student_count}")
    print(f"Промптов создано: {prompt_count} | Студентов с промптами: {prompt_student_count}")
    if submission_count > 0:
        print(f"Покрытие: {prompt_count}/{submission_count} ({prompt_count / submission_count * 100:.1f}%)")
    else:
        print("Покрытие: N/A")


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


def clean_data():
    clean_files()


def generate_report():
    generate_html_report()


__all__ = [
    "clean_data",
    "count_stats",
    "generate_all_prompts",
    "generate_report",
    "get_available_assignments",
    "get_students_for_assignment",
    "process_assignments",
    "run_browser",
    "run_downloader",
    "run_parallel",
]
