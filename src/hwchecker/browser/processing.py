"""
processing.py - Функции обработки домашних заданий.

Содержит:
- Получение домашних заданий со статусом new
- Сбор URL-ов домашних заданий
- Обработка домашних заданий и извлечение данных
- Запись результатов в JSON файл
"""

import hashlib
import json
import time
from pathlib import Path
from .constants import (
    SELECTOR_HOMEWORK_LIST,
    SELECTOR_HOMEWORK_CARD,
    SELECTOR_STATUS_NEW,
    HOMEWORK_WAIT_SECONDS,
    NETWORKIDLE_TIMEOUT_MS,
)
from .navigation import wait_for_sidebar
from .extraction import (
    extract_student_name,
    extract_student_submission,
    extract_homework_number_from_card,
    extract_homework_assignment_link,
)
from hwchecker.utils import transliterate_name
from hwchecker.config import get_logger

logger = get_logger(__name__)


def get_homeworks_with_status_new(
    page,
    homework_list_selector=None,
    homework_card_selector=None,
    status_new_selector=None,
):
    """
    Получает список карточек домашних заданий со статусом new.

    Args:
        page: Объект страницы Playwright
        homework_list_selector: Селектор списка домашних заданий
        homework_card_selector: Селектор карточки домашнего задания
        status_new_selector: Селектор статуса new

    Returns:
        list: Список локаторов карточек домашних заданий со статусом new
    """
    if homework_list_selector is None:
        homework_list_selector = SELECTOR_HOMEWORK_LIST
    if homework_card_selector is None:
        homework_card_selector = SELECTOR_HOMEWORK_CARD
    if status_new_selector is None:
        status_new_selector = SELECTOR_STATUS_NEW

    homework_list = page.locator(homework_list_selector)
    homework_cards = homework_list.locator(homework_card_selector).all()

    homeworks_with_new = []
    for card in homework_cards:
        status_element = card.locator(status_new_selector)
        if status_element.count() > 0:
            homeworks_with_new.append(card)

    return homeworks_with_new


def collect_homework_urls(
    page, student_urls, wait_sidebar_func=None, get_homeworks_func=None
):
    """
    Собирает URL-ы всех домашних заданий со статусом new со всех страниц студентов.

    Args:
        page: Объект страницы Playwright
        student_urls: Список URL-ов страниц студентов
        wait_sidebar_func: Функция для ожидания sidebar
        get_homeworks_func: Функция для получения домашних заданий со статусом new

    Returns:
        list: Список URL-ов домашних заданий со статусом new
    """
    if wait_sidebar_func is None:
        wait_sidebar_func = wait_for_sidebar
    if get_homeworks_func is None:
        get_homeworks_func = get_homeworks_with_status_new

    homework_urls = []

    for student_url in student_urls:
        page.goto(student_url)
        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle on {student_url}: {e}")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Failed to wait for sidebar on {student_url}: {error}")
            continue

        homework_cards = get_homeworks_func(page)
        logger.info(
            f"Found {len(homework_cards)} homeworks with 'new' status on {student_url}"
        )

        for card in homework_cards:
            hw_number = extract_homework_number_from_card(card)
            card.click()
            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(
                    f"Timeout waiting for networkidle after clicking homework: {e}"
                )

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after clicking homework: {error}"
                )
                continue

            homework_url = page.url
            homework_urls.append({"url": homework_url, "hw_number": hw_number})
            logger.info(f"Collected homework URL: {homework_url} (hw_number={hw_number})")

            page.goto(student_url)
            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except Exception as e:
                logger.error(
                    f"Timeout waiting for networkidle after returning to student page: {e}"
                )

            success, error = wait_sidebar_func(page)
            if not success:
                logger.error(
                    f"Failed to wait for sidebar after returning to student page: {error}"
                )
                continue

    return homework_urls


def fetch_notion_content(page, url, timeout_ms=30000):
    """
    Открывает Notion-страницу через Playwright и возвращает текстовое содержимое.

    Args:
        page: Объект страницы Playwright
        url: URL Notion-страницы
        timeout_ms: Таймаут ожидания загрузки

    Returns:
        str or None: Текст страницы или None при ошибке
    """
    try:
        page.goto(url)
        try:
            page.wait_for_load_state("networkidle", timeout=timeout_ms)
        except Exception:
            pass

        content_el = page.locator(".notion-page-content")
        if content_el.count() > 0:
            try:
                content_el.first.wait_for(timeout=timeout_ms)
            except Exception:
                pass
            return page.evaluate("""() => {
                // --- inline text (skips nested notion blocks, no double-wrap) ---
                function inlineText(el) {
                    let result = '';
                    for (const node of el.childNodes) {
                        if (node.nodeType === Node.TEXT_NODE) {
                            result += node.textContent;
                        } else if (node.nodeType === Node.ELEMENT_NODE) {
                            const cls = node.className || '';
                            // skip nested notion blocks — handled by convertBlock
                            if (cls.match(/notion-\\w+-block/)) continue;
                            const tag = node.tagName.toLowerCase();
                            const style = node.getAttribute('style') || '';
                            // code: use innerText directly to avoid double-wrap
                            if (tag === 'code' || cls.includes('notion-inline-code') ||
                                (style.includes('font-family') && style.includes('mono'))) {
                                const raw = node.innerText;
                                if (raw) result += '`' + raw + '`';
                            } else if (style.match(/font-weight:\\s*[67]00/) || tag === 'strong' || tag === 'b') {
                                const inner = inlineText(node);
                                if (inner) result += '**' + inner + '**';
                            } else if (style.match(/font-style:\\s*italic/) || tag === 'em' || tag === 'i') {
                                const inner = inlineText(node);
                                if (inner) result += '_' + inner + '_';
                            } else {
                                result += inlineText(node);
                            }
                        }
                    }
                    return result;
                }

                // find direct logical child notion-blocks (stops recursing when block found)
                function directNotionChildren(el) {
                    const result = [];
                    function walk(node) {
                        for (const child of node.children) {
                            const cls = child.className || '';
                            if (cls.match(/notion-\\w+-block/)) {
                                result.push(child);
                            } else {
                                walk(child);
                            }
                        }
                    }
                    walk(el);
                    return result;
                }

                // convert a single block; counter = {n} shared object for numbered siblings
                function convertBlock(el, depth, counter) {
                    const cls = el.className || '';
                    depth = depth || 0;
                    const indent = '    '.repeat(depth);

                    if (cls.includes('notion-code-block')) {
                        const codeEl = el.querySelector('[spellcheck="false"]') || el.querySelector('pre');
                        const code = codeEl ? codeEl.innerText : el.innerText;
                        let lang = '';
                        for (const div of el.querySelectorAll('div')) {
                            const t = div.innerText.trim();
                            if (t && t.length < 20 && !t.includes('\\n') && div !== codeEl) {
                                lang = t.toLowerCase(); break;
                            }
                        }
                        return '```' + lang + '\\n' + code.replace(/\\n$/, '') + '\\n```';
                    }

                    if (cls.includes('notion-header-block'))           return '# ' + inlineText(el);
                    if (cls.includes('notion-sub_header-block'))        return '## ' + inlineText(el);
                    if (cls.includes('notion-sub_sub_header-block'))    return '### ' + inlineText(el);
                    if (cls.includes('notion-quote-block'))             return '> ' + inlineText(el);
                    if (cls.includes('notion-callout-block'))           return '> ' + inlineText(el);
                    if (cls.includes('notion-divider-block'))           return '---';

                    if (cls.includes('notion-bulleted_list-block')) {
                        const text = inlineText(el);
                        let out = indent + '- ' + text;
                        const nested = directNotionChildren(el);
                        let nestedNumCounter = null;
                        for (const child of nested) {
                            const cc = child.className || '';
                            if (cc.includes('notion-numbered_list-block')) {
                                if (!nestedNumCounter) nestedNumCounter = {n: 0};
                                out += '\\n' + convertBlock(child, depth + 1, nestedNumCounter);
                            } else if (cc.includes('notion-bulleted_list-block')) {
                                nestedNumCounter = null;
                                out += '\\n' + convertBlock(child, depth + 1, null);
                            }
                        }
                        return out;
                    }

                    if (cls.includes('notion-numbered_list-block')) {
                        if (!counter) counter = {n: 0};
                        counter.n++;
                        const text = inlineText(el);
                        let out = indent + counter.n + '. ' + text;
                        const nested = directNotionChildren(el);
                        let nestedNumCounter = null;
                        for (const child of nested) {
                            const cc = child.className || '';
                            if (cc.includes('notion-numbered_list-block')) {
                                if (!nestedNumCounter) nestedNumCounter = {n: 0};
                                out += '\\n' + convertBlock(child, depth + 1, nestedNumCounter);
                            } else if (cc.includes('notion-bulleted_list-block')) {
                                nestedNumCounter = null;
                                out += '\\n' + convertBlock(child, depth + 1, null);
                            }
                        }
                        return out;
                    }

                    if (cls.includes('notion-to_do-block')) {
                        const checked = el.querySelector('[type="checkbox"]');
                        const box = (checked && checked.checked) ? '- [x] ' : '- [ ] ';
                        return indent + box + inlineText(el);
                    }

                    const text = inlineText(el).trim();
                    return text || null;
                }

                // --- title ---
                const titleEl = document.querySelector('.notion-page-title-text, .notion-title');
                const title = titleEl ? ('# ' + titleEl.innerText.trim()) : '';

                const content = document.querySelector('.notion-page-content');
                if (!content) return title;

                // group consecutive list items with \\n, separate other blocks with \\n\\n
                const parts = title ? [title] : [];
                let listBuf = [];
                let numCounter = null;

                function flushList() {
                    if (listBuf.length) { parts.push(listBuf.join('\\n')); listBuf = []; }
                }

                for (const child of content.children) {
                    const cls = child.className || '';
                    const isNum  = cls.includes('notion-numbered_list-block');
                    const isBul  = cls.includes('notion-bulleted_list-block');
                    const isList = isNum || isBul;

                    if (!isList) { flushList(); numCounter = null; }
                    if (isNum && !numCounter) numCounter = {n: 0};
                    if (!isNum) numCounter = null;

                    const md = convertBlock(child, 0, isNum ? numCounter : null);
                    if (md != null) {
                        if (isList) listBuf.push(md);
                        else parts.push(md);
                    }
                }
                flushList();
                return parts.join('\\n\\n');
            }""")

        return page.locator("body").inner_text()
    except Exception as e:
        logger.error(f"Ошибка при скачивании Notion-страницы {url}: {e}")
        return None


def _load_hw_hashes(homeworks_dir="homeworks"):
    """Загружает хеши описаний заданий из homeworks/.hashes.json."""
    hash_file = Path(homeworks_dir) / ".hashes.json"
    if hash_file.exists():
        try:
            with open(hash_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_hw_hash(hw_number, content_hash, homeworks_dir="homeworks"):
    """Сохраняет хеш описания задания в homeworks/.hashes.json."""
    hash_file = Path(homeworks_dir) / ".hashes.json"
    hashes = _load_hw_hashes(homeworks_dir)
    hashes[str(hw_number)] = content_hash
    with open(hash_file, "w", encoding="utf-8") as f:
        json.dump(hashes, f, ensure_ascii=False, indent=2)


def process_homeworks_sequentially(
    page,
    homework_urls,
    my_github,
    wait_sidebar_func=None,
    wait_seconds=None,
    extract_name_func=None,
    extract_submission_func=None,
    output_file="submissions.json",
    submissions_dir="submissions",
    auto_download=False,
    fetch_notion=True,
):
    """
    Обрабатывает домашние задания последовательно и извлекает данные о сдаче.

    Args:
        page: Объект страницы Playwright
        homework_urls: Список URL-ов домашних заданий
        my_github: Имя пользователя GitHub для фильтрации
        wait_sidebar_func: Функция для ожидания sidebar
        wait_seconds: Количество секунд ожидания на каждой странице домашнего задания
        extract_name_func: Функция для извлечения имени студента
        extract_submission_func: Функция для извлечения сдачи
        output_file: Имя файла для сохранения результатов
        submissions_dir: Директория для сохранения файлов
        auto_download: Если True, сразу скачивает файлы (для избежания истечения ссылок)
        fetch_notion: Если False, пропускает загрузку заданий с Notion

    Returns:
        list: Список словарей с данными о сдачах домашних заданий
    """
    if wait_sidebar_func is None:
        wait_sidebar_func = wait_for_sidebar
    if wait_seconds is None:
        wait_seconds = HOMEWORK_WAIT_SECONDS
    if extract_name_func is None:
        extract_name_func = extract_student_name
    if extract_submission_func is None:
        extract_submission_func = extract_student_submission

    output_path = Path(output_file)
    if output_path.exists():
        output_path.unlink()

    submissions = []
    submissions_dir_path = Path(submissions_dir)
    notion_urls_to_fetch = {}  # hw_number -> notion_url (unique)

    for item in homework_urls:
        if isinstance(item, dict):
            url = item["url"]
            hw_number = item.get("hw_number")
        else:
            url = item
            hw_number = None

        page.goto(url)
        try:
            page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
        except Exception as e:
            logger.error(f"Timeout waiting for networkidle on {url}: {e}")

        success, error = wait_sidebar_func(page)
        if not success:
            logger.error(f"Ошибка при ожидании sidebar на странице {url}: {error}")
            continue

        time.sleep(wait_seconds)
        logger.info(f"Посещено: {url}")

        student_name = extract_name_func(page)
        student_folder_name = transliterate_name(student_name) if student_name else None
        submission = extract_submission_func(page, my_github)
        homework_assignment_url = extract_homework_assignment_link(page)

        if homework_assignment_url and hw_number is not None:
            notion_urls_to_fetch[hw_number] = homework_assignment_url

        result = {
            "homework_url": url,
            "student_name": student_name,
            "student_folder_name": student_folder_name,
            "submission_type": submission["type"],
            "submission_url": submission["url"],
            "homework_assignment_url": homework_assignment_url,
            "hw_number": hw_number,
        }

        submissions.append(result)
        append_to_json_file(output_file, result)

        if (
            auto_download
            and submission["type"] == "file"
            and submission["url"]
            and student_name
        ):
            import asyncio
            from hwchecker.downloader import download_file, extract_filename_from_url

            filename = extract_filename_from_url(submission["url"])
            student_dir = submissions_dir_path / student_folder_name
            student_dir.mkdir(parents=True, exist_ok=True)
            dest_path = student_dir / filename
            logger.info(f"Скачивание файла: {filename} для {student_name} (папка: {student_folder_name})")

            async def _download():
                return await download_file(submission["url"], dest_path)

            success = asyncio.run(_download())
            if success:
                logger.info(f"Файл скачан: {dest_path}")
            else:
                logger.error(f"Не удалось скачать файл: {submission['url'][:60]}...")

        logger.info(
            f"Студент: {student_name}, Тип: {submission['type']} - {submission['url']}"
        )

    append_to_json_file(output_file, {"_complete": True})

    logger.info(f"Сохранено {len(submissions)} сдач в {output_file}")

    if fetch_notion and notion_urls_to_fetch:
        logger.info(f"Загружаем содержание {len(notion_urls_to_fetch)} ДЗ с Notion...")
        for hw_number, notion_url in notion_urls_to_fetch.items():
            content = fetch_notion_content(page, notion_url)
            if content:
                content_hash = hashlib.sha256(content.encode()).hexdigest()
                hashes = _load_hw_hashes("homeworks")
                if hashes.get(str(hw_number)) != content_hash:
                    hw_file = Path("homeworks") / f"{hw_number}.md"
                    hw_file.write_text(content, encoding="utf-8")
                    _save_hw_hash(hw_number, content_hash, "homeworks")
                    logger.info(f"ДЗ {hw_number} сохранено/обновлено в {hw_file}")
                else:
                    logger.info(f"ДЗ {hw_number} не изменилось, пропускаем")

    return submissions


def append_to_json_file(filepath, entry):
    """
    Атомарно добавляет запись в JSON-файл.

    Args:
        filepath: Путь к JSON файлу
        entry: Запись для добавления
    """
    filepath = Path(filepath)

    entries = []
    if filepath.exists():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                entries = json.load(f)
        except json.JSONDecodeError:
            entries = []

    entries.append(entry)

    temp_path = filepath.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

    temp_path.replace(filepath)
