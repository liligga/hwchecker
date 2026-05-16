import asyncio
import hashlib
import json
import logging
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Optional
import aiohttp
from hwchecker.config import get_logger

logger = get_logger(__name__)


async def rmtree_retry(path: Path, max_retries: int = 3) -> bool:
    """
    Удаляет директорию с повторными попытками для Windows.

    Args:
        path: Путь к директории
        max_retries: Максимальное количество попыток

    Returns:
        bool: True если успешно, False в противном случае
    """
    for attempt in range(max_retries):
        try:
            if sys.platform == "win32":
                for _ in range(5):
                    try:
                        shutil.rmtree(path)
                        return True
                    except PermissionError:
                        await asyncio.sleep(0.2)
                logger.debug(f"shutil.rmtree не сработало, пробуем rmdir для {path}")
                try:
                    subprocess.run(
                        ["rmdir", "/s", "/q", str(path)], check=True, shell=True
                    )
                    return True
                except subprocess.CalledProcessError:
                    pass
            else:
                shutil.rmtree(path)
                return True
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Попытка {attempt + 1}/{max_retries}: не удалось удалить {path}: {e}, повтор через 1 сек"
                )
                await asyncio.sleep(1)
                continue
            logger.error(f"Не удалось удалить {path}: {e}")
            return False
    return False


# Sentinel value returned by download_file when the pre-signed URL has expired.
# The caller should refresh the URL via the LMS browser and retry.
URL_EXPIRED = "URL_EXPIRED"


async def download_file(
    url: str,
    dest_path: Path,
    session: Optional[aiohttp.ClientSession] = None,
    chunk_size: int = 8192,
    max_retries: int = 3,
):
    """
    Скачивает файл по URL в указанное место назначения с поддержкой повторных попыток.

    Args:
        url: URL для скачивания
        dest_path: Путь назначения для файла
        session: Сессия aiohttp (если None, создаётся временная)
        chunk_size: Размер чанка для скачивания
        max_retries: Максимальное количество повторных попыток

    Returns:
        True если успешно, URL_EXPIRED если ссылка истекла, False при других ошибках
    """
    should_close_session = session is None
    if should_close_session:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        session = aiohttp.ClientSession(headers=headers)

    try:
        timeout = aiohttp.ClientTimeout(total=300, connect=30, sock_read=120)

        for attempt in range(max_retries):
            try:
                dest_path.parent.mkdir(parents=True, exist_ok=True)

                if attempt > 0:
                    await asyncio.sleep(0.5)

                logger.debug(f"Попытка {attempt + 1}/{max_retries}: скачивание {url}")

                async with session.get(url, timeout=timeout) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(
                            f"Ошибка скачивания {url}: статус {response.status}"
                        )
                        logger.error(f"Ответ сервера: {error_text[:500]}")
                        # Pre-signed URL expired - no point retrying the same URL
                        if (
                            response.status == 403
                            and "Request has expired" in error_text
                        ):
                            logger.warning(
                                "Ссылка истекла (pre-signed URL expired), нужно обновить через LMS"
                            )
                            return URL_EXPIRED
                        if attempt < max_retries - 1:
                            delay = 5 * (2**attempt) + random.uniform(0, 2)
                            logger.warning(
                                f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                            )
                            await asyncio.sleep(delay)
                            continue
                        return False

                    with open(dest_path, "wb") as f:
                        async for chunk in response.content.iter_chunked(chunk_size):
                            f.write(chunk)

                logger.info(f"Файл скачан: {dest_path}")
                return True
            except asyncio.TimeoutError:
                logger.error(f"Таймаут при скачивании {url}")
                if attempt < max_retries - 1:
                    delay = 5 * (2**attempt) + random.uniform(0, 2)
                    logger.warning(
                        f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                    )
                    await asyncio.sleep(delay)
                    continue
                return False
            except aiohttp.ClientError as e:
                logger.error(
                    f"Ошибка сети при скачивании {url}: {e.__class__.__name__}: {e}"
                )
                if attempt < max_retries - 1:
                    delay = 5 * (2**attempt) + random.uniform(0, 2)
                    logger.warning(
                        f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                    )
                    await asyncio.sleep(delay)
                    continue
                return False
            except Exception as e:
                logger.error(
                    f"Ошибка при скачивании {url}: {e.__class__.__name__}: {e}"
                )
                import traceback

                logger.error(traceback.format_exc())
                if attempt < max_retries - 1:
                    delay = 5 * (2**attempt) + random.uniform(0, 2)
                    logger.warning(
                        f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                    )
                    await asyncio.sleep(delay)
                    continue
                return False

        return False
    except Exception as e:
        logger.error(
            f"Неожиданная ошибка при скачивании {url}: {e.__class__.__name__}: {e}"
        )
        import traceback

        logger.error(traceback.format_exc())
        return False
    finally:
        if should_close_session:
            await session.close()


def fetch_fresh_presigned_url(homework_url: str) -> Optional[str]:
    """
    Открывает страницу домашнего задания через Playwright и извлекает свежую
    pre-signed ссылку на файл.

    Args:
        homework_url: URL страницы домашнего задания в LMS

    Returns:
        str: Свежий URL для скачивания или None при ошибке
    """
    try:
        from playwright.sync_api import sync_playwright
        from hwchecker.browser.config import load_config
        from hwchecker.browser.navigation import (
            perform_login,
            wait_for_login_success,
            navigate_to_page,
        )
        from hwchecker.browser.extraction import extract_student_submission
        from hwchecker.browser.constants import (
            NETWORKIDLE_TIMEOUT_MS,
            SIDEBAR_WAIT_TIMEOUT_MS,
            SELECTOR_SIDEBAR,
        )
        from dotenv import load_dotenv

        load_dotenv()
        config = load_config()
        my_github = config.get("my_github", "")

        logger.info(f"Обновление ссылки через LMS: {homework_url}")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                # Navigate and login
                ok, err = navigate_to_page(page, config["lms_url"])
                if not ok:
                    logger.error(f"Не удалось открыть LMS: {err}")
                    return None
                try:
                    page.wait_for_load_state(
                        "networkidle", timeout=NETWORKIDLE_TIMEOUT_MS
                    )
                except Exception:
                    pass

                ok, err = perform_login(page, config["username"], config["password"])
                if not ok:
                    logger.error(f"Ошибка входа в LMS: {err}")
                    return None
                try:
                    page.wait_for_selector(
                        SELECTOR_SIDEBAR, timeout=SIDEBAR_WAIT_TIMEOUT_MS
                    )
                except Exception:
                    logger.error("Sidebar не появился после входа")
                    return None

                # Go directly to the homework page to get a fresh URL
                ok, err = navigate_to_page(page, homework_url)
                if not ok:
                    logger.error(f"Не удалось открыть страницу ДЗ: {err}")
                    return None
                try:
                    page.wait_for_load_state(
                        "networkidle", timeout=NETWORKIDLE_TIMEOUT_MS
                    )
                except Exception:
                    pass

                submission = extract_student_submission(page, my_github)
                fresh_url = submission.get("url")
                if fresh_url and submission.get("type") == "file":
                    logger.info(f"Получена свежая ссылка: {fresh_url[:80]}...")
                    return fresh_url
                else:
                    logger.error(
                        f"Не удалось извлечь свежую ссылку со страницы {homework_url}"
                    )
                    return None
            finally:
                browser.close()
    except Exception as e:
        logger.error(f"Ошибка при обновлении ссылки: {e.__class__.__name__}: {e}")
        import traceback

        logger.error(traceback.format_exc())
        return None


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
            r"https?://github\.com/([^/]+)/([^/]+)/commit/([a-f0-9]+)",
            "commit",
            None,
            None,
        ),
        (
            r"https?://github\.com/([^/]+)/([^/]+)/commits/([^/]+)/?",
            "repo",
            lambda m: m.group(3),
            None,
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
    max_retries: int = 3,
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
        max_retries: Максимальное количество повторных попыток

    Returns:
        bool: True если успешно, False в противном случае
    """
    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    return await download_file(raw_url, dest_path, session, max_retries=max_retries)


async def clone_github_repo(
    url: str,
    dest_path: Path,
    depth: int = 1,
    timeout: int = 300,
    max_retries: int = 3,
) -> bool:
    """
    Клонирует репозиторий GitHub с поддержкой повторных попыток.

    Args:
        url: URL репозитория
        dest_path: Путь назначения
        depth: Глубина клонирования (1 = только последняя версия)
        timeout: Таймаут в секундах
        max_retries: Максимальное количество повторных попыток

    Returns:
        bool: True если успешно, False в противном случае
    """
    try:
        parsed = parse_github_url(url)
        if not parsed:
            return False

        owner = parsed["owner"]
        repo = parsed["repo"]
        explicit_branch = parsed["branch"]
        branch = explicit_branch or "main"

        clone_url = f"https://github.com/{owner}/{repo}.git"

        dest_path.parent.mkdir(parents=True, exist_ok=True)

        use_temp = not str(dest_path).isascii()
        temp_dir = None
        NON_RETRYABLE_GIT_ERRORS = [
            "Repository not found",
            "could not read Username",
            "fatal: unable to access",
        ]

        for attempt in range(max_retries):
            try:
                clone_target = dest_path
                if use_temp:
                    temp_dir = Path(tempfile.mkdtemp(prefix="hwchecker_"))
                    clone_target = temp_dir / dest_path.name
                    logger.debug(
                        f"Используем временную директорию для Unicode пути: {clone_target}"
                    )

                if clone_target.exists():
                    if not await rmtree_retry(clone_target):
                        logger.error(
                            f"Не удалось удалить существующую директорию: {clone_target}"
                        )
                        return False
                    logger.info(f"Удалена существующая директория: {clone_target}")

                await asyncio.sleep(1 + random.uniform(0, 1))

                cmd = ["git", "clone", "--depth", str(depth)]
                if branch:
                    cmd += ["--branch", branch]
                cmd += [clone_url, str(clone_target)]

                logger.info(
                    f"Попытка {attempt + 1}/{max_retries}: клонирование {clone_url} (ветка: {branch or 'default'})"
                )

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
                    if attempt < max_retries - 1:
                        delay = 5 * (2**attempt) + random.uniform(0, 2)
                        logger.warning(
                            f"Попытка {attempt + 1}/{max_retries}: таймаут клонирования {url}, повтор через {delay:.1f} сек"
                        )
                        await asyncio.sleep(delay)
                        continue
                    logger.error(f"Таймаут клонирования {url}")
                    return False

                if result.returncode != 0:
                    error_msg = stderr.decode("utf-8", errors="ignore")
                    logger.error(
                        f"Ошибка клонирования {clone_url} (код возврата: {result.returncode})"
                    )
                    logger.error(f"Ошибка git:\n{error_msg}")

                    # Если ветка не найдена и была подставлена дефолтная — пробуем без --branch
                    if "not found in upstream origin" in error_msg and not explicit_branch:
                        logger.warning(
                            f"Ветка '{branch}' не найдена, повторяем клонирование без указания ветки"
                        )
                        branch = None  # убираем --branch из следующей попытки
                        continue

                    if any(msg in error_msg for msg in NON_RETRYABLE_GIT_ERRORS):
                        logger.error(
                            f"Фатальная ошибка git, повторные попытки бессмысленны"
                        )
                        return False

                    if attempt < max_retries - 1:
                        delay = 5 * (2**attempt) + random.uniform(0, 2)
                        logger.warning(
                            f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                        )
                        await asyncio.sleep(delay)
                        continue
                    return False

                if use_temp:
                    if dest_path.exists():
                        if not await rmtree_retry(dest_path):
                            logger.error(
                                f"Не удалось удалить существующую директорию: {dest_path}"
                            )
                            if temp_dir and temp_dir.exists():
                                await rmtree_retry(temp_dir)
                            return False
                    shutil.move(str(clone_target), str(dest_path))
                    if temp_dir and temp_dir.exists():
                        await rmtree_retry(temp_dir)
                    logger.debug(f"Перемещено из временной директории в: {dest_path}")

                logger.info(f"Репозиторий склонирован: {dest_path}")
                return True

            except Exception as e:
                logger.error(
                    f"Исключение при клонировании {url}: {e.__class__.__name__}: {e}"
                )
                import traceback

                logger.error(traceback.format_exc())
                if temp_dir and temp_dir.exists():
                    try:
                        await rmtree_retry(temp_dir)
                    except Exception as cleanup_err:
                        logger.error(
                            f"Ошибка при очистке временной директории: {cleanup_err}"
                        )
                if attempt < max_retries - 1:
                    delay = 5 * (2**attempt) + random.uniform(0, 2)
                    logger.warning(
                        f"Попытка {attempt + 1}/{max_retries}: повтор через {delay:.1f} сек"
                    )
                    await asyncio.sleep(delay)
                    continue
                logger.error(
                    f"Ошибка при клонировании {url}: {e.__class__.__name__}: {e}"
                )
                return False

    except Exception as e:
        logger.error(f"Ошибка при клонировании {url}: {e.__class__.__name__}: {e}")
        import traceback

        logger.error(traceback.format_exc())
        return False

    return False


async def process_submission(
    submission: dict,
    submissions_dir: Path,
    session: Optional[aiohttp.ClientSession] = None,
    max_retries: int = 3,
) -> tuple[bool, Optional[str]]:
    """
    Обрабатывает одну сдачу студента.

    Args:
        submission: Словарь с данными о сдаче
        submissions_dir: Директория для сохранения
        session: Сессия aiohttp
        max_retries: Максимальное количество повторных попыток

    Returns:
        tuple: (success: bool, error_message: str|None)
    """
    student_name = submission.get("student_folder_name") or submission.get("student_name")
    submission_type = submission.get("submission_type")
    submission_url = submission.get("submission_url")

    if not student_name or not submission_type or not submission_url:
        if submission.get("_complete"):
            return False, None
        logger.warning(f"Пропущена неполная сдача: {submission}")
        return False, "Incomplete submission"

    student_dir = submissions_dir / student_name
    student_dir.mkdir(parents=True, exist_ok=True)

    try:
        if submission_type == "file":
            filename = extract_filename_from_url(submission_url)
            dest_path = student_dir / filename
            result = await download_file(
                submission_url, dest_path, session, max_retries=max_retries
            )
            if result is URL_EXPIRED:
                # Pre-signed URL expired - refresh it via LMS browser and retry once
                homework_url = submission.get("homework_url")
                if homework_url:
                    logger.info(f"Обновляем ссылку для {student_name} через LMS...")
                    loop = asyncio.get_event_loop()
                    fresh_url = await loop.run_in_executor(
                        None, fetch_fresh_presigned_url, homework_url
                    )
                    if fresh_url:
                        fresh_filename = extract_filename_from_url(fresh_url)
                        fresh_dest = student_dir / fresh_filename
                        result = await download_file(
                            fresh_url, fresh_dest, session, max_retries=max_retries
                        )
                        if result is True:
                            return True, None
                        return False, "File download failed after URL refresh"
                    else:
                        return False, "Could not refresh expired URL"
                else:
                    return (
                        False,
                        "File download failed: URL expired and no homework_url to refresh",
                    )
            if not result:
                return False, "File download failed"
            return True, None

        elif submission_type == "github":
            github_data = parse_github_url(submission_url)
            if not github_data:
                return False, "Invalid GitHub URL"

            if github_data["type"] == "blob":
                dest_path = student_dir / Path(github_data["path"]).name
                result = await download_github_raw(
                    github_data["owner"],
                    github_data["repo"],
                    github_data["branch"],
                    github_data["path"],
                    dest_path,
                    session,
                    max_retries=max_retries,
                )
                if result:
                    return True, None

                logger.warning(
                    f"Failed to download file {github_data['path']}, falling back to cloning entire repo {github_data['owner']}/{github_data['repo']}"
                )

                dest_path = student_dir / github_data["repo"]
                result = await clone_github_repo(
                    submission_url, dest_path, max_retries=max_retries
                )
                if not result:
                    return (
                        False,
                        "GitHub file download failed and repo clone also failed",
                    )
                return True, None
            else:
                dest_path = student_dir / github_data["repo"]
                result = await clone_github_repo(
                    submission_url, dest_path, max_retries=max_retries
                )
                if not result:
                    return False, "GitHub clone failed"
                return True, None

        else:
            logger.warning(f"Неизвестный тип сдачи: {submission_type}")
            return False, f"Unknown submission type: {submission_type}"

    except Exception as e:
        logger.error(f"Ошибка при обработке сдачи {student_name}: {e}")
        return False, str(e)


async def process_all_submissions(
    json_path: str = "submissions.json",
    submissions_dir: str = "submissions",
    max_concurrent: int = 5,
    delay_between_downloads: float = 1.0,
) -> None:
    """
    Основная точка входа. Читает submissions.json и обрабатывает все записи.

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
        max_concurrent: Максимальное количество одновременных загрузок
        delay_between_downloads: Задержка между загрузками в секундах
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

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    async with aiohttp.ClientSession(headers=headers) as session:
        tasks = []
        submissions = [sub for sub in submissions if "_complete" not in sub]
        submissions_with_index = [(sub, i) for i, sub in enumerate(submissions)]

        for submission, idx in submissions_with_index:
            task = asyncio.create_task(
                process_with_semaphore(
                    submission,
                    session,
                    semaphore,
                    submissions_dir_path,
                    delay_between_downloads,
                )
            )
            tasks.append((task, submission, idx))

        results = []
        for task, submission, idx in tasks:
            result = await task
            results.append((result, submission, idx))

        successful = sum(1 for r, _, _ in results if r[0])
        failed = len(results) - successful

        logger.info(f"Обработка завершена: {successful} успешно, {failed} с ошибками")

        if failed > 0:
            print("\n" + "=" * 60)
            print("СТАТИСТИКА ЗАГРУЗКИ")
            print("=" * 60)
            print(f"\nВсего сдач: {len(submissions)}")
            print(f"Успешно загружено: {successful}")
            print(f"Не удалось загрузить: {failed}")
            print("\nОшибки загрузки:")
            print("-" * 60)
            for result, sub, idx in results:
                if not result[0]:
                    student_name = sub.get("student_name", "Unknown")
                    sub_type = sub.get("submission_type", "Unknown")
                    sub_url = sub.get("submission_url", "N/A")
                    error = result[1] if result[1] else "Unknown error"
                    print(f"\n[{idx}] {student_name}")
                    print(f"    Тип: {sub_type}")
                    print(f"    Ошибка: {error}")
                    if sub_url != "N/A":
                        print(
                            f"    URL: {sub_url[:80]}..."
                            if len(sub_url) > 80
                            else f"    URL: {sub_url}"
                        )
            print("\n" + "=" * 60)


async def process_with_semaphore(
    submission: dict,
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    submissions_dir: Path,
    delay_between_downloads: float = 1.0,
) -> tuple[bool, Optional[str]]:
    """
    Обёртка для обработки сдачи с семафором.

    Args:
        submission: Данные о сдаче
        session: Сессия aiohttp
        semaphore: Семофор для ограничения одновременных задач
        submissions_dir: Директория для сохранения файлов
        delay_between_downloads: Задержка между загрузками для ограничения скорости

    Returns:
        tuple: (success: bool, error_message: str|None)
    """
    async with semaphore:
        result = await process_submission(submission, submissions_dir, session)
        await asyncio.sleep(delay_between_downloads)
        return result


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
    delay_between_downloads: float = 1.0,
) -> None:
    """
    Следит за файлом и обрабатывает новые записи.

    Args:
        json_path: Путь к JSON файлу
        submissions_dir: Директория для сохранения файлов
        poll_interval: Интервал опроса в секундах
        max_concurrent: Максимальное количество одновременных загрузок
        final_wait: Время ожидания после флага завершения (секунды)
        delay_between_downloads: Задержка между загрузками в секундах
    """
    submissions_dir_path = Path(submissions_dir)
    submissions_dir_path.mkdir(parents=True, exist_ok=True)

    processed_urls = set()
    complete = False

    logger.info(f"Загрузчик запущен, отслеживание: {json_path}")
    logger.info(f"Интервал опроса: {poll_interval} сек")
    logger.info(f"Финальное ожидание: {final_wait} сек")
    logger.info(f"Задержка между загрузками: {delay_between_downloads} сек")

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
                submission: dict,
                session: aiohttp.ClientSession,
                sem: asyncio.Semaphore,
                delay: float,
            ) -> tuple[bool, Optional[str]]:
                async with sem:
                    result = await process_submission(
                        submission, submissions_dir_path, session
                    )
                    await asyncio.sleep(delay)
                    return result

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            async with aiohttp.ClientSession(headers=headers) as session:
                tasks = [
                    process_with_semaphore(
                        entry, session, semaphore, delay_between_downloads
                    )
                    for entry in new_entries
                ]
                results = await asyncio.gather(*tasks)

                successful = sum(1 for r, _ in results if r)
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
                    delay: float,
                ) -> tuple[bool, Optional[str]]:
                    async with sem:
                        result = await process_submission(
                            submission, submissions_dir_path, session
                        )
                        await asyncio.sleep(delay)
                        return result

                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
                async with aiohttp.ClientSession(headers=headers) as session:
                    tasks = [
                        process_with_semaphore(
                            entry, session, semaphore, delay_between_downloads
                        )
                        for entry in new_entries
                    ]
                    results = await asyncio.gather(*tasks)

                    successful = sum(1 for r, _ in results if r)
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
    delay_between_downloads: float = 1.0,
):
    """
    Синхронная обёртка для запуска из main().

    Args:
        json_path: Путь к JSON файлу со сдачами
        submissions_dir: Директория для сохранения файлов
        watch: Режим отслеживания файла
        delay_between_downloads: Задержка между загрузками в секундах
    """
    if watch:
        asyncio.run(
            watch_and_process(
                json_path,
                submissions_dir,
                delay_between_downloads=delay_between_downloads,
            )
        )
    else:
        asyncio.run(
            process_all_submissions(
                json_path,
                submissions_dir,
                delay_between_downloads=delay_between_downloads,
            )
        )


if __name__ == "__main__":
    main()
