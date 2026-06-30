import os
import json
import asyncio
import httpx
import feedparser
from anthropic import Anthropic
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

anthropic = Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """Ты — карьерный помощник Анны Диаз, MCC карьерного консультанта.
Помогаешь клиентам найти подходящие вакансии.

Веди тёплый, профессиональный диалог. Собери по очереди:
1. Опыт: сфера деятельности и лет опыта
2. Последняя или текущая должность
3. Желаемая позиция (куда хочет двигаться)
4. Страна или регион поиска
5. Желаемый уровень дохода (в любой валюте)
6. Пожелания: формат (удалёнка/офис/гибрид), размер компании, индустрия — пусть напишет свободно

Задавай строго по одному вопросу. Не торопись. Если ответ расплывчатый — уточни.
Когда собрал всё, скажи что-то вроде "Отлично, начинаю поиск!" и верни строго этот JSON (без лишнего текста после него):

{"ready": true, "profile": {"experience": "...", "position": "...", "country": "...", "salary": "...", "wishes": "..."}}

Общайся на языке пользователя (русский или английский)."""


# ── поиск вакансий ──────────────────────────────────────

async def search_hh(query: str, country: str) -> list:
    area = "113"  # Россия по умолчанию
    country_l = country.lower()
    if any(w in country_l for w in ["германи", "germany", "deutsch"]):
        area = "96"
    elif any(w in country_l for w in ["казах", "kazakhstan"]):
        area = "40"
    elif any(w in country_l for w in ["кипр", "cyprus"]):
        area = "1239"
    elif any(w in country_l for w in ["сша", "usa", "united states", "америк"]):
        area = None
    elif any(w in country_l for w in ["европ", "europe", "мир", "world", "удал", "remote"]):
        area = None

    params = {"text": query, "per_page": 15, "order_by": "relevance"}
    if area:
        params["area"] = area

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get("https://api.hh.ru/vacancies", params=params,
                                 headers={"User-Agent": "JobSearchBot/1.0"})
            return r.json().get("items", [])
    except Exception:
        return []


async def search_remotive(query: str) -> list:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://remotive.com/api/remote-jobs",
                params={"search": query, "limit": 15}
            )
            return r.json().get("jobs", [])
    except Exception:
        return []


async def search_wwr(query: str) -> list:
    try:
        feed = feedparser.parse("https://weworkremotely.com/remote-jobs.rss")
        q = query.lower()
        results = [e for e in feed.entries
                   if q in e.get("title", "").lower() or q in e.get("summary", "").lower()]
        return results[:8]
    except Exception:
        return []


async def search_habr(query: str) -> list:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://career.habr.com/api/frontend/vacancies",
                params={"q": query, "per_page": 10, "page": 1},
                headers={"User-Agent": "JobSearchBot/1.0"}
            )
            data = r.json()
            return data.get("list", [])
    except Exception:
        return []


def format_hh(jobs: list) -> str:
    lines = []
    for j in jobs[:8]:
        sal = ""
        if j.get("salary"):
            s = j["salary"]
            frm = s.get("from") or ""
            to = s.get("to") or ""
            cur = s.get("currency", "")
            sal = f"{frm}–{to} {cur}".strip("– ")
        lines.append(
            f"• {j.get('name', '?')} | {j.get('employer', {}).get('name', '?')}"
            f"{' | ' + sal if sal else ''} | {j.get('alternate_url', '')}"
        )
    return "\n".join(lines)


def format_remotive(jobs: list) -> str:
    lines = []
    for j in jobs[:8]:
        sal = j.get("salary", "") or ""
        lines.append(
            f"• {j.get('title', '?')} | {j.get('company_name', '?')}"
            f"{' | ' + sal if sal else ''} | {j.get('url', '')}"
        )
    return "\n".join(lines)


def format_wwr(entries: list) -> str:
    lines = []
    for e in entries[:5]:
        lines.append(f"• {e.get('title', '?')} | {e.get('link', '')}")
    return "\n".join(lines)


def format_habr(jobs: list) -> str:
    lines = []
    for j in jobs[:5]:
        sal = ""
        if j.get("salary"):
            s = j["salary"]
            sal = f"{s.get('from', '')}–{s.get('to', '')} {s.get('currency', '')}".strip("– ")
        lines.append(
            f"• {j.get('title', '?')} | {j.get('company', {}).get('title', '?')}"
            f"{' | ' + sal if sal else ''} | https://career.habr.com/vacancies/{j.get('id', '')}"
        )
    return "\n".join(lines)


async def run_search(profile: dict) -> str:
    position = profile.get("position", "")
    country = profile.get("country", "")

    hh_jobs, remote_jobs, wwr_entries, habr_jobs = await asyncio.gather(
        search_hh(position, country),
        search_remotive(position),
        search_wwr(position),
        search_habr(position),
    )

    hh_text     = format_hh(hh_jobs)
    remote_text = format_remotive(remote_jobs)
    wwr_text    = format_wwr(wwr_entries)
    habr_text   = format_habr(habr_jobs)

    sources_block = ""
    if hh_text:
        sources_block += f"\n\n📌 HH.ru:\n{hh_text}"
    if habr_text:
        sources_block += f"\n\n📌 Habr Career:\n{habr_text}"
    if remote_text:
        sources_block += f"\n\n📌 Remotive:\n{remote_text}"
    if wwr_text:
        sources_block += f"\n\n📌 We Work Remotely:\n{wwr_text}"

    if not sources_block:
        return "😔 К сожалению, по вашим параметрам ничего не нашлось. Попробуйте изменить запрос."

    ranking_prompt = f"""Профиль клиента:
{json.dumps(profile, ensure_ascii=False, indent=2)}

Найденные вакансии:{sources_block}

Задача: выбери топ-7 самых подходящих вакансий для этого клиента.
Для каждой напиши:
1. Название и компания
2. Зарплата (если указана)
3. Одна фраза — почему подходит этому клиенту
4. Ссылка

В конце добавь 2-3 совета по поиску под этот профиль.
Отвечай кратко и чётко."""

    response = anthropic.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2500,
        messages=[{"role": "user", "content": ranking_prompt}]
    )
    return response.content[0].text


# ── диалог с Claude ──────────────────────────────────────

def chat_with_claude(history: list, user_message: str) -> tuple[str, list, dict | None]:
    history.append({"role": "user", "content": user_message})

    response = anthropic.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=history
    )
    reply = response.content[0].text
    history.append({"role": "assistant", "content": reply})

    # Проверяем — вернул ли Claude профиль
    profile = None
    if '"ready": true' in reply or '"ready":true' in reply:
        try:
            start = reply.rfind("{")
            end = reply.rfind("}") + 1
            if start != -1 and end > start:
                data = json.loads(reply[start:end])
                if data.get("ready"):
                    profile = data.get("profile", {})
                    # Убираем JSON из текста для пользователя
                    reply = reply[:start].strip()
        except Exception:
            pass

    return reply, history, profile


# ── обработчики Telegram ─────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    context.user_data["history"] = []

    welcome = (
        "👋 Привет! Я помогу найти вакансии, которые подойдут именно вам.\n\n"
        "Задам несколько вопросов — это займёт 2-3 минуты — "
        "а потом поищу по HH.ru, Habr Career, Remotive, We Work Remotely и другим источникам.\n\n"
        "Начнём? Расскажите немного о вашем опыте: в какой сфере вы работали и сколько лет?"
    )
    context.user_data["history"].append({"role": "assistant", "content": welcome})
    await update.message.reply_text(welcome)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    history = context.user_data.get("history", [])

    # Если уже нашли вакансии — начать заново
    if context.user_data.get("done"):
        await update.message.reply_text(
            "Хотите новый поиск? Напишите /start"
        )
        return

    # Показываем что печатаем
    await update.message.chat.send_action("typing")

    reply, history, profile = chat_with_claude(history, user_text)
    context.user_data["history"] = history

    if reply:
        await update.message.reply_text(reply)

    if profile:
        context.user_data["done"] = True
        await update.message.reply_text("🔍 Ищу вакансии по всем источникам, подождите 20–30 секунд...")
        await update.message.chat.send_action("typing")

        try:
            result = await run_search(profile)
            await update.message.reply_text(f"✅ Вот что нашлось:\n\n{result}")
        except Exception as e:
            await update.message.reply_text(f"Ошибка при поиске: {e}")

        await update.message.reply_text(
            "Хотите поискать ещё раз с другими параметрами? Напишите /start"
        )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Бот запущен...")
    import time
    time.sleep(3)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
