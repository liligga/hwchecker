import json
import os
import re
from pathlib import Path
from src.constants import GENERAL_PROMPT, COMBINED_PROMPT_HEADER, GENERAL_PROMPT_2


def transliterate_name(name: str) -> str:
    """
    Транслитерирует кириллические символы в латиницу и заменяет пробелы на underscore.

    Args:
        name: Оригинальное имя студента

    Returns:
        str: Безопасное имя для использования в качестве папки
    """
    mapping = {
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "е": "e",
        "ё": "yo",
        "ж": "zh",
        "з": "z",
        "и": "i",
        "й": "y",
        "к": "k",
        "л": "l",
        "м": "m",
        "н": "n",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "у": "u",
        "ф": "f",
        "х": "h",
        "ц": "ts",
        "ч": "ch",
        "ш": "sh",
        "щ": "shch",
        "ъ": "",
        "ы": "y",
        "ь": "",
        "э": "e",
        "ю": "yu",
        "я": "ya",
        "А": "A",
        "Б": "B",
        "В": "V",
        "Г": "G",
        "Д": "D",
        "Е": "E",
        "Ё": "Yo",
        "Ж": "Zh",
        "З": "Z",
        "И": "I",
        "Й": "Y",
        "К": "K",
        "Л": "L",
        "М": "M",
        "Н": "N",
        "О": "O",
        "П": "P",
        "Р": "R",
        "С": "S",
        "Т": "T",
        "У": "U",
        "Ф": "F",
        "Х": "H",
        "Ц": "Ts",
        "Ч": "Ch",
        "Ш": "Sh",
        "Щ": "Shch",
        "Ъ": "",
        "Ы": "Y",
        "Ь": "",
        "Э": "E",
        "Ю": "Yu",
        "Я": "Ya",
    }

    transliterated = "".join(mapping.get(c, c) for c in name)
    clean_name = re.sub(r"\s+", "_", transliterated)
    return clean_name


def get_submission_type_for_hw(student_folder_name, hw_number, submissions_file="submissions.json"):
    """
    Ищет тип сдачи (github/file/None) для конкретного студента и номера ДЗ.

    Args:
        student_folder_name: Имя папки студента (e.g. 'Ivanov_Ivan')
        hw_number: Номер домашнего задания
        submissions_file: Путь к submissions.json

    Returns:
        str or None: 'github', 'file' или None если запись не найдена
    """
    try:
        with open(submissions_file, "r", encoding="utf-8") as f:
            submissions = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    for entry in submissions:
        if isinstance(entry, dict) and "_complete" not in entry:
            if (entry.get("student_folder_name") == student_folder_name and
                    entry.get("hw_number") == hw_number):
                return entry.get("submission_type")
    return None


def is_no_github(student_name, assignment_number, mapping_file="evaluation_mapping.json"):
    """
    Проверяет флаг no_github для студента и номера ДЗ в evaluation_mapping.json.

    Args:
        student_name: Имя папки студента
        assignment_number: Номер задания
        mapping_file: Путь к mapping файлу

    Returns:
        bool: True если помечено как 'без гитхаба'
    """
    try:
        with open(mapping_file, "r", encoding="utf-8") as f:
            mapping = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    return mapping.get(student_name, {}).get(str(assignment_number), {}).get("no_github", False)


def save_result_md(student_name, assignment_number, content, results_dir="result"):
    """
    Сохраняет результат оценки в отдельный .md файл.

    Args:
        student_name: Имя папки студента
        assignment_number: Номер задания
        content: Текст результата
        results_dir: Директория для сохранения результатов
    """
    result_path = Path(results_dir) / student_name
    result_path.mkdir(parents=True, exist_ok=True)
    result_file = result_path / f"{student_name}_hw{assignment_number}.md"
    result_file.write_text(content, encoding="utf-8")


def get_prompt_template():
    """
    Возвращает шаблон промпта для оценки домашних заданий.
    """
    return GENERAL_PROMPT_2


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

    # Более гибкие паттерны для поиска работ
    patterns = [
        # Форматы: hw_1.py, homework_1.py, dz_1.py, hm_1.py, lesson_1.py
        rf"(?:hw|homework|dz|hm|dzlesson|zadanie|home_work)[-_\s.]*{assignment_number}(?:[-_\s.]+.*)?\.py$",
        # Форматы без разделителя: hw1.py, homework1.py, dz1.py
        rf"(?:hw|homework|dz|hm|dzlesson|zadanie|home_work){assignment_number}(?:[-_\s.]+.*)?\.py$",
    ]

    exclude_dirs = {".git", ".idea", "__pycache__", "Lessons", "lessons"}

    matching_files = []
    for file_path in submissions_path.rglob("*.py"):
        if any(part in exclude_dirs for part in file_path.parts):
            continue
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


def generate_prompt(assignment_number, assignment_text, student_files, student_name):
    """
    Генерирует промпт для оценки работы студента.

    Args:
        assignment_number: Номер задания
        assignment_text: Текст задания
        student_files: Список файлов с кодом студента
        student_name: Имя студента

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
        student_name=student_name,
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


def update_evaluation_mapping(
    student_name,
    assignment_number,
    assignment_file,
    submission_files,
    mapping_file="evaluation_mapping.json",
    no_github=False,
):
    """
    Updates the evaluation mapping JSON with file locations for a student's homework.
    Called during prompt generation so the mapping stays in sync with generated prompts.

    Args:
        student_name: Folder name of the student (e.g. 'Abdiganiev_Tugolbay')
        assignment_number: Homework number (int)
        assignment_file: Relative path to the assignment text file
        submission_files: List of relative paths to the student's submission files
        mapping_file: Path to the mapping JSON file
    """
    mapping_path = Path(mapping_file)
    if mapping_path.exists():
        with open(mapping_path, "r", encoding="utf-8") as f:
            mapping = json.load(f)
    else:
        mapping = {}

    if student_name not in mapping:
        mapping[student_name] = {}

    result_file = f"result/{student_name}/{student_name}_hw{assignment_number}.md"

    mapping[student_name][str(assignment_number)] = {
        "assignment_file": assignment_file,
        "submission_files": [str(p) for p in submission_files],
        "result_file": result_file,
        "no_github": no_github,
    }

    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)


def save_result(student_name, assignment_number, content, results_file="results.json"):
    """
    Сохраняет результат в JSON файл.

    Args:
        student_name: Имя студента
        assignment_number: Номер задания
        content: Текст результата
        results_file: Путь к JSON файлу с результатами
    """
    results_path = Path(results_file)
    if results_path.exists():
        with open(results_path, "r", encoding="utf-8") as f:
            results = json.load(f)
    else:
        results = {}

    if student_name not in results:
        results[student_name] = {}

    results[student_name][f"hw{assignment_number}"] = content

    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Result saved: {student_name} - Homework {assignment_number}")


def get_students_for_assignment(assignment_number, submissions_dir="submissions"):
    """
    Возвращает список студентов, у которых есть файлы для указанного задания.

    Args:
        assignment_number: Номер задания
        submissions_dir: Директория с работами студентов

    Returns:
        list: Список имён студентов, у которых найдены файлы для этого задания
    """
    students = get_students_with_work(submissions_dir)
    return [
        s for s in students
        if find_student_work_files(assignment_number, s, submissions_dir)
    ]


def process_assignment(assignment_number, evaluator=None, student_name=None):
    """
    Обрабатывает задание: находит файлы студентов, отправляет в LLM и сохраняет результаты.

    Args:
        assignment_number: Номер задания
        evaluator: Функция для оценки (принимает промпт, возвращает результат)
        student_name: Имя конкретного студента (None — обработать всех)
    """
    if evaluator is None:
        from src.llm import evaluate_homework

        evaluator = evaluate_homework

    print(f"\nОбработка задания {assignment_number}...", flush=True)

    assignment_text = read_assignment_text(assignment_number)
    if assignment_text is None:
        print(f"Текст задания не найден: homeworks/{assignment_number}.md")
        return False

    if student_name:
        students = [student_name]
    else:
        students = get_students_with_work()

    if not students:
        print("Не найдены директории с работами студентов в submissions/")
        return False

    students_with_files = []
    for s in students:
        files = find_student_work_files(assignment_number, s)
        if files:
            students_with_files.append((s, files))

    if not students_with_files:
        print(f"Нет файлов для задания {assignment_number}")
        return False

    total = len(students_with_files)
    for idx, (s, student_files) in enumerate(students_with_files, 1):
        prompt_file = Path("prompts") / s / f"{assignment_number}.md"
        if prompt_file.exists():
            prompt = prompt_file.read_text(encoding="utf-8")
        else:
            prompt = generate_prompt(
                assignment_number, assignment_text, student_files, s
            )

        print(f"[{idx}/{total}] Отправка ДЗ {assignment_number} студента {s} на проверку...", flush=True)
        result = evaluator(prompt)
        print(f"[{idx}/{total}] Ответ получен для {s}", flush=True)

        if is_no_github(s, assignment_number):
            result = "⚠️ Без гитхаба\n\n" + result

        save_result(s, assignment_number, result)
        save_result_md(s, assignment_number, result)

    return True


def generate_prompts(assignment_number):
    """
    Генерирует промпты для всех студентов без вызова LLM.

    Args:
        assignment_number: Номер задания

    Returns:
        int: Количество созданных промптов
    """
    print(f"\nGenerating prompts for Assignment {assignment_number}...")

    assignment_text = read_assignment_text(assignment_number)
    if assignment_text is None:
        print(f"Assignment text not found: homeworks/{assignment_number}.md")
        return 0

    students = get_students_with_work()
    if not students:
        print("No student work directories found in submissions/")
        return 0

    prompts_created = 0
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

        no_github = False
        if assignment_number > 4:
            sub_type = get_submission_type_for_hw(student_name, assignment_number)
            if sub_type is not None and sub_type != "github":
                no_github = True

        prompt = generate_prompt(
            assignment_number, assignment_text, student_files, student_name
        )
        save_prompt(assignment_number, student_name, prompt)
        update_evaluation_mapping(
            student_name=student_name,
            assignment_number=assignment_number,
            assignment_file=f"homeworks/{assignment_number}.md",
            submission_files=student_files,
            no_github=no_github,
        )
        prompts_created += 1

    return prompts_created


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


def generate_combined_prompt(student_name, assignments_data):
    """
    Генерирует единый промпт со всеми домашними заданиями студента.

    Args:
        student_name: Имя студента
        assignments_data: Список кортежей (assignment_number, assignment_text, student_files)

    Returns:
        str: Сгенерированный промпт или None если нет данных
    """
    if not assignments_data:
        return None

    assignment_numbers = [str(num) for num, _, _ in assignments_data]
    combined = COMBINED_PROMPT_HEADER.format(
        student_name=student_name,
        assignments=", ".join(assignment_numbers),
    )

    for assignment_number, assignment_text, student_files in assignments_data:
        section_divider = "=" * 80
        combined += f"{section_divider}\n"
        combined += f"# ASSIGNMENT {assignment_number}\n"
        combined += f"{section_divider}\n\n"

        individual_prompt = generate_prompt(
            assignment_number, assignment_text, student_files, student_name
        )
        combined += individual_prompt
        combined += f"\n{section_divider}\n"
        combined += f"# ASSIGNMENT {assignment_number} — END\n"
        combined += f"{section_divider}\n\n"

    return combined


def generate_student_combined_prompts(
    student_name,
    submissions_dir="submissions",
    homeworks_dir="homeworks",
    prompts_dir="prompts",
):
    """
    Генерирует единый файл all.md со всеми заданиями студента.

    Args:
        student_name: Имя студента
        submissions_dir: Директория с работами студентов
        homeworks_dir: Директория с условиями заданий
        prompts_dir: Директория для сохранения промптов

    Returns:
        bool: True если файл создан, False если нет данных
    """
    assignments = get_available_assignments(homeworks_dir)
    assignments_data = []

    for assignment_number in assignments:
        assignment_text = read_assignment_text(assignment_number, homeworks_dir)
        if assignment_text is None:
            continue

        student_files = find_student_work_files(
            assignment_number, student_name, submissions_dir
        )
        if not student_files:
            continue

        assignments_data.append((assignment_number, assignment_text, student_files))

    if not assignments_data:
        return False

    combined_prompt = generate_combined_prompt(student_name, assignments_data)

    prompts_path = Path(prompts_dir) / student_name
    prompts_path.mkdir(parents=True, exist_ok=True)

    output_file = prompts_path / "all.md"
    output_file.write_text(combined_prompt, encoding="utf-8")
    print(f"Combined prompt saved to: {output_file}")

    return True
