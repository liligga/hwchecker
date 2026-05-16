from hwchecker.utils import (
    generate_prompts,
    generate_student_combined_prompts,
    get_available_assignments,
    get_students_with_work,
)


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
