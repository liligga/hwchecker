from typing import Protocol


class PromptRepository(Protocol):
    def generate_assignment_prompts(self, assignment_number: int) -> int:
        ...

    def get_students_with_work(self) -> list[str]:
        ...

    def generate_student_combined_prompts(self, student_name: str) -> bool:
        ...
