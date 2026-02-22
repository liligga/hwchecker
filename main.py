from src.utils import get_available_assignments, process_assignment
import sys
import subprocess
import argparse
import threading
import time
from src.config import setup_logging
from src.browser import main as browser_main


def run_browser():
    """
    Запускает браузер для сбора сдач студентов.
    """
    print("\nЗапуск браузера...")
    try:
        browser_main()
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


def process_assignments():
    """
    Обрабатывает задания: находит файлы студентов, генерирует промпты.
    """
    print("\nОбработка заданий...")

    assignments = get_available_assignments()
    if not assignments:
        print("Задания не найдены в директории homeworks/")
        return

    print(f"Доступные задания: {', '.join(map(str, assignments))}")

    while True:
        print("\nВведите номер задания для обработки (или 'q' для выхода):")
        user_input = input("> ").strip().lower()

        if user_input == "q":
            print("Выход...")
            break

        try:
            assignment_number = int(user_input)
            if assignment_number not in assignments:
                print(f"Задание {assignment_number} не найдено")
                continue

            process_assignment(assignment_number)
        except ValueError:
            print("Пожалуйста, введите корректный номер")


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
    4. Полный цикл (браузер + загрузка + обработка)

    Args:
        mode: Режим запуска ('browser', 'download', 'process', 'collect')
        json_path: Путь к JSON файлу со сдачами (для режима download)
        submissions_dir: Директория для сохранения файлов (для режима download)
    """
    if mode == "browser":
        run_browser()
    elif mode == "download":
        run_downloader(json_path, submissions_dir)
    elif mode == "process":
        process_assignments()
    elif mode == "collect":
        run_parallel(json_path, submissions_dir)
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
            process_assignments()
        elif user_input == "4":
            run_parallel()
        else:
            print("Некорректный ввод. Попробуйте снова.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Homework Checker - система проверки домашних заданий"
    )
    parser.add_argument(
        "mode",
        nargs="?",
        choices=["browser", "download", "process", "collect"],
        help="Режим запуска: browser, download, process или collect. Если не указан - интерактивное меню.",
    )
    parser.add_argument(
        "--json",
        default="submissions.json",
        help="Путь к JSON файлу со сдачами (для режимов download и collect)",
    )
    parser.add_argument(
        "--submissions-dir",
        default="submissions",
        help="Директория для сохранения файлов (для режимов download и collect)",
    )

    args = parser.parse_args()

    main(args.mode, args.json, args.submissions_dir)
