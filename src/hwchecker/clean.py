from pathlib import Path
import shutil
import stat
import os


def handle_remove_readonly(func, path, exc):
    """
    Обрабатывает ошибки при удалении файлов с доступом только для чтения (Windows).
    """
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clean_files():
    """
    Очищает или создаёт директории submissions, result, prompts.

    Если директория существует - удаляет все поддиректории в ней.
    Если директория не существует - создаёт её.
    """
    directories = ("submissions", "result", "prompts")
    for the_dir in directories:
        current_dir = Path(the_dir)
        if current_dir.exists():
            for subdir in current_dir.iterdir():
                if subdir.is_dir():
                    try:
                        shutil.rmtree(subdir, onerror=handle_remove_readonly)
                    except Exception as e:
                        print(f"Warning: Could not delete {subdir}: {e}")
            print(f"Directory {the_dir} is cleaned")
        else:
            current_dir.mkdir()
            print(f"Directory {the_dir} is created empty")

    mapping = Path("evaluation_mapping.json")
    if mapping.exists():
        mapping.unlink()
        print("evaluation_mapping.json deleted")


if __name__ == "__main__":
    clean_files()
