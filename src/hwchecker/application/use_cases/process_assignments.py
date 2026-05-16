from hwchecker.utils import get_available_assignments, process_assignment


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
