import argparse

from hwchecker.application.services import (
    clean_data,
    count_stats,
    generate_all_prompts,
    generate_report,
    get_available_assignments,
    get_students_for_assignment,
    process_assignments,
    run_browser,
    run_downloader,
    run_parallel,
)


def run_mode(mode=None, json_path="submissions.json", submissions_dir="submissions"):
    if mode == "browser":
        run_browser()
    elif mode == "download":
        run_downloader(json_path, submissions_dir)
    elif mode == "process":
        process_assignments()
    elif mode == "collect":
        run_parallel(json_path, submissions_dir)
    elif mode == "stats":
        count_stats(json_path)
    elif mode == "clean":
        clean_data()
    elif mode == "report":
        generate_report()
    else:
        interactive_menu()


def interactive_menu():
    print("Homework Checker")
    print("=" * 50)

    while True:
        print("\nВыберите действие:")
        print("--- Сбор ---")
        print("1. Запустить браузер (сбор сдач + загрузка заданий с Notion)")
        print("2. Запустить браузер (только сдачи студентов, без Notion)")
        print("3. Загрузить сдачи (файлы и GitHub репозитории)")
        print("4. Полный цикл (браузер + загрузка)")
        print("--- Обработка ---")
        print("5. Обработать задания (генерация промптов)")
        print("6. Проверить через LLM (→ results.json)")
        print("7. Сгенерировать HTML отчёт")
        print("--- Утилиты ---")
        print("8. Статистика")
        print("9. Очистить данные (submissions, result, prompts, evaluation_mapping.json)")
        print("q. Выйти")

        user_input = input("\n> ").strip().lower()

        if user_input == "q":
            print("Выход...")
            break
        elif user_input == "1":
            run_browser()
        elif user_input == "2":
            run_browser(fetch_notion=False)
        elif user_input == "3":
            run_downloader()
        elif user_input == "4":
            run_parallel()
        elif user_input == "5":
            generate_all_prompts()
        elif user_input == "6":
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
                print("  all. Все студенты")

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
        elif user_input == "7":
            generate_report()
        elif user_input == "8":
            count_stats()
        elif user_input == "9":
            clean_data()
        else:
            print("Некорректный ввод. Попробуйте снова.")


def build_parser():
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
        help="Директория для сохранения файлов (для режимов download и collect)",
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
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "stats":
        count_stats(args.json, args.prompts_dir)
    elif args.mode == "process":
        process_assignments(assignment_number=args.hw, student_name=args.student)
    else:
        run_mode(args.mode, args.json, args.submissions_dir)


if __name__ == "__main__":
    main()
