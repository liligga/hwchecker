def run_downloader(json_path="submissions.json", submissions_dir="submissions"):
    print("\nЗапуск загрузчика...")
    print(f"JSON: {json_path}")
    print(f"Директория: {submissions_dir}")
    try:
        from hwchecker.downloader import main as downloader_main

        downloader_main(json_path, submissions_dir)
    except Exception as e:
        print(f"Ошибка при запуске загрузчика: {e}")
