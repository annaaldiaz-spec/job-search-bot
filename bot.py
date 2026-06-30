import os
import json
import asyncio
import httpx
import feedparser
from anthropic import Anthropic
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

anthropic = Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """Ð¢Ñ‹ â€” ÐºÐ°Ñ€ÑŒÐµÑ€Ð½Ñ‹Ð¹ Ð¿Ð¾Ð¼Ð¾Ñ‰Ð½Ð¸Ðº ÐÐ½Ð½Ñ‹ Ð”Ð¸Ð°Ð·, MCC ÐºÐ°Ñ€ÑŒÐµÑ€Ð½Ð¾Ð³Ð¾ ÐºÐ¾Ð½ÑÑƒÐ»ÑŒÑ‚Ð°Ð½Ñ‚Ð°.
ÐŸÐ¾Ð¼Ð¾Ð³Ð°ÐµÑˆÑŒ ÐºÐ»Ð¸ÐµÐ½Ñ‚Ð°Ð¼ Ð½Ð°Ð¹Ñ‚Ð¸ Ð¿Ð¾Ð´Ñ…Ð¾Ð´ÑÑ‰Ð¸Ðµ Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¸.

Ð’ÐµÐ´Ð¸ Ñ‚Ñ‘Ð¿Ð»Ñ‹Ð¹, Ð¿Ñ€Ð¾Ñ„ÐµÑÑÐ¸Ð¾Ð½Ð°Ð»ÑŒÐ½Ñ‹Ð¹ Ð´Ð¸Ð°Ð»Ð¾Ð³. Ð¡Ð¾Ð±ÐµÑ€Ð¸ Ð¿Ð¾ Ð¾Ñ‡ÐµÑ€ÐµÐ´Ð¸:
1. ÐžÐ¿Ñ‹Ñ‚: ÑÑ„ÐµÑ€Ð° Ð´ÐµÑÑ‚ÐµÐ»ÑŒÐ½Ð¾ÑÑ‚Ð¸ Ð¸ Ð»ÐµÑ‚ Ð¾Ð¿Ñ‹Ñ‚Ð°
2. ÐŸÐ¾ÑÐ»ÐµÐ´Ð½ÑÑ Ð¸Ð»Ð¸ Ñ‚ÐµÐºÑƒÑ‰Ð°Ñ Ð´Ð¾Ð»Ð¶Ð½Ð¾ÑÑ‚ÑŒ
3. Ð–ÐµÐ»Ð°ÐµÐ¼Ð°Ñ Ð¿Ð¾Ð·Ð¸Ñ†Ð¸Ñ (ÐºÑƒÐ´Ð° Ñ…Ð¾Ñ‡ÐµÑ‚ Ð´Ð²Ð¸Ð³Ð°Ñ‚ÑŒÑÑ)
4. Ð¡Ñ‚Ñ€Ð°Ð½Ð° Ð¸Ð»Ð¸ Ñ€ÐµÐ³Ð¸Ð¾Ð½ Ð¿Ð¾Ð¸ÑÐºÐ°
5. Ð–ÐµÐ»Ð°ÐµÐ¼Ñ‹Ð¹ ÑƒÑ€Ð¾Ð²ÐµÐ½ÑŒ Ð´Ð¾Ñ…Ð¾Ð´Ð° (Ð² Ð»ÑŽÐ±Ð¾Ð¹ Ð²Ð°Ð»ÑŽÑ‚Ðµ)
6. ÐŸÐ¾Ð¶ÐµÐ»Ð°Ð½Ð¸Ñ: Ñ„Ð¾Ñ€Ð¼Ð°Ñ‚ (ÑƒÐ´Ð°Ð»Ñ‘Ð½ÐºÐ°/Ð¾Ñ„Ð¸Ñ/Ð³Ð¸Ð±Ñ€Ð¸Ð´), Ñ€Ð°Ð·Ð¼ÐµÑ€ ÐºÐ¾Ð¼Ð¿Ð°Ð½Ð¸Ð¸, Ð¸Ð½Ð´ÑƒÑÑ‚Ñ€Ð¸Ñ â€” Ð¿ÑƒÑÑ‚ÑŒ Ð½Ð°Ð¿Ð¸ÑˆÐµÑ‚ ÑÐ²Ð¾Ð±Ð¾Ð´Ð½Ð¾

Ð—Ð°Ð´Ð°Ð²Ð°Ð¹ ÑÑ‚Ñ€Ð¾Ð³Ð¾ Ð¿Ð¾ Ð¾Ð´Ð½Ð¾Ð¼Ñƒ Ð²Ð¾Ð¿Ñ€Ð¾ÑÑƒ. ÐÐµ Ñ‚Ð¾Ñ€Ð¾Ð¿Ð¸ÑÑŒ. Ð•ÑÐ»Ð¸ Ð¾Ñ‚Ð²ÐµÑ‚ Ñ€Ð°ÑÐ¿Ð»Ñ‹Ð²Ñ‡Ð°Ñ‚Ñ‹Ð¹ â€” ÑƒÑ‚Ð¾Ñ‡Ð½Ð¸.
ÐšÐ¾Ð³Ð´Ð° ÑÐ¾Ð±Ñ€Ð°Ð» Ð²ÑÑ‘, ÑÐºÐ°Ð¶Ð¸ Ñ‡Ñ‚Ð¾-Ñ‚Ð¾ Ð²Ñ€Ð¾Ð´Ðµ "ÐžÑ‚Ð»Ð¸Ñ‡Ð½Ð¾, Ð½Ð°Ñ‡Ð¸Ð½Ð°ÑŽ Ð¿Ð¾Ð¸ÑÐº!" Ð¸ Ð²ÐµÑ€Ð½Ð¸ ÑÑ‚Ñ€Ð¾Ð³Ð¾ ÑÑ‚Ð¾Ñ‚ JSON (Ð±ÐµÐ· Ð»Ð¸ÑˆÐ½ÐµÐ³Ð¾ Ñ‚ÐµÐºÑÑ‚Ð° Ð¿Ð¾ÑÐ»Ðµ Ð½ÐµÐ³Ð¾):

{"ready": true, "profile": {"experience": "...", "position": "...", "country": "...", "salary": "...", "wishes": "..."}}

ÐžÐ±Ñ‰Ð°Ð¹ÑÑ Ð½Ð° ÑÐ·Ñ‹ÐºÐµ Ð¿Ð¾Ð»ÑŒÐ·Ð¾Ð²Ð°Ñ‚ÐµÐ»Ñ (Ñ€ÑƒÑÑÐºÐ¸Ð¹ Ð¸Ð»Ð¸ Ð°Ð½Ð³Ð»Ð¸Ð¹ÑÐºÐ¸Ð¹)."""


# â”€â”€ Ð¿Ð¾Ð¸ÑÐº Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¹ â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

async def search_hh(query: str, country: str) -> list:
    area = "113"
    country_l = country.lower()
    if any(w in country_l for w in ["Ð³ÐµÑ€Ð¼Ð°Ð½Ð¸", "germany"]):
        area = "96"
    elif any(w in country_l for w in ["ÐºÐ°Ð·Ð°Ñ…", "kazakhstan"]):
        area = "40"
    elif any(w in country_l for w in ["ÑÑˆÐ°", "usa", "united states"]):
        area = None
    elif any(w in country_l for w in ["ÐµÐ²Ñ€Ð¾Ð¿", "Ð¼Ð¸Ñ€", "world", "ÑƒÐ´Ð°Ð»", "remote", "international", "Ð¼ÐµÐ¶Ð´ÑƒÐ½Ð°Ñ€Ð¾Ð´"]):
        area = None

    params = {"text": query, "per_page": 15, "order_by": "relevance"}
    if area:
        params["area"] = area

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get("https://api.hh.ru/vacancies", params=params,
                                 headers={"User-Agent": "JobSearchBot/1.0"})
            return r.json().get("items", [])
    except Exception:
        return []


async def search_remotive(query: str) -> list:
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get(
                "https://remotive.com/api/remote-jobs",
                params={"search": query, "limit": 10}
            )
            return r.json().get("jobs", [])
    except Exception:
        return []


async def search_wwr(query: str) -> list:
    try:
        loop = asyncio.get_event_loop()
        feed = await loop.run_in_executor(
            None, feedparser.parse, "https://weworkremotely.com/remote-jobs.rss"
        )
        q = query.lower()
        results = [e for e in feed.entries
                   if q in e.get("title", "").lower() or q in e.get("summary", "").lower()]
        return results[:6]
    except Exception:
        return []


def format_hh(jobs: list) -> str:
    lines = []
    for j in jobs[:7]:
        sal = ""
        if j.get("salary"):
            s = j["salary"]
            frm = s.get("from") or ""
            to = s.get("to") or ""
            cur = s.get("currency", "")
            sal = f"{frm}â€“{to} {cur}".strip("â€“ ")
        lines.append(
            f"â€¢ {j.get('name', '?')} | {j.get('employer', {}).get('name', '?')}"
            f"{' | ' + sal if sal else ''}\n  {j.get('alternate_url', '')}"
        )
    return "\n".join(lines)


def format_remotive(jobs: list) -> str:
    lines = []
    for j in jobs[:6]:
        sal = j.get("salary", "") or ""
        lines.append(
            f"â€¢ {j.get('title', '?')} | {j.get('company_name', '?')}"
            f"{' | ' + sal if sal else ''}\n  {j.get('url', '')}"
        )
    return "\n".join(lines)


def format_wwr(entries: list) -> str:
    lines = []
    for e in entries[:4]:
        lines.append(f"â€¢ {e.get('title', '?')}\n  {e.get('link', '')}")
    return "\n".join(lines)


def _claude_rank(profile: dict, sources_block: str) -> str:
    ranking_prompt = f"""ÐŸÑ€Ð¾Ñ„Ð¸Ð»ÑŒ ÐºÐ»Ð¸ÐµÐ½Ñ‚Ð°:
{json.dumps(profile, ensure_ascii=False, indent=2)}

ÐÐ°Ð¹Ð´ÐµÐ½Ð½Ñ‹Ðµ Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¸:{sources_block}

Ð’Ñ‹Ð±ÐµÑ€Ð¸ Ñ‚Ð¾Ð¿-5 ÑÐ°Ð¼Ñ‹Ñ… Ð¿Ð¾Ð´Ñ…Ð¾Ð´ÑÑ‰Ð¸Ñ… Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¹ Ð´Ð»Ñ ÑÑ‚Ð¾Ð³Ð¾ ÐºÐ»Ð¸ÐµÐ½Ñ‚Ð°.
Ð”Ð»Ñ ÐºÐ°Ð¶Ð´Ð¾Ð¹ Ð½Ð°Ð¿Ð¸ÑˆÐ¸:
1. ÐÐ°Ð·Ð²Ð°Ð½Ð¸Ðµ Ð¸ ÐºÐ¾Ð¼Ð¿Ð°Ð½Ð¸Ñ
2. Ð—Ð°Ñ€Ð¿Ð»Ð°Ñ‚Ð° (ÐµÑÐ»Ð¸ ÑƒÐºÐ°Ð·Ð°Ð½Ð°)
3. ÐžÐ´Ð½Ð° Ñ„Ñ€Ð°Ð·Ð° â€” Ð¿Ð¾Ñ‡ÐµÐ¼Ñƒ Ð¿Ð¾Ð´Ñ…Ð¾Ð´Ð¸Ñ‚
4. Ð¡ÑÑ‹Ð»ÐºÐ°

Ð’ ÐºÐ¾Ð½Ñ†Ðµ Ð´Ð¾Ð±Ð°Ð²ÑŒ 2-3 ÑÐ¾Ð²ÐµÑ‚Ð° Ð¿Ð¾ Ð¿Ð¾Ð¸ÑÐºÑƒ Ð¿Ð¾Ð´ ÑÑ‚Ð¾Ñ‚ Ð¿Ñ€Ð¾Ñ„Ð¸Ð»ÑŒ.
ÐžÑ‚Ð²ÐµÑ‡Ð°Ð¹ ÐºÑ€Ð°Ñ‚ÐºÐ¾."""

    response = anthropic.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2000,
        messages=[{"role": "user", "content": ranking_prompt}]
    )
    return response.content[0].text


async def run_search(profile: dict) -> str:
    position = profile.get("position", "")
    country = profile.get("country", "")

    hh_jobs, remote_jobs, wwr_entries = await asyncio.gather(
        search_hh(position, country),
        search_remotive(position),
        search_wwr(position),
    )

    hh_text     = format_hh(hh_jobs)
    remote_text = format_remotive(remote_jobs)
    wwr_text    = format_wwr(wwr_entries)

    sources_block = ""
    if hh_text:
        sources_block += f"\n\nðŸ“Œ HH.ru:\n{hh_text}"
    if remote_text:
        sources_block += f"\n\nðŸ“Œ Remotive:\n{remote_text}"
    if wwr_text:
        sources_block += f"\n\nðŸ“Œ We Work Remotely:\n{wwr_text}"

    if not sources_block:
        return "ðŸ˜” ÐŸÐ¾ Ð²Ð°ÑˆÐ¸Ð¼ Ð¿Ð°Ñ€Ð°Ð¼ÐµÑ‚Ñ€Ð°Ð¼ Ð½Ð¸Ñ‡ÐµÐ³Ð¾ Ð½Ðµ Ð½Ð°ÑˆÐ»Ð¾ÑÑŒ. ÐŸÐ¾Ð¿Ñ€Ð¾Ð±ÑƒÐ¹Ñ‚Ðµ Ð¸Ð·Ð¼ÐµÐ½Ð¸Ñ‚ÑŒ Ð·Ð°Ð¿Ñ€Ð¾Ñ Ñ‡ÐµÑ€ÐµÐ· /start"

    # Ð—Ð°Ð¿ÑƒÑÐºÐ°ÐµÐ¼ ÑÐ¸Ð½Ñ…Ñ€Ð¾Ð½Ð½Ñ‹Ð¹ Claude Ð² Ð¾Ñ‚Ð´ÐµÐ»ÑŒÐ½Ð¾Ð¼ Ð¿Ð¾Ñ‚Ð¾ÐºÐµ
    result = await asyncio.to_thread(_claude_rank, profile, sources_block)
    return result


# â”€â”€ Ð´Ð¸Ð°Ð»Ð¾Ð³ Ñ Claude â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _claude_chat(history: list, user_message: str):
    history.append({"role": "user", "content": user_message})
    response = anthropic.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        system=SYSTEM_PROMPT,
        messages=history
    )
    reply = response.content[0].text
    history.append({"role": "assistant", "content": reply})
    return reply, history


def extract_profile(reply: str):
    if '"ready": true' not in reply and '"ready":true' not in reply:
        return None
    try:
        start = reply.rfind("{")
        end = reply.rfind("}") + 1
        if start != -1 and end > start:
            data = json.loads(reply[start:end])
            if data.get("ready"):
                return data.get("profile", {})
    except Exception:
        pass
    return None


# â”€â”€ Ð¾Ð±Ñ€Ð°Ð±Ð¾Ñ‚Ñ‡Ð¸ÐºÐ¸ Telegram â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    welcome = (
        "ðŸ‘‹ ÐŸÑ€Ð¸Ð²ÐµÑ‚! Ð¯ Ð¿Ð¾Ð¼Ð¾Ð³Ñƒ Ð½Ð°Ð¹Ñ‚Ð¸ Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¸, ÐºÐ¾Ñ‚Ð¾Ñ€Ñ‹Ðµ Ð¿Ð¾Ð´Ð¾Ð¹Ð´ÑƒÑ‚ Ð¸Ð¼ÐµÐ½Ð½Ð¾ Ð²Ð°Ð¼.\n\n"
        "Ð—Ð°Ð´Ð°Ð¼ Ð½ÐµÑÐºÐ¾Ð»ÑŒÐºÐ¾ Ð²Ð¾Ð¿Ñ€Ð¾ÑÐ¾Ð² â€” ÑÑ‚Ð¾ Ð·Ð°Ð¹Ð¼Ñ‘Ñ‚ 2-3 Ð¼Ð¸Ð½ÑƒÑ‚Ñ‹ â€” "
        "Ð° Ð¿Ð¾Ñ‚Ð¾Ð¼ Ð¿Ð¾Ð¸Ñ‰Ñƒ Ð¿Ð¾ HH.ru, Remotive, We Work Remotely Ð¸ Ð´Ñ€ÑƒÐ³Ð¸Ð¼ Ð¸ÑÑ‚Ð¾Ñ‡Ð½Ð¸ÐºÐ°Ð¼.\n\n"
        "ÐÐ°Ñ‡Ð½Ñ‘Ð¼? Ð Ð°ÑÑÐºÐ°Ð¶Ð¸Ñ‚Ðµ Ð½ÐµÐ¼Ð½Ð¾Ð³Ð¾ Ð¾ Ð²Ð°ÑˆÐµÐ¼ Ð¾Ð¿Ñ‹Ñ‚Ðµ: Ð² ÐºÐ°ÐºÐ¾Ð¹ ÑÑ„ÐµÑ€Ðµ Ð²Ñ‹ Ñ€Ð°Ð±Ð¾Ñ‚Ð°Ð»Ð¸ Ð¸ ÑÐºÐ¾Ð»ÑŒÐºÐ¾ Ð»ÐµÑ‚?"
    )
    context.user_data["history"] = [{"role": "assistant", "content": welcome}]
    await update.message.reply_text(welcome)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("done"):
        await update.message.reply_text("Ð¥Ð¾Ñ‚Ð¸Ñ‚Ðµ Ð½Ð¾Ð²Ñ‹Ð¹ Ð¿Ð¾Ð¸ÑÐº? ÐÐ°Ð¿Ð¸ÑˆÐ¸Ñ‚Ðµ /start")
        return

    user_text = update.message.text
    history = context.user_data.get("history", [])

    await update.message.chat.send_action("typing")

    try:
        # Ð—Ð°Ð¿ÑƒÑÐºÐ°ÐµÐ¼ ÑÐ¸Ð½Ñ…Ñ€Ð¾Ð½Ð½Ñ‹Ð¹ Claude Ð² Ð¾Ñ‚Ð´ÐµÐ»ÑŒÐ½Ð¾Ð¼ Ð¿Ð¾Ñ‚Ð¾ÐºÐµ
        reply, history = await asyncio.to_thread(_claude_chat, history, user_text)
        context.user_data["history"] = history
    except Exception as e:
        await update.message.reply_text(f"ÐžÑˆÐ¸Ð±ÐºÐ° ÑÐ²ÑÐ·Ð¸ Ñ AI: {e}")
        return

    profile = extract_profile(reply)
    clean_reply = reply[:reply.rfind("{")].strip() if profile else reply

    if clean_reply:
        await update.message.reply_text(clean_reply)

    if profile:
        context.user_data["done"] = True
        await update.message.reply_text("ðŸ” Ð˜Ñ‰Ñƒ Ð²Ð°ÐºÐ°Ð½ÑÐ¸Ð¸... ÑÑ‚Ð¾ Ð·Ð°Ð¹Ð¼Ñ‘Ñ‚ 20â€“30 ÑÐµÐºÑƒÐ½Ð´")
        await update.message.chat.send_action("typing")

        try:
            result = await run_search(profile)
            await update.message.reply_text(f"âœ… Ð’Ð¾Ñ‚ Ñ‡Ñ‚Ð¾ Ð½Ð°ÑˆÐ»Ð¾ÑÑŒ:\n\n{result}")
        except Exception as e:
            await update.message.reply_text(f"ÐžÑˆÐ¸Ð±ÐºÐ° Ð¿Ñ€Ð¸ Ð¿Ð¾Ð¸ÑÐºÐµ: {e}")

        await update.message.reply_text(
            "Ð¥Ð¾Ñ‚Ð¸Ñ‚Ðµ Ð¿Ð¾Ð¸ÑÐºÐ°Ñ‚ÑŒ ÐµÑ‰Ñ‘ Ñ€Ð°Ð·? ÐÐ°Ð¿Ð¸ÑˆÐ¸Ñ‚Ðµ /start"
        )


def main():
    import time
    time.sleep(3)
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Ð‘Ð¾Ñ‚ Ð·Ð°Ð¿ÑƒÑ‰ÐµÐ½...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
