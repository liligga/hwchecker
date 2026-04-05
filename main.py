from src.utils import (
    get_available_assignments,
    get_students_with_work,
    get_students_for_assignment,
    process_assignment,
    generate_prompts,
    generate_student_combined_prompts,
)
import sys
import subprocess
import argparse
import threading
import time
from pathlib import Path
import json
from src.config import setup_logging
from src.browser import main as browser_main
from src.clean import clean_files
from src.generate_html import main as generate_html_report
from dotenv import load_dotenv


def run_browser():
    """
    Запускает браузер для сбора сдач студентов.
    """
    print("\nЗапуск браузера...")
    try:
        browser_main(env_loader=load_dotenv)
    except Exception as e:
        print(f"Ошибка при запуске браузера: {e}")


def run_downloader(json_path="submissions.json", submissions_dir="submissions"):
    """
    Запускает загрузчик сдач студентов.

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
    """
    print(f"\nЗапуск загрузчика...")
    print(f"JSON: {json_path}")
    print(f"Директория: {submissions_dir}")
    try:
        from src.downloader import main as downloader_main

        downloader_main(json_path, submissions_dir)
    except Exception as e:
        print(f"Ошибка при запуске загрузчика: {e}")


def process_assignments(assignment_number=None, student_name=None):
    """
    Обрабатывает задания: находит файлы студентов,
    отправляет в LLM и сохраняет результаты в results.json.

    Args:
        assignment_number: Номер конкретного задания (None — все)
        student_name: Имя конкретного студента (None — все)
    """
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
    """
    Генерирует промпты для всех доступных заданий, а также единый файл all.md
    для каждого студента со всеми его заданиями.
    """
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


def count_stats(
    json_path="submissions.json", submissions_dir="submissions", prompts_dir="prompts"
):
    """
    Считает статистику по разобранным и скачанным домашним заданиям.

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория с загруженными файлами
        prompts_dir: Директория с промптами
    """
    print("\n=== Статистика ===")

    parsed_homeworks = 0
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data and isinstance(data, list):
            if data and "_complete" in data[-1]:
                parsed_homeworks = len(data) - 1
            else:
                parsed_homeworks = len(data)
    except FileNotFoundError:
        print(f"Файл {json_path} не найден")
    except json.JSONDecodeError:
        print(f"Ошибка чтения {json_path}")

    downloaded_files = 0
    downloaded_repos = 0
    unique_students = 0
    submissions_path = Path(submissions_dir)
    if submissions_path.exists():
        student_dirs = [d for d in submissions_path.iterdir() if d.is_dir()]
        unique_students = len(student_dirs)
        for student_dir in student_dirs:
            for item in student_dir.iterdir():
                if item.is_file():
                    downloaded_files += 1
                elif item.is_dir():
                    downloaded_repos += 1
    else:
        print(f"Директория {submissions_dir} не найдена")

    prompt_files = 0
    prompt_students = 0
    prompts_path = Path(prompts_dir)
    if prompts_path.exists():
        student_dirs = [d for d in prompts_path.iterdir() if d.is_dir()]
        prompt_students = len(student_dirs)
        for student_dir in student_dirs:
            prompt_files += len(list(student_dir.glob("*.md")))
    else:
        print(f"Директория {prompts_dir} не найдена")

    print(f"\nРазобранные домашние задания: {parsed_homeworks}")
    print(f"Скачанные файлы: {downloaded_files}")
    print(f"Скачанные репозитории: {downloaded_repos}")
    print(f"Всего скачано: {downloaded_files + downloaded_repos}")
    print(f"Студенты с файлами: {unique_students}")
    print(f"Созданные промпты: {prompt_files}")
    print(f"Студенты с промптами: {prompt_students}")
    print(
        f"\nОтношение промптов к разобранным: {prompt_files}/{parsed_homeworks} ({prompt_files / parsed_homeworks * 100:.1f}%)"
        if parsed_homeworks > 0
        else "\nОтношение промптов к разобранным: N/A"
    )


def run_parallel(json_path="submissions.json", submissions_dir="submissions"):
    """
    Запускает браузер и загрузчик параллельно.

    Args:
        json_path: Путь к JSON файлу
        submissions_dir: Директория для сохранения файлов
    """
    setup_logging()
    print("\n=== Параллельный режим ===")
    print(f"JSON: {json_path}")
    print(f"Директория: {submissions_dir}")

    downloader_started = False

    def run_downloader_thread():
        """Запускает загрузчик в отдельном потоке."""
        nonlocal downloader_started
        downloader_started = True
        try:
            from src.downloader import main as downloader_main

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

    count_stats(json_path, submissions_dir)

    user_input = input("Запустить обработку заданий? (y/n): ").strip().lower()
    if user_input == "y":
        process_assignments()


def main(mode=None, json_path="submissions.json", submissions_dir="submissions"):
    """
    Основная функция программы проверки домашних заданий.

    Обеспечивает интерфейс для запуска всех процессов:
    1. Сбор сдач через браузер
    2. Загрузка файлов и клонирование репозиториев
    3. Обработка заданий и генерация промптов
    4. Полный цикл (браузер + загрузка)
    5. Статистика
    6. Очистка данных
    7. Генерация HTML отчёта

    Args:
        mode: Режим запуска ('browser', 'download', 'process', 'collect', 'stats', 'clean', 'report')
        json_path: Путь к JSON файлу со сдачами (для режимов download, collect и stats)
        submissions_dir: Директория для сохранения файлов (для режимов download, collect и stats)
    """
    if mode == "browser":
        run_browser()
    elif mode == "download":
        run_downloader(json_path, submissions_dir)
    elif mode == "process":
        process_assignments()
    elif mode == "collect":
        run_parallel(json_path, submissions_dir)
    elif mode == "stats":
        count_stats(json_path, submissions_dir)
    elif mode == "clean":
        clean_files()
    elif mode == "report":
        generate_html_report()
    else:
        interactive_menu()


def interactive_menu():
    """
    Интерактивное меню для выбора действия.
    """
    print("Homework Checker")
    print("=" * 50)

    while True:
        print("\nВыберите действие:")
        print("1. Запустить браузер (сбор сдач студентов)")
        print("2. Загрузить сдачи (файлы и GitHub репозитории)")
        print("3. Обработать задания (генерация промптов)")
        print("4. Полный цикл (браузер + загрузка)")
        print("5. Проверить через LLM (→ results.json)")
        print("6. Статистика")
        print("7. Очистить данные (submissions, result, prompts, evaluation_mapping.json)")
        print("8. Сгенерировать HTML отчёт")
        print("q. Выйти")

        user_input = input("\n> ").strip().lower()

        if user_input == "q":
            print("Выход...")
            break
        elif user_input == "1":
            run_browser()
        elif user_input == "2":
            run_downloader()
        elif user_input == "3":
            generate_all_prompts()
        elif user_input == "4":
            run_parallel()
        elif user_input == "5":
            assignments = get_available_assignments()
            if not assignments:
                print("Задания не найдены в директории homeworks/")
                continue

            print(f"\nДоступные задания: {', '.join(map(str, assignments))}")
            hw_input = input("Номер ДЗ (или 'all' для всех): ").strip().lower()

            if hw_input == "all":
                process_assignments()
            elif hw_input.isdigit() and int(hw_input) in assignments:
                hw_num = int(hw_input)
                students = get_students_for_assignment(hw_num)
                if not students:
                    print(f"Нет студентов с файлами для ДЗ {hw_num}")
                    continue

                print(f"\nСтуденты с ДЗ {hw_num}:")
                for i, s in enumerate(students, 1):
                    print(f"  {i}. {s}")
                print(f"  all. Все студенты")

                student_input = input("Выберите студента (номер или 'all'): ").strip().lower()
                if student_input == "all":
                    process_assignments(assignment_number=hw_num)
                elif student_input.isdigit() and 1 <= int(student_input) <= len(students):
                    chosen_student = students[int(student_input) - 1]
                    process_assignments(assignment_number=hw_num, student_name=chosen_student)
                else:
                    print("Некорректный ввод.")
            else:
                print("Некорректный номер ДЗ.")
        elif user_input == "6":
            count_stats()
        elif user_input == "7":
            clean_files()
        elif user_input == "8":
            generate_html_report()
        else:
            print("Некорректный ввод. Попробуйте снова.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Homework Checker - система проверки домашних заданий"
    )
    parser.add_argument(
        "mode",
        nargs="?",
        choices=["browser", "download", "process", "collect", "stats", "clean", "report"],
        help="Режим запуска: browser, download, process, collect, stats, clean, report. Если не указан - интерактивное меню.",
    )
    parser.add_argument(
        "--json",
        default="submissions.json",
        help="Путь к JSON файлу со сдачами (для режимов download, collect и stats)",
    )
    parser.add_argument(
        "--submissions-dir",
        default="submissions",
        help="Директория для сохранения файлов (для режимов download, collect и stats)",
    )
    parser.add_argument(
        "--prompts-dir",
        default="prompts",
        help="Директория с промптами (для режима stats)",
    )
    parser.add_argument(
        "--hw",
        type=int,
        default=None,
        help="Номер конкретного ДЗ для обработки (для режима process)",
    )
    parser.add_argument(
        "--student",
        default=None,
        help="Имя папки студента для обработки (для режима process)",
    )

    args = parser.parse_args()

    if args.mode == "stats":
        count_stats(args.json, args.submissions_dir, args.prompts_dir)
    elif args.mode == "process":
        process_assignments(assignment_number=args.hw, student_name=args.student)
    else:
        main(args.mode, args.json, args.submissions_dir)
