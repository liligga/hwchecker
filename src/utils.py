import os
import re
from pathlib import Path
from src.constants import GENERAL_PROMPT


def get_prompt_template():
    """
    Возвращает шаблон промпта для оценки домашних заданий.

    Returns:
        str: Шаблон промпта для оценки
    """
    return GENERAL_PROMPT


def get_custom_rules():
    """
    Возвращает пользовательские правила для оценки кода.

    Returns:
        str: Правила проверки в формате строки
    """
    return """- Check if classes have all required attributes
- Verify methods have correct signatures
- Ensure proper class inheritance is used
- Check if required number of objects are created
- Verify method outputs match expected format"""


def get_students_with_work(submissions_dir="submissions"):
    """
    Находит имена студентов на основе поддиректорий в submissions/.

    Args:
        submissions_dir: Директория с работами студентов

    Returns:
        list: Список имён студентов
    """
    submissions_path = Path(submissions_dir)
    if not submissions_path.exists():
        return []

    students = []
    for subdir in submissions_path.iterdir():
        if subdir.is_dir():
            students.append(subdir.name)

    return sorted(students)


def find_student_work_files(
    assignment_number, student_name, submissions_dir="submissions"
):
    """
    Находит файлы работ студентов для указанного задания.

    Args:
        assignment_number: Номер задания
        student_name: Имя студента
        submissions_dir: Директория с работами студентов

    Returns:
        list: Список путей к найденным файлам
    """
    submissions_path = Path(submissions_dir) / student_name
    if not submissions_path.exists():
        return []

    patterns = [
        rf"hw_{assignment_number}\.py$",
        rf"homework{assignment_number}\.py$",
        rf"homework_{assignment_number}\.py$",
        rf"hw{assignment_number}\.py$",
    ]

    matching_files = []
    for file_path in submissions_path.glob("*.py"):
        for pattern in patterns:
            if re.match(pattern, file_path.name):
                matching_files.append(file_path)
                break

    return matching_files


def read_assignment_text(assignment_number, homeworks_dir="homeworks"):
    """
    Читает текст задания из файла.

    Args:
        assignment_number: Номер задания
        homeworks_dir: Директория с заданиями

    Returns:
        str or None: Текст задания или None если файл не найден
    """
    assignment_path = Path(homeworks_dir) / f"{assignment_number}.md"
    if assignment_path.exists():
        return assignment_path.read_text(encoding="utf-8")
    return None


def read_student_code(file_path):
    """
    Читает код студента из файла.

    Args:
        file_path: Путь к файлу с кодом

    Returns:
        str: Содержимое файла
    """
    return file_path.read_text(encoding="utf-8")


def generate_prompt(assignment_number, assignment_text, student_files):
    """
    Генерирует промпт для оценки работы студента.

    Args:
        assignment_number: Номер задания
        assignment_text: Текст задания
        student_files: Список файлов с кодом студента

    Returns:
        str: Сгенерированный промпт
    """
    student_code = ""

    for idx, file_path in enumerate(student_files, 1):
        code = read_student_code(file_path)
        student_code += f"\n# File: {file_path.name}\n\n{code}\n"
        student_code += "-" * 80 + "\n"

    prompt = get_prompt_template().format(
        number=assignment_number,
        assignment_text=assignment_text,
        student_code=student_code,
        custom_rules=get_custom_rules(),
    )

    return prompt


def save_prompt(assignment_number, student_name, prompt, prompts_dir="prompts"):
    """
    Сохраняет промпт в файл.

    Args:
        assignment_number: Номер задания
        student_name: Имя студента
        prompt: Текст промпта
        prompts_dir: Директория для сохранения промптов
    """
    prompts_path = Path(prompts_dir) / student_name
    prompts_path.mkdir(parents=True, exist_ok=True)

    output_file = prompts_path / f"{assignment_number}.md"
    output_file.write_text(prompt, encoding="utf-8")
    print(f"Prompt saved to: {output_file}")


def process_assignment(assignment_number):
    """
    Обрабатывает задание: находит файлы студентов, генерирует промпты.

    Args:
        assignment_number: Номер задания

    Returns:
        bool: True если обработка успешна, False в противном случае
    """
    print(f"\nProcessing Assignment {assignment_number}...")

    assignment_text = read_assignment_text(assignment_number)
    if assignment_text is None:
        print(f"Assignment text not found: homeworks/{assignment_number}.md")
        return False

    students = get_students_with_work()
    if not students:
        print(f"No student work directories found in submissions/")
        return False

    for student_name in students:
        student_files = find_student_work_files(assignment_number, student_name)
        if not student_files:
            print(
                f"No work files found for {student_name} assignment {assignment_number}"
            )
            continue

        print(f"Found {len(student_files)} file(s) for {student_name}:")
        for file_path in student_files:
            print(f"  - {file_path.name}")

        prompt = generate_prompt(assignment_number, assignment_text, student_files)
        save_prompt(assignment_number, student_name, prompt)

    return True


def get_available_assignments(homeworks_dir="homeworks"):
    """
    Возвращает список доступных заданий.

    Args:
        homeworks_dir: Директория с заданиями

    Returns:
        list: Отсортированный список номеров заданий
    """
    homeworks_path = Path(homeworks_dir)
    if not homeworks_path.exists():
        return []

    assignments = []
    for file_path in homeworks_path.glob("*.md"):
        match = re.match(r"(\d+)\.md$", file_path.name)
        if match:
            assignments.append(int(match.group(1)))

    return sorted(assignments)
