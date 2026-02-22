import asyncio
import hashlib
import json
import logging
import os
import re
import subprocess
import urllib.parse
from pathlib import Path
from typing import Optional
import aiohttp
from src.config import get_logger

logger = get_logger(__name__)


async def download_file(
    url: str,
    dest_path: Path,
    session: Optional[aiohttp.ClientSession] = None,
    chunk_size: int = 8192,
) -> bool:
    """
    Скачивает файл по URL в указанное место назначения.

    Args:
        url: URL для скачивания
        dest_path: Путь назначения для файла
        session: Сессия aiohttp (если None, создаётся временная)
        chunk_size: Размер чанка для скачивания

    Returns:
        bool: True если успешно, False в противном случае
    """
    should_close_session = session is None
    if should_close_session:
        session = aiohttp.ClientSession()

    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        async with session.get(url) as response:
            if response.status == 403:
                logger.error(
                    f"Ошибка доступа (403) - возможно, ссылка истекла. URL: {url[:80]}..."
                )
                return False
            if response.status != 200:
                logger.error(f"Ошибка скачивания {url}: статус {response.status}")
                return False

            with open(dest_path, "wb") as f:
                async for chunk in response.content.iter_chunked(chunk_size):
                    f.write(chunk)

        logger.info(f"Файл скачан: {dest_path}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при скачивании {url}: {e}")
        return False
    finally:
        if should_close_session:
            await session.close()


def extract_filename_from_url(url: str) -> str:
    """
    Извлекает имя файла из URL или генерирует хеш-имя.

    Args:
        url: URL файла

    Returns:
        str: Имя файла
    """
    try:
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query)

        if "response-content-disposition" in query:
            disposition = query["response-content-disposition"][0]
            match = re.search(r'filename\*?=["\']?([^";\']+)', disposition)
            if match:
                filename = match.group(1)
                if filename.startswith("UTF-8''"):
                    filename = filename[7:]
                return filename

        if "filename" in query:
            return query["filename"][0]

        path = Path(parsed.path)
        if path.suffix:
            return path.name

        return hashlib.md5(url.encode()).hexdigest() + ".py"
    except Exception as e:
        logger.error(f"Ошибка при извлечении имени файла из {url}: {e}")
        return hashlib.md5(url.encode()).hexdigest() + ".py"


def parse_github_url(url: str) -> Optional[dict]:
    """
    Парсит URL GitHub и возвращает компоненты.

    Args:
        url: URL GitHub

    Returns:
        dict: {"owner": str, "repo": str, "branch": str|None, "path": str|None, "type": str}
              или None если URL не распознан
    """
    patterns = [
        (
            r"https?://github\.com/([^/]+)/([^/]+)\.git",
            "repo",
            None,
            None,
        ),
        (
            r"https?://github\.com/([^/]+)/([^/]+)/tree/([^/]+)/?(.*)",
            "tree",
            lambda m: m.group(3),
            lambda m: m.group(4) if m.group(4) else None,
        ),
        (
            r"https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)",
            "blob",
            lambda m: m.group(3),
            lambda m: m.group(4),
        ),
        (
            r"https?://github\.com/([^/]+)/([^/]+)$",
            "repo",
            None,
            None,
        ),
    ]

    for pattern, url_type, branch_fn, path_fn in patterns:
        match = re.match(pattern, url)
        if match:
            result = {
                "owner": match.group(1),
                "repo": match.group(2),
                "branch": branch_fn(match) if branch_fn else None,
                "path": path_fn(match) if path_fn else None,
                "type": url_type,
            }
            return result

    logger.error(f"Не удалось распознать GitHub URL: {url}")
    return None


async def download_github_raw(
    owner: str,
    repo: str,
    branch: str,
    path: str,
    dest_path: Path,
    session: Optional[aiohttp.ClientSession] = None,
) -> bool:
    """
    Скачивает отдельный файл с GitHub через raw.githubusercontent.com.

    Args:
        owner: Владелец репозитория
        repo: Название репозитория
        branch: Ветка
        path: Путь к файлу в репозитории
        dest_path: Путь назначения
        session: Сессия aiohttp

    Returns:
        bool: True если успешно, False в противном случае
    """
    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    return await download_file(raw_url, dest_path, session)


async def clone_github_repo(
    url: str,
    dest_path: Path,
    depth: int = 1,
    timeout: int = 300,
) -> bool:
    """
    Клонирует репозиторий GitHub.

    Args:
        url: URL репозитория
        dest_path: Путь назначения
        depth: Глубина клонирования (1 = только последняя версия)
        timeout: Таймаут в секундах

    Returns:
        bool: True если успешно, False в противном случае
    """
    try:
        parsed = parse_github_url(url)
        if not parsed:
            return False

        owner = parsed["owner"]
        repo = parsed["repo"]
        branch = parsed["branch"] or "main"

        clone_url = f"https://github.com/{owner}/{repo}.git"

        dest_path.parent.mkdir(parents=True, exist_ok=True)

        if dest_path.exists():
            import shutil

            shutil.rmtree(dest_path)
            logger.info(f"Удалена существующая директория: {dest_path}")

        cmd = [
            "git",
            "clone",
            "--depth",
            str(depth),
            "--branch",
            branch,
            clone_url,
            str(dest_path),
        ]

        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                result.communicate(), timeout=timeout
            )
        except asyncio.TimeoutError:
            result.kill()
            logger.error(f"Таймаут клонирования {url}")
            return False

        if result.returncode != 0:
            error_msg = stderr.decode("utf-8", errors="ignore")
            logger.error(f"Ошибка клонирования {url}: {error_msg}")
            return False

        logger.info(f"Репозиторий склонирован: {dest_path}")
        return True

    except Exception as e:
        logger.error(f"Ошибка при клонировании {url}: {e}")
        return False


async def process_submission(
    submission: dict,
    submissions_dir: Path,
    session: Optional[aiohttp.ClientSession] = None,
) -> bool:
    """
    Обрабатывает одну сдачу студента.

    Args:
        submission: Словарь с данными о сдаче
        submissions_dir: Директория для сохранения
        session: Сессия aiohttp

    Returns:
        bool: True если успешно, False в противном случае
    """
    student_name = submission.get("student_name")
    submission_type = submission.get("submission_type")
    submission_url = submission.get("submission_url")

    if not student_name or not submission_type or not submission_url:
        if submission.get("_complete"):
            return False
        logger.warning(f"Пропущена неполная сдача: {submission}")
        return False

    student_dir = submissions_dir / student_name
    student_dir.mkdir(parents=True, exist_ok=True)

    try:
        if submission_type == "file":
            filename = extract_filename_from_url(submission_url)
            dest_path = student_dir / filename
            return await download_file(submission_url, dest_path, session)

        elif submission_type == "github":
            github_data = parse_github_url(submission_url)
            if not github_data:
                return False

            if github_data["type"] == "blob":
                dest_path = student_dir / Path(github_data["path"]).name
                return await download_github_raw(
                    github_data["owner"],
                    github_data["repo"],
                    github_data["branch"],
                    github_data["path"],
                    dest_path,
                    session,
                )
            else:
                dest_path = student_dir / github_data["repo"]
                return await clone_github_repo(submission_url, dest_path)

        else:
            logger.warning(f"Неизвестный тип сдачи: {submission_type}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при обработке сдачи {student_name}: {e}")
        return False


async def process_all_submissions(
    json_path: str = "submissions.json",
    submissions_dir: str = "submissions",
    max_concurrent: int = 5,
) -> None:
    """
    Основная точка входа. Читает submissions.json и обрабатывает все записи.

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
        max_concurrent: Максимальное количество одновременных загрузок
    """
    import json

    submissions_dir_path = Path(submissions_dir)
    submissions_dir_path.mkdir(parents=True, exist_ok=True)

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            submissions = json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении {json_path}: {e}")
        return

    logger.info(f"Начинаю обработку {len(submissions)} сдач")

    semaphore = asyncio.Semaphore(max_concurrent)

    async with aiohttp.ClientSession() as session:
        tasks = []

        for submission in submissions:
            task = asyncio.create_task(
                process_with_semaphore(
                    submission, session, semaphore, submissions_dir_path
                )
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks)

        successful = sum(1 for r in results if r)
        failed = len(results) - successful

        logger.info(f"Обработка завершена: {successful} успешно, {failed} с ошибками")


async def process_with_semaphore(
    submission: dict,
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    submissions_dir: Path,
) -> bool:
    """
    Обёртка для обработки сдачи с семафором.

    Args:
        submission: Данные о сдаче
        session: Сессия aiohttp
        semaphore: Семофор для ограничения одновременных задач
        submissions_dir: Директория для сохранения файлов

    Returns:
        bool: Результат обработки
    """
    async with semaphore:
        return await process_submission(submission, submissions_dir, session)


def read_json_file(json_path: str) -> list:
    """
    Читает JSON файл и возвращает список записей.

    Args:
        json_path: Путь к JSON файлу

    Returns:
        list: Список записей или пустой список при ошибке
    """
    try:
        if not Path(json_path).exists():
            return []
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении {json_path}: {e}")
        return []


def get_processed_urls(json_path: str) -> set:
    """
    Возвращает множество уже обработанных URL домашних заданий.

    Args:
        json_path: Путь к JSON файлу

    Returns:
        set: Множество обработанных homework_url
    """
    entries = read_json_file(json_path)
    return {entry.get("homework_url") for entry in entries if entry.get("homework_url")}


async def watch_and_process(
    json_path: str = "submissions.json",
    submissions_dir: str = "submissions",
    poll_interval: int = 2,
    max_concurrent: int = 5,
    final_wait: int = 5,
) -> None:
    """
    Следит за файлом и обрабатывает новые записи.

    Args:
        json_path: Путь к JSON файлу
        submissions_dir: Директория для сохранения файлов
        poll_interval: Интервал опроса в секундах
        max_concurrent: Максимальное количество одновременных загрузок
        final_wait: Время ожидания после флага завершения (секунды)
    """
    submissions_dir_path = Path(submissions_dir)
    submissions_dir_path.mkdir(parents=True, exist_ok=True)

    processed_urls = set()
    complete = False

    logger.info(f"Загрузчик запущен, отслеживание: {json_path}")
    logger.info(f"Интервал опроса: {poll_interval} сек")
    logger.info(f"Финальное ожидание: {final_wait} сек")

    while True:
        entries = read_json_file(json_path)

        complete = any(entry.get("_complete") for entry in entries)

        new_entries = [
            entry
            for entry in entries
            if entry.get("homework_url")
            and entry.get("homework_url") not in processed_urls
        ]

        if new_entries:
            logger.info(f"Найдено {len(new_entries)} новых сдач для обработки")

            semaphore = asyncio.Semaphore(max_concurrent)

            async def process_with_semaphore(
                submission: dict, session: aiohttp.ClientSession, sem: asyncio.Semaphore
            ) -> bool:
                async with sem:
                    return await process_submission(
                        submission, submissions_dir_path, session
                    )

            async with aiohttp.ClientSession() as session:
                tasks = [
                    process_with_semaphore(entry, session, semaphore)
                    for entry in new_entries
                ]
                results = await asyncio.gather(*tasks)

                successful = sum(1 for r in results if r)
                failed = len(results) - successful

                if successful:
                    logger.info(f"Обработано {successful} сдач успешно")
                if failed:
                    logger.warning(f"Ошибок при обработке: {failed}")

                for entry in new_entries:
                    if entry.get("homework_url"):
                        processed_urls.add(entry["homework_url"])

        if complete:
            logger.info("Получен сигнал завершения от браузера")
            logger.info(f"Ожидание {final_wait} сек перед финальной проверкой...")
            await asyncio.sleep(final_wait)

            entries = read_json_file(json_path)
            new_entries = [
                entry
                for entry in entries
                if entry.get("homework_url")
                and entry.get("homework_url") not in processed_urls
            ]

            if new_entries:
                logger.info(
                    f"Найдено {len(new_entries)} дополнительных записей после ожидания"
                )

                semaphore = asyncio.Semaphore(max_concurrent)

                async def process_with_semaphore(
                    submission: dict,
                    session: aiohttp.ClientSession,
                    sem: asyncio.Semaphore,
                ) -> bool:
                    async with sem:
                        return await process_submission(
                            submission, submissions_dir_path, session
                        )

                async with aiohttp.ClientSession() as session:
                    tasks = [
                        process_with_semaphore(entry, session, semaphore)
                        for entry in new_entries
                    ]
                    results = await asyncio.gather(*tasks)

                    successful = sum(1 for r in results if r)
                    failed = len(results) - successful

                    if successful:
                        logger.info(f"Обработано {successful} сдач успешно")
                    if failed:
                        logger.warning(f"Ошибок при обработке: {failed}")

                    for entry in new_entries:
                        if entry.get("homework_url"):
                            processed_urls.add(entry["homework_url"])

            break

        await asyncio.sleep(poll_interval)

    logger.info(f"Загрузчик завершил работу. Обработано: {len(processed_urls)} сдач")


def main(
    json_path: str = "submissions.json",
    submissions_dir: str = "submissions",
    watch: bool = False,
):
    """
    Синхронная обёртка для запуска из main().

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
        watch: Режим отслеживания файла
    """
    if watch:
        asyncio.run(watch_and_process(json_path, submissions_dir))
    else:
        asyncio.run(process_all_submissions(json_path, submissions_dir))


if __name__ == "__main__":
    main()
