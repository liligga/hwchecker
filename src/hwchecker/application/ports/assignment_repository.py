from typing import Protocol


class AssignmentRepository(Protocol):
    def get_available_assignments(self) -> list[int]:
        ...

    def get_students_for_assignment(self, assignment_number: int) -> list[str]:
        ...
