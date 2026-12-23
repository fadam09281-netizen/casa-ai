"""
Code samples from Casa AI, a Discord assistant for the Casa Trades community.

These functions come from the private bot and are trimmed for reading: the
message text is shorter, debug prints are removed, and IDs and the database
path come from environment variables. No keys, member data or trading
strategy are included.
"""

import asyncio
import logging
import os
import sqlite3
import uuid
from datetime import datetime

import discord
import pytz
from openai import OpenAI

log = logging.getLogger("casa_ai")

DB_PATH = os.getenv("DB_PATH", "trading_journal.db")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
VIP_ROLE_ID = int(os.getenv("VIP_ROLE_ID", "0"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GPT_MODEL = os.getenv("MODEL", "gpt-4o")

client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# Free tier limits (per calendar day, US/Eastern)
FREE_TIER_LIMITS = {"ask": 2, "lesson": 1, "mentorship": 3}


# --- Access control ---------------------------------------------------------

async def guild_only_interaction_check(interaction: discord.Interaction) -> bool:
    """Commands only run inside the configured server."""
    if GUILD_ID and interaction.guild_id != GUILD_ID:
        await interaction.response.send_message(
            "These commands only work in the Casa server.", ephemeral=True
        )
        return False
    return True


async def check_vip_access(interaction: discord.Interaction) -> bool:
    """Allow the command only if the member holds one exact role ID."""
    try:
        member = None
        if interaction.guild:
            member = interaction.guild.get_member(interaction.user.id)
            if not member:
                member = await interaction.guild.fetch_member(interaction.user.id)
        if not member:
            return False

        if discord.utils.get(member.roles, id=VIP_ROLE_ID) is not None:
            return True

        await interaction.response.send_message("VIP access required.", ephemeral=True)
        return False
    except Exception as e:
        # If the check itself fails, access is refused.
        log.warning("VIP check error: %s", e)
        return False


# --- Daily usage limits -----------------------------------------------------

def _free_tier_usage_date() -> str:
    return datetime.now(pytz.timezone("US/Eastern")).strftime("%Y-%m-%d")


def check_free_usage(user_id: int, command: str, limit: int) -> tuple[bool, int]:
    """Returns (ok, remaining) for this member and command today."""
    today = _free_tier_usage_date()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT count FROM free_usage WHERE user_id = ? AND command = ? AND usage_date = ?",
            (user_id, command, today),
        )
        row = cur.fetchone()
        count = row[0] if row else 0
        return (count < limit, max(0, limit - count))
    finally:
        conn.close()


def increment_free_usage(user_id: int, command: str) -> None:
    today = _free_tier_usage_date()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO free_usage (user_id, command, usage_date, count)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(user_id, command, usage_date) DO UPDATE SET count = count + 1
            """,
            (user_id, command, today),
        )
        conn.commit()
    finally:
        conn.close()


# --- Member input goes in as parameters, never as SQL text ------------------

def save_journal_entry(user_id: int, username: str, entry: str) -> str:
    entry_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO journal_entries (id, user_id, username, entry, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (entry_id, user_id, username, entry, timestamp),
        )
        conn.commit()
    finally:
        conn.close()
    return entry_id


# --- Model calls ------------------------------------------------------------

def clip(text: str, limit: int = 1900) -> str:
    """Keep replies under Discord's 2,000 character limit."""
    return text if len(text) <= limit else (text[:limit] + " …")


async def ai_response(system_prompt: str, user_prompt: str, fallback: str) -> str:
    """Ask the model in a separate thread. On any error, return the fallback."""
    if client is None:
        return fallback
    try:
        def _call():
            resp = client.chat.completions.create(
                model=GPT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return resp.choices[0].message.content.strip()

        return clip(await asyncio.to_thread(_call))
    except Exception as e:
        log.warning("AI response error: %s", e)
        return fallback
