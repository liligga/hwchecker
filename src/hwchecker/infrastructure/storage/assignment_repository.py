from hwchecker.application.ports import AssignmentRepository
from hwchecker.utils import get_available_assignments, get_students_for_assignment


class FilesystemAssignmentRepository(AssignmentRepository):
    def get_available_assignments(self) -> list[int]:
        return get_available_assignments()

    def get_students_for_assignment(self, assignment_number: int) -> list[str]:
        return get_students_for_assignment(assignment_number)
