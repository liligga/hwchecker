from pathlib import Path


def clean_files():
    """
    Очищает или создаёт директории work, result, prompts.

    Если директория существует - удаляет все файлы в ней.
    Если директория не существует - создаёт её.
    """
    directories = ("work", "result", "prompts")
    for the_dir in directories:
        current_dir = Path(the_dir)
        if current_dir.exists():
            for file_path in current_dir.glob("*.*"):
                Path(file_path).unlink()
            print(f"Directory {the_dir} is cleaned")
        else:
            current_dir.mkdir()
            print(f"Directory {the_dir} is created empty")


if __name__ == "__main__":
    clean_files()
