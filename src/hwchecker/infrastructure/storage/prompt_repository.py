from hwchecker.application.ports import PromptRepository
from hwchecker.utils import (
    generate_prompts,
    generate_student_combined_prompts,
    get_students_with_work,
)


class FilesystemPromptRepository(PromptRepository):
    def generate_assignment_prompts(self, assignment_number: int) -> int:
        return generate_prompts(assignment_number)

    def get_students_with_work(self) -> list[str]:
        return get_students_with_work()

    def generate_student_combined_prompts(self, student_name: str) -> bool:
        return generate_student_combined_prompts(student_name)
