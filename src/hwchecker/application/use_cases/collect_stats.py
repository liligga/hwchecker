import json
from pathlib import Path


def count_stats(json_path="submissions.json", prompts_dir="prompts"):
    print("\n=== Статистика ===")

    submission_count = 0
    unique_students = set()
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data and isinstance(data, list):
            entries = [e for e in data if not (isinstance(e, dict) and "_complete" in e)]
            submission_count = len(entries)
            unique_students = {e.get("student_folder_name") or e.get("student_name") for e in entries}
    except FileNotFoundError:
        print(f"Файл {json_path} не найден")
        return
    except json.JSONDecodeError:
        print(f"Ошибка чтения {json_path}")
        return

    student_count = len(unique_students - {None})

    prompt_count = 0
    prompt_student_count = 0
    prompts_path = Path(prompts_dir)
    if prompts_path.exists():
        for student_dir in prompts_path.iterdir():
            if not student_dir.is_dir():
                continue
            hw_prompts = [f for f in student_dir.glob("*.md") if f.name != "all.md"]
            if hw_prompts:
                prompt_student_count += 1
                prompt_count += len(hw_prompts)

    print(f"\nНайдено сдач в LMS: {submission_count} | Студентов: {student_count}")
    print(f"Промптов создано: {prompt_count} | Студентов с промптами: {prompt_student_count}")
    if submission_count > 0:
        print(f"Покрытие: {prompt_count}/{submission_count} ({prompt_count / submission_count * 100:.1f}%)")
    else:
        print("Покрытие: N/A")
