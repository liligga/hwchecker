from utils import get_available_assignments, process_assignment


def main():
    """
    Основная функция программы проверки домашних заданий.

    Отображает список доступных заданий и позволяет пользователю
    выбрать задание для обработки. Создает промпты для оценки
    работ студентов.
    """
    print("Homework Checker")
    print("=" * 50)

    assignments = get_available_assignments()
    if not assignments:
        print("No assignments found in homeworks/ directory")
        return

    print(f"Available assignments: {', '.join(map(str, assignments))}")

    while True:
        print("\nEnter assignment number to process (or 'q' to quit):")
        user_input = input("> ").strip().lower()

        if user_input == "q":
            print("Exiting...")
            break

        try:
            assignment_number = int(user_input)
            if assignment_number not in assignments:
                print(f"Assignment {assignment_number} not found")
                continue

            process_assignment(assignment_number)
        except ValueError:
            print("Please enter a valid number")


if __name__ == "__main__":
    main()
