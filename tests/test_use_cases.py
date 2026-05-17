import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from hwchecker.application.use_cases.generate_prompts import GeneratePromptsUseCase
from hwchecker.application.use_cases.process_assignments import ProcessAssignmentsUseCase


class FakeAssignmentRepository:
    def __init__(self, assignments=None):
        self.assignments = assignments or []
        self.requested_students_for = []

    def get_available_assignments(self):
        return self.assignments

    def get_students_for_assignment(self, assignment_number):
        self.requested_students_for.append(assignment_number)
        return []


class FakePromptRepository:
    def __init__(self):
        self.generated_assignments = []
        self.students = ["Ivanov_Ivan", "Petrova_Anna"]
        self.generated_students = []

    def generate_assignment_prompts(self, assignment_number):
        self.generated_assignments.append(assignment_number)
        return assignment_number * 2

    def get_students_with_work(self):
        return self.students

    def generate_student_combined_prompts(self, student_name):
        self.generated_students.append(student_name)
        return student_name != "Petrova_Anna"


class GeneratePromptsUseCaseTest(unittest.TestCase):
    def test_generates_assignment_and_combined_prompts_through_repositories(self):
        assignment_repository = FakeAssignmentRepository(assignments=[1, 3])
        prompt_repository = FakePromptRepository()
        use_case = GeneratePromptsUseCase(assignment_repository, prompt_repository)

        output = io.StringIO()
        with redirect_stdout(output):
            use_case()

        self.assertEqual([1, 3], prompt_repository.generated_assignments)
        self.assertEqual(["Ivanov_Ivan", "Petrova_Anna"], prompt_repository.generated_students)
        self.assertIn("Всего создано промптов по заданиям: 8", output.getvalue())
        self.assertIn("Объединённых промптов создано: 1", output.getvalue())


class ProcessAssignmentsUseCaseTest(unittest.TestCase):
    def test_processes_assignments_from_repository(self):
        assignment_repository = FakeAssignmentRepository(assignments=[2, 4])
        use_case = ProcessAssignmentsUseCase(assignment_repository)

        output = io.StringIO()
        with redirect_stdout(output):
            with patch(
                "hwchecker.application.use_cases.process_assignments.process_assignment"
            ) as process_assignment:
                use_case(student_name="Ivanov_Ivan")

        self.assertEqual(
            [((2,), {"student_name": "Ivanov_Ivan"}), ((4,), {"student_name": "Ivanov_Ivan"})],
            process_assignment.call_args_list,
        )


if __name__ == "__main__":
    unittest.main()
