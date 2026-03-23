# Homework Checker

Система для проверки домашних заданий студентов.

## Установка

```bash
pip install -r requirements.txt
playwright install chromium
```

## Структура проекта

```
hwchecker/
├── main.py                 # Главный скрипт - интерфейс для запуска всех процессов
├── requirements.txt        # Зависимости проекта
├── results.json            # Результаты проверки (автогенерируется)
├── src/
│   ├── config.py          # Настройки логирования и кодировки
│   ├── constants.py       # Шаблоны промптов и HTML
│   ├── utils.py          # Утилиты для обработки заданий
│   ├── llm.py            # Интеграция с LLM (Z.AI)
│   ├── clean.py          # Очистка директорий
│   ├── downloader.py     # Загрузка файлов и GitHub репозиториев
│   ├── generate_html.py  # Генерация HTML страниц с оценками
│   └── browser/          # Модуль для работы с браузером
│       ├── constants.py   # Таймауты и селекторы
│       ├── config.py     # Загрузка конфигурации
│       ├── navigation.py # Навигация по страницам
│       ├── extraction.py # Извлечение данных
│       ├── processing.py # Обработка домашних заданий
│       └── session.py    # Управление сессией браузера
├── homeworks/            # Папка с условиями заданий (.md файлы)
├── submissions/          # Папка с работами студентов
└── result/               # Папка с результатами проверки
```

## Настройка

1. Скопировать `.env.example` в `.env`
2. Заполнить учетные данные LMS:
   - `LMS_URL` - URL системы
   - `LMS_USERNAME` - Имя пользователя
   - `LMS_PASSWORD` - Пароль
   - `MY_GITHUB` - Ваш GitHub username (для фильтрации)
   - `Z_AI_API_KEY` - API ключ Z.AI для проверки заданий
   - `HEADLESS=false` - Запуск браузера в видимом режиме
   - `AUTO_DOWNLOAD=false` - Автоматическая загрузка файлов

## Использование

### Интерактивное меню
```bash
python main.py
```

### Режимы запуска

```bash
# Запуск браузера для сбора сдач студентов
python main.py browser

# Загрузка сдач (файлы и GitHub репозитории)
python main.py download

# Обработка заданий (генерация промптов)
python main.py process

# Полный цикл (браузер + загрузка)
python main.py collect
```

### Параметры

```bash
python main.py download --json submissions.json --submissions-dir submissions
```

## Порядок работы

### Вариант 1: Генерация промптов (без LLM)

1. Сохранить текст условия домашнего задания в `.md` файл в папке `homeworks` (например, `1.md`)
2. Запустить браузер для сбора сдач: `python main.py browser`
3. Запустить загрузку: `python main.py download`
4. Запустить генерацию промптов: `python main.py` → выбрать 3
5. Промпты сохранятся в папку `prompts/<student_name>/`

### Вариант 2: Проверка через LLM

1-4.同上
5. Запустить проверку через LLM: `python main.py` → выбрать 5
6. Результаты сохранятся в файл `results.json`

### Генерация HTML

```bash
python -m src.generate_html
```

## Очистка

```bash
python -m src.clean
```

Очищает папки `submissions`, `result`, `prompts`.
