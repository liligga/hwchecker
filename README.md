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
├── src/
│   ├── config.py          # Настройки логирования и кодировки
│   ├── constants.py       # Шаблоны промптов и HTML
│   ├── utils.py          # Утилиты для обработки заданий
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
└── homeworks/            # Папка с условиями заданий (.md файлы)
```

## Настройка

1. Скопировать `.env.example` в `.env`
2. Заполнить учетные данные LMS:
   - `LMS_URL` - URL системы
   - `LMS_USERNAME` - Имя пользователя
   - `LMS_PASSWORD` - Пароль
   - `MY_GITHUB` - Ваш GitHub username (для фильтрации)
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

1. Сохранить текст условия домашнего задания в `.md` файл в папке `homeworks` по номеру задания (например, `1.md`)
2. Запустить браузер для сбора сдач: `python main.py browser`
3. Дождаться сбора всех сдач (браузер закроется автоматически)
4. Запустить загрузку: `python main.py download`
5. Запустить обработку заданий: `python main.py process`
6. Результаты будут в папке `prompts`
7. Использовать ИИ для оценки каждого промпта
8. Результаты сохранятся в папку `result`
9. Сгенерировать HTML: `python -m src.generate_html`

## Очистка

```bash
python -m src.clean
```

Очищает папки `submissions`, `result`, `prompts`.
