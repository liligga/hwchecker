import os
import re
from pathlib import Path
import json
from src.constants import HTML_PAGE_TOP, HTML_PAGE_BOTTOM, HTML_PAGE_MIDDLE


def parse_filename(filename):
    """
    Извлекает имя студента и номер задания из имени файла.

    Args:
        filename: Имя файла

    Returns:
        tuple: (имя_студента, номер_задания) или (None, None)
    """
    patterns = [
        r"^(.+?)_hw_(\d+)\.(md|txt)$",
        r"^(.+?)_hw(\d+)\.(md|txt)$",
        r"^(.+?)_(\d+)\.(md|txt)$",
        r"^(.+?)hw(\d+)\.(md|txt)$",
        r"^(\d+)_(.+?)\.(md|txt)$",
    ]

    for pattern in patterns:
        match = re.match(pattern, filename)
        if match:
            if pattern.startswith("^hw_") or pattern.startswith("^homework"):
                hw_num = int(match.group(1))
                student_name = match.group(2)
            else:
                student_name = match.group(1)
                hw_num = int(match.group(2))
            return student_name, hw_num

    return None, None


def read_evaluation(file_path):
    """
    Читает содержимое оценки из файла.

    Args:
        file_path: Путь к файлу

    Returns:
        str or None: Содержимое файла или None при ошибке
    """
    try:
        return file_path.read_text(encoding="utf-8")
    except:
        return None


def scan_result_directory(result_dir="result"):
    """
    Сканирует директорию result и строит структуру данных оценок.

    Args:
        result_dir: Директория с результатами

    Returns:
        dict: Структура данных оценок по студентам и заданиям
    """
    result_path = Path(result_dir)

    if not result_path.exists():
        print(f"Result directory '{result_dir}' not found.")
        return {}

    evaluations = {}

    for student_dir in result_path.iterdir():
        if not student_dir.is_dir():
            continue

        for file_path in student_dir.glob("*.*"):
            student_name, hw_num = parse_filename(file_path.name)

            if student_name and hw_num:
                content = read_evaluation(file_path)

                if content:
                    if student_name not in evaluations:
                        evaluations[student_name] = {}

                    evaluations[student_name][hw_num] = {
                        "file": str(file_path),
                        "content": content,
                    }

    return evaluations


def generate_html(evaluations, output_file="evaluations.html"):
    """
    Генерирует HTML файл с оценками студентов.

    Args:
        evaluations: Словарь с данными оценок
        output_file: Имя выходного HTML файла
    """

    students_list = sorted(evaluations.keys())
    evaluations_json = json.dumps(evaluations, ensure_ascii=False, indent=2)

    html_content = HTML_PAGE_TOP
    for student in students_list:
        hw_count = len(evaluations[student])
        html_content += f"""
                <div class="student-card" onclick="showStudentDetail('{student}')">
                    <div class="student-name">{student}</div>
                    <div class="homework-count">{hw_count} homework(s)</div>
                </div>
        """
    html_content += HTML_PAGE_MIDDLE + evaluations_json + HTML_PAGE_BOTTOM

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"HTML file generated: {output_file}")
    print(f"Total students: {len(students_list)}")


def main():
    """
    Основная функция для генерации HTML из результатов оценки.

    Сканирует директорию result и создаёт HTML файл с
    интерактивным отображением оценок.
    """
    result_dir = "result"

    evaluations = scan_result_directory(result_dir)

    if not evaluations:
        print(f"No evaluation data found in '{result_dir}' directory.")
        print("Make sure evaluation files exist with naming format:")
        print("  - student_name_hw_number.md")
        print("  - student_name_homework_number.txt")
        print("  - homework_number_student_name.md")
        return

    generate_html(evaluations)


if __name__ == "__main__":
    main()
