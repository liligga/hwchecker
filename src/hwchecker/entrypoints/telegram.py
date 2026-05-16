import asyncio
import io
import os
from contextlib import redirect_stdout
from pathlib import Path

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import BaseFilter, Command
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv


class AdminFilter(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        admin_id = os.getenv("TELEGRAM_ADMIN_ID", "0")
        return str(event.from_user.id) == admin_id


router = Router()
router.message.filter(AdminFilter())
router.callback_query.filter(AdminFilter())


def _capture(fn, *args, **kwargs) -> str:
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn(*args, **kwargs)
    return buf.getvalue()


async def _run(fn, *args, **kwargs):
    return await asyncio.to_thread(fn, *args, **kwargs)


def _student_dirs(base: str) -> list[str]:
    p = Path(base)
    if not p.exists():
        return []
    return sorted(d.name for d in p.iterdir() if d.is_dir())


def _make_keyboard(prefix: str, students: list[str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=s, callback_data=f"{prefix}:{s}")] for s in students]
    )


async def _send_chunks(message: Message, text: str):
    for i in range(0, len(text), 4096):
        await message.answer(text[i : i + 4096])


HELP = (
    "Homework Checker Bot\n\n"
    "Сбор:\n"
    "/collect — браузер + загрузка\n"
    "/download — только загрузка\n\n"
    "Обработка:\n"
    "/prompts — генерация промптов\n"
    "/evaluate — все ДЗ\n"
    "/evaluate 3 — ДЗ №3\n"
    "/report — HTML отчёт\n"
    "/run — полный цикл\n\n"
    "Просмотр:\n"
    "/files [Фамилия_Имя] — файлы студента\n"
    "/prompt [Фамилия_Имя] — промпты студента\n\n"
    "/stats — статистика"
)


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(HELP)


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    from hwchecker.application.services import count_stats

    await message.answer("Считаю...")
    text = await _run(lambda: _capture(count_stats))
    await message.answer(text.strip() or "Нет данных")


@router.message(Command("collect"))
async def cmd_collect(message: Message):
    from hwchecker.application.services import run_browser, run_downloader

    await message.answer("Запускаю браузер...")
    try:
        await _run(run_browser)
        await message.answer("Браузер готов. Запускаю загрузчик...")
        await _run(run_downloader)
        await message.answer("Сбор завершён")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("download"))
async def cmd_download(message: Message):
    from hwchecker.application.services import run_downloader

    await message.answer("Загружаю файлы...")
    try:
        await _run(run_downloader)
        await message.answer("Загрузка завершена")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("prompts"))
async def cmd_prompts(message: Message):
    from hwchecker.application.services import generate_all_prompts

    await message.answer("Генерирую промпты...")
    try:
        await _run(generate_all_prompts)
        await message.answer("Промпты созданы")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("evaluate"))
async def cmd_evaluate(message: Message):
    from hwchecker.application.services import process_assignments

    parts = message.text.split()
    hw_num = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
    label = f"ДЗ №{hw_num}" if hw_num else "все ДЗ"
    await message.answer(f"Оцениваю {label}...")
    try:
        await _run(process_assignments, assignment_number=hw_num)
        await message.answer(f"Оценка {label} завершена")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("report"))
async def cmd_report(message: Message):
    from hwchecker.application.services import generate_report

    await message.answer("Генерирую HTML отчёт...")
    try:
        await _run(generate_report)
        await message.answer("Отчёт готов: evaluations.html")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("run"))
async def cmd_run(message: Message):
    from hwchecker.application.services import generate_all_prompts, process_assignments, run_browser, run_downloader
    from hwchecker.application.services import generate_report

    await message.answer("Полный цикл запущен...")
    steps = [
        ("1/5 Браузер...", run_browser, {}),
        ("2/5 Загрузка...", run_downloader, {}),
        ("3/5 Промпты...", generate_all_prompts, {}),
        ("4/5 Оценка LLM...", process_assignments, {}),
        ("5/5 HTML отчёт...", generate_report, {}),
    ]
    try:
        for label, fn, kwargs in steps:
            await message.answer(label)
            await _run(fn, **kwargs)
        await message.answer("Полный цикл завершён")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")


@router.message(Command("files"))
async def cmd_files(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) > 1:
        await _show_files(message, parts[1].strip())
    else:
        students = _student_dirs("submissions")
        if not students:
            await message.answer("Нет студентов в submissions/")
        else:
            await message.answer("Выберите студента:", reply_markup=_make_keyboard("files", students))


@router.callback_query(lambda c: c.data and c.data.startswith("files:"))
async def cb_files(callback: CallbackQuery):
    await callback.answer()
    await _show_files(callback.message, callback.data.split(":", 1)[1])


async def _show_files(message: Message, student: str):
    path = Path("submissions") / student
    if not path.exists():
        await message.answer(f"Студент не найден: {student}")
        return
    items = sorted(path.iterdir())
    if not items:
        await message.answer(f"У {student} нет файлов")
        return
    lines = [student]
    for item in items:
        icon = "📁" if item.is_dir() else "📄"
        lines.append(f"{icon} {item.name}")
    await message.answer("\n".join(lines))


@router.message(Command("prompt"))
async def cmd_prompt(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) > 1:
        await _show_prompt(message, parts[1].strip())
    else:
        students = _student_dirs("prompts")
        if not students:
            await message.answer("Нет промптов в prompts/")
        else:
            await message.answer("Выберите студента:", reply_markup=_make_keyboard("prompt", students))


@router.callback_query(lambda c: c.data and c.data.startswith("prompt:"))
async def cb_prompt(callback: CallbackQuery):
    await callback.answer()
    await _show_prompt(callback.message, callback.data.split(":", 1)[1])


async def _show_prompt(message: Message, student: str):
    path = Path("prompts") / student
    if not path.exists():
        await message.answer(f"Промпты не найдены: {student}")
        return

    all_md = path / "all.md"
    target = all_md if all_md.exists() else None

    if not target:
        files = sorted(path.glob("*.md"))
        if not files:
            await message.answer(f"Нет .md файлов у {student}")
            return
        lines = [f"{student} — промпты:"] + [f"• {f.name}" for f in files]
        await message.answer("\n".join(lines))
        return

    text = target.read_text(encoding="utf-8")
    if len(text) <= 4096:
        await message.answer(text)
    else:
        await message.answer_document(
            BufferedInputFile(text.encode("utf-8"), filename=f"{student}_all.md"),
            caption=f"Промпты: {student}",
        )


async def run_bot():
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN не задан в .env")

    bot = Bot(token=token)
    dp = Dispatcher()
    dp.include_router(router)

    print("Бот запущен. Ctrl+C для остановки.")
    await dp.start_polling(bot)
