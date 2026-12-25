import sqlite3
from contextlib import contextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

import dateparser
from ddgs import DDGS

from assistant import detect_intent, summarize_text, answer_question


# ==================================================
# CONFIGURATION
# ==================================================

DATABASE_NAME = "reminders.db"
TIMEZONE = ZoneInfo("Asia/Kolkata")


# ==================================================
# DATABASE CONNECTION
# ==================================================

@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# DATABASE TABLES
# ==================================================

def create_tables():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                reminder_time TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS command_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def create_command_table():
    create_tables()


def create_reminders_table():
    create_tables()


# Create tables when this module is imported
create_tables()


# ==================================================
# COMMAND HISTORY
# ==================================================

def save_command(user_command):

    if not isinstance(user_command, str) or not user_command.strip():
        return False

    try:
        with get_connection() as connection:

            connection.execute("""
                INSERT INTO command_history (command, created_at)
                VALUES (?, ?)
            """, (
                user_command.strip(),
                datetime.now(TIMEZONE).isoformat()
            ))

        return True

    except sqlite3.Error as e:
        print("Command History Error:", e)
        return False


def get_command_stats():

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                SELECT COUNT(*) FROM command_history
            """)

            total_commands = cursor.fetchone()[0]

            cursor = connection.execute("""
                SELECT command
                FROM command_history
                ORDER BY id DESC
                LIMIT 1
            """)

            latest = cursor.fetchone()

        latest_command = latest[0] if latest else "No commands yet"
        previous_count = max(total_commands - 1, 0)

        return latest_command, previous_count

    except sqlite3.Error as e:
        print("Command Statistics Error:", e)
        return "Unable to load command history", 0


def get_command_history(limit=20):

    try:
        limit = max(1, min(int(limit), 100))

        with get_connection() as connection:

            cursor = connection.execute("""
                SELECT id, command, created_at
                FROM command_history
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

            return cursor.fetchall()

    except (sqlite3.Error, ValueError, TypeError) as e:
        print("Command History Error:", e)
        return []


# ==================================================
# REMINDER VALIDATION
# ==================================================

def convert_to_datetime(reminder_time):

    if not isinstance(reminder_time, str) or not reminder_time.strip():
        return None

    current_time = datetime.now(TIMEZONE)

    try:
        parsed_time = dateparser.parse(
            reminder_time.strip(),
            settings={
                "TIMEZONE": "Asia/Kolkata",
                "RETURN_AS_TIMEZONE_AWARE": True,
                "PREFER_DATES_FROM": "future",
                "RELATIVE_BASE": current_time
            }
        )

        if parsed_time is None:
            return None

        if parsed_time.tzinfo is None:
            parsed_time = parsed_time.replace(tzinfo=TIMEZONE)

        return parsed_time.astimezone(TIMEZONE)

    except (ValueError, TypeError, OverflowError) as e:
        print("Date Parsing Error:", e)
        return None


# ==================================================
# CREATE REMINDER
# ==================================================

def create_reminder(task, reminder_time):

    if not isinstance(task, str) or not task.strip():
        return "Please provide a valid reminder task."

    parsed_time = convert_to_datetime(reminder_time)

    if parsed_time is None:
        return "Invalid reminder time. Please try again."

    current_time = datetime.now(TIMEZONE)

    if parsed_time <= current_time:
        return "Reminder time must be in the future."

    task = task.strip()
    formatted_time = parsed_time.isoformat(timespec="minutes")

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                SELECT id FROM reminders
                WHERE LOWER(TRIM(task)) = LOWER(TRIM(?))
                AND reminder_time = ?
                AND status = 'Pending'
            """, (task, formatted_time))

            if cursor.fetchone():
                return "This reminder already exists!"

            connection.execute("""
                INSERT INTO reminders
                (task, reminder_time, created_at)
                VALUES (?, ?, ?)
            """, (
                task,
                formatted_time,
                datetime.now(TIMEZONE).isoformat()
            ))

        return "Reminder saved successfully!"

    except sqlite3.Error as e:
        print("Create Reminder Error:", e)
        return "Unable to save reminder. Please try again."


# ==================================================
# GET REMINDERS
# ==================================================

def get_reminders():

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                SELECT id, task, reminder_time, status
                FROM reminders
                ORDER BY id DESC
            """)

            return cursor.fetchall()

    except sqlite3.Error as e:
        print("Get Reminders Error:", e)
        return []


# ==================================================
# EDIT REMINDER
# ==================================================

def edit_reminder(reminder_id, new_task, new_time):

    if not isinstance(new_task, str) or not new_task.strip():
        return "Please provide a valid reminder task."

    parsed_time = convert_to_datetime(new_time)

    if parsed_time is None:
        return "Invalid reminder time."

    if parsed_time <= datetime.now(TIMEZONE):
        return "Reminder time must be in the future."

    try:
        with get_connection() as connection:
            cursor = connection.execute("""
                UPDATE reminders
                SET task = ?, reminder_time = ?
                WHERE id = ?
            """, (
                new_task.strip(),
                parsed_time.isoformat(timespec="minutes"),
                int(reminder_id)
            ))

            if cursor.rowcount == 0:
                return "Reminder not found."

        return "Reminder updated successfully!"

    except (sqlite3.Error, ValueError, TypeError) as e:
        print("Edit Reminder Error:", e)
        return "Unable to update reminder."


# ==================================================
# DELETE REMINDER
# ==================================================

def delete_reminder(reminder_id):

    try:
        with get_connection() as connection:
            cursor = connection.execute("""
                DELETE FROM reminders
                WHERE id = ?
            """, (int(reminder_id),))

            if cursor.rowcount == 0:
                return "Reminder not found."

        return "Reminder deleted successfully!"

    except (sqlite3.Error, ValueError, TypeError) as e:
        print("Delete Reminder Error:", e)
        return "Unable to delete reminder."


# ==================================================
# CLEAR ALL REMINDERS
# ==================================================

def clear_reminders():

    try:
        with get_connection() as connection:
            connection.execute("DELETE FROM reminders")

        return "All reminders cleared successfully!"

    except sqlite3.Error as e:
        print("Clear Reminders Error:", e)
        return "Unable to clear reminders."


# ==================================================
# MARK REMINDER COMPLETED
# ==================================================

def mark_reminder_completed(reminder_id):

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                UPDATE reminders
                SET status = 'Completed'
                WHERE id = ? AND status = 'Pending'
            """, (reminder_id,))

            if cursor.rowcount == 0:
                return False

        return True

    except (sqlite3.Error, ValueError, TypeError) as e:
        print("Complete Reminder Error:", e)
        return False


# ==================================================
# GET DUE REMINDERS
# ==================================================

def get_due_reminders():

    current_time = datetime.now(TIMEZONE)
    due_reminders = []

    try:
        with get_connection() as connection:

            cursor = connection.execute("""
                SELECT id, task, reminder_time
                FROM reminders
                WHERE status = 'Pending'
            """)

            reminders = cursor.fetchall()

        for reminder in reminders:

            reminder_id, task, reminder_time = reminder

            try:
                scheduled_time = datetime.fromisoformat(reminder_time)

                if scheduled_time.tzinfo is None:
                    scheduled_time = scheduled_time.replace(
                        tzinfo=TIMEZONE
                    )

                scheduled_time = scheduled_time.astimezone(TIMEZONE)

                if scheduled_time <= current_time:
                    due_reminders.append(
                        (reminder_id, task, reminder_time)
                    )

            except (ValueError, TypeError):
                print("Invalid reminder date:", reminder_time)

        return due_reminders

    except sqlite3.Error as e:
        print("Due Reminder Error:", e)
        return []


# ==================================================
# WEB SEARCH
# ==================================================

def search_web(query):

    if not isinstance(query, str) or not query.strip():
        return "Please provide a search query."

    try:
        results = DDGS().text(
            query.strip(),
            max_results=5
        )

        if not results:
            return "No search results found."

        search_output = []

        for result in results:

            title = result.get("title", "No title")
            body = result.get("body", "No description")
            link = result.get("href", "No link")

            search_output.append(
                f"Title: {title}\n"
                f"Description: {body}\n"
                f"Link: {link}\n"
            )

        return "\n".join(search_output)

    except Exception as e:
        print("Web Search Error:", e)
        return "Web search is temporarily unavailable. Please try again."


# ==================================================
# AI ACTION ROUTER
# ==================================================

def execute_command(user_command):

    if not isinstance(user_command, str) or not user_command.strip():
        return "Please enter a valid command."

    user_command = user_command.strip()

    save_command(user_command)

    try:
        result = detect_intent(user_command)

        if not isinstance(result, dict):
            return "AI returned an invalid response. Please try again."

        intent = result.get("intent")

        if intent == "set_reminder":

            task = result.get("task")
            reminder_time = result.get("time")

            if not task or not reminder_time:
                return "Please provide the task and reminder time."

            return create_reminder(task, reminder_time)

        elif intent == "web_search":

            query = result.get("query")

            if not query:
                return "Please provide a search query."

            return search_web(query)

        elif intent == "summarize_text":

            text = result.get("text")

            if not text:
                return "Please provide text to summarize."

            summary = summarize_text(text)

            return summary or "Unable to summarize the provided text."

        elif intent == "general_question":

            answer = answer_question(user_command)

            return answer or "Unable to generate an answer."

        else:
            return "Sorry, I couldn't understand your command."

    except Exception as e:

        print("Command Execution Error:", e)

        return "Something went wrong while processing your command. Please try again."