from hwchecker.application.ports import AssignmentRepository, PromptRepository
from hwchecker.utils import (
    generate_prompts,
    generate_student_combined_prompts,
    get_available_assignments,
    get_students_with_work,
)


class GeneratePromptsUseCase:
    def __init__(
        self,
        assignment_repository: AssignmentRepository,
        prompt_repository: PromptRepository,
    ):
        self.assignment_repository = assignment_repository
        self.prompt_repository = prompt_repository

    def __call__(self):
        print("\nГенерация промптов...")

        assignments = self.assignment_repository.get_available_assignments()
        if not assignments:
            print("Задания не найдены в директории homeworks/")
            return

        print(f"Доступные задания: {', '.join(map(str, assignments))}")

        total_prompts = 0
        for assignment_number in assignments:
            count = self.prompt_repository.generate_assignment_prompts(assignment_number)
            total_prompts += count

        print(f"\nВсего создано промптов по заданиям: {total_prompts}")

        print("\nГенерация объединённых промптов (all.md)...")
        students = self.prompt_repository.get_students_with_work()
        combined_count = 0
        for student_name in students:
            if self.prompt_repository.generate_student_combined_prompts(student_name):
                combined_count += 1

        print(f"Объединённых промптов создано: {combined_count}")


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
