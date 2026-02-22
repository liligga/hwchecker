from pathlib import Path
import shutil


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
                    shutil.rmtree(subdir)
            print(f"Directory {the_dir} is cleaned")
        else:
            current_dir.mkdir()
            print(f"Directory {the_dir} is created empty")


if __name__ == "__main__":
    clean_files()
