# Project: hwchecker

Homework checking system - scrapes LMS submissions, downloads student code, evaluates via LLM, generates feedback.

## Entry Points
- `main.py` - CLI tool (interactive menu or mode arg)
- `bot.py` - Telegram bot

## Key Dependencies
- Playwright (Chromium) - browser automation for LMS scraping
- OpenAI client (z.ai API) - LLM evaluation
- aiogram - Telegram bot

## Config
- `.env` file (see `.env.example`)

## Docker
- `docker compose up bot` - run Telegram bot
- `docker compose run cli --mode <mode>` - run CLI

## Code Style
- Follow SOLID principles and clean architecture whenever possible and appropriate
- Inform user about decisions on architecture and code structure
- No comments unless requested
- Russian language for user-facing text/prompts

## Lint/Typecheck
- (add commands here if configured)
