import streamlit as st
import html
import sqlite3
import urllib.request
import json
import importlib.util
import textwrap
import inspect
from datetime import datetime
from zoneinfo import ZoneInfo

from actions import (
    execute_command,
    get_reminders,
    get_command_stats,
    get_command_history,
    edit_reminder,
    delete_reminder,
    mark_reminder_completed,
)
from audio import convert_voice_to_text
from streamlit_mic_recorder import mic_recorder


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="VoxPilot – AI Voice Assistant",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

TIMEZONE = ZoneInfo("Asia/Kolkata")


# ==================================================
# SAFE HELPERS
# ==================================================

def render_html(content):
    """Render HTML safely after removing common indentation."""
    st.markdown(
        textwrap.dedent(content).strip(),
        unsafe_allow_html=True,
    )


def call_safely(function, *args, **kwargs):
    """Call project functions without crashing the dashboard on optional arguments."""
    try:
        signature = inspect.signature(function)
        accepted = {
            key: value
            for key, value in kwargs.items()
            if key in signature.parameters
        }
        return function(*args, **accepted)
    except (TypeError, ValueError):
        try:
            return function(*args)
        except Exception:
            raise
    except Exception:
        raise


def current_time():
    return datetime.now(TIMEZONE)


def as_text(value):
    if value is None:
        return ""
    return str(value)


def reminder_to_dict(item):
    """Normalize common SQLite tuple/dict reminder formats for display."""
    if isinstance(item, dict):
        return item

    if hasattr(item, "keys"):
        try:
            return dict(item)
        except Exception:
            pass

    if isinstance(item, (tuple, list)):
        # Common table order: id, task, reminder_time, status
        keys = ["id", "task", "reminder_time", "status", "created_at"]
        return {
            keys[index] if index < len(keys) else f"field_{index}": value
            for index, value in enumerate(item)
        }

    return {"task": str(item)}


def get_field(item, *names, default=""):
    for name in names:
        if name in item and item[name] is not None:
            return item[name]
    return default


def get_database_status():
    try:
        connection = sqlite3.connect("reminders.db", timeout=2)
        connection.execute("SELECT 1")
        connection.close()
        return "Online", "SQLite database connection successful."
    except Exception as error:
        return "Offline", f"Database check failed: {error}"


def clear_command_history():
    """Delete saved command-history rows without touching reminders."""
    connection = sqlite3.connect("reminders.db", timeout=5)
    try:
        connection.execute("DELETE FROM command_history")
        connection.commit()
        return True
    finally:
        connection.close()


def get_ollama_status():
    try:
        request = urllib.request.Request(
            "http://localhost:11434/api/tags",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = payload.get("models", [])
        model_names = [model.get("name", "Unknown") for model in models]
        if model_names:
            return "Online", "Available models: " + ", ".join(model_names[:3])
        return "Online", "Ollama is running. No models were listed."
    except Exception:
        return "Offline", "Ollama is not responding at localhost:11434."


def get_voice_status():
    try:
        installed = importlib.util.find_spec("faster_whisper") is not None
        if installed:
            return "Available", "Voice recognition package is installed."
        return "Offline", "faster-whisper package is not installed."
    except Exception:
        return "Unknown", "Could not check voice recognition package."


# ==================================================
# CUSTOM CSS
# ==================================================

render_html("""
<style>
.stApp {
    background: #F4F6FA;
    color: #17243A;
}
header[data-testid="stHeader"] {
    background: #F4F6FA;
}
.block-container {
    max-width: 1500px;
    padding-top: 1.8rem;
    padding-bottom: 2rem;
}
[data-testid="stSidebar"] {
    background: #17243A;
}
[data-testid="stSidebar"] * {
    color: #F8FAFC;
}
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] input {
    background: #FFFFFF !important;
    color: #17243A !important;
    border-radius: 8px !important;
}
[data-testid="stSidebar"] textarea::placeholder,
[data-testid="stSidebar"] input::placeholder {
    color: #64748B !important;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #CBD5E1 !important;
    font-size: 14px !important;
}
h1, h2, h3, h4, p, label, span, div {
    overflow-wrap: anywhere;
}
.main-title,
.main-title * {
    overflow: visible !important;
    clip-path: none !important;
}
.main-title {
    display: block;
    color: #17243A;
    font-size: clamp(1.8rem, 4vw, 2.6rem);
    font-weight: 800;
    line-height: 1.45;
    padding: 0.12em 0 0.18em;
    margin: 0 0 0.35rem 0;
    height: auto;
    min-height: 1.45em;
    overflow: visible;
    white-space: normal;
}
.subtitle {
    color: #52627A !important;
    font-size: 1rem;
    margin-bottom: 1.4rem;
}
.hero-card {
    background: linear-gradient(120deg, #17243A, #263F63);
    color: #FFFFFF;
    padding: 1.5rem;
    border-radius: 16px;
    margin: 0.5rem 0 1.2rem 0;
}
.hero-card h2, .hero-card p, .hero-card span {
    color: #FFFFFF !important;
}
.hero-card h2 {
    margin: 0 0 0.35rem 0;
    font-size: 1.45rem;
}
.hero-card p {
    margin: 0;
    color: #DCE7F5 !important;
}
.section-heading {
    color: #17243A;
    font-size: 1.25rem;
    font-weight: 750;
    margin: 1.5rem 0 0.8rem 0;
}
.panel-card {
    background: #FFFFFF;
    border: 1px solid #E1E7F0;
    border-radius: 13px;
    padding: 1rem;
    min-height: 90px;
}
.metric-label {
    color: #64748B;
    font-size: 0.85rem;
    font-weight: 600;
}
.metric-value {
    color: #17243A;
    font-size: 1.8rem;
    font-weight: 800;
    margin-top: 0.2rem;
}
.footer {
    text-align: center;
    color: #64748B;
    font-size: 0.85rem;
    line-height: 1.7;
    padding: 1rem 0 0.5rem 0;
}
.footer b {
    color: #17243A;
}
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E1E7F0;
    padding: 0.8rem 1rem;
    border-radius: 12px;
}
.stButton > button {
    border-radius: 9px;
    font-weight: 650;
}
div[data-testid="stAlert"] p {
    overflow-wrap: anywhere;
}
</style>
""")


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:
    render_html("""
    <div style="padding:8px 0 18px 0;">
        <div style="font-size:2.2rem;"></div>
        <div style="font-size:1.25rem;font-weight:800;color:#FFFFFF;">
           VoxPilot – AI Voice Assistant
        </div>
        <div style="font-size:.85rem;color:#CBD5E1;">
            Smart productivity assistant
        </div>
    </div>
    """)

    st.markdown("---")
    st.markdown("### ⚙️ Assistant Settings")
    selected_mode = st.radio(
        "Command input mode",
        ["Manual Command", "Voice Command"],
        index=0,
    )
    st.caption("Use natural language to create reminders or run supported actions.")
    st.markdown("---")
    st.caption("AI engine: Ollama • Llama 3.2")
    st.caption("Voice engine: Faster-Whisper")
    st.caption(f"Timezone: {TIMEZONE.key}")


# ==================================================
# HEADER
# ==================================================

now = current_time()

render_html(f"""
<div class="main-title">VoxPilot – AI Voice Assistant</div>
<div class="subtitle">
    AI-powered productivity platform · Manage commands, reminders and activity.
</div>
<div class="hero-card">
    <h2>Welcome back </h2>
    <p>Your personal assistant is ready to help you stay organized and productive.</p>
</div>
""")

time_col1, time_col2 = st.columns([2, 1])
with time_col1:
    st.markdown("### SYSTEM DATE & TIME")
    st.write(now.strftime("%A, %d %B %Y"))
    st.write(now.strftime("%I:%M:%S %p IST"))
with time_col2:
    st.markdown("### ASSISTANT STATUS")
    st.success("Dashboard ready")


# ==================================================
# COMMAND CENTER
# ==================================================

render_html('<div class="section-heading"> Command Center</div>')

command_text = ""
if selected_mode == "Manual Command":
    command_text = st.text_input(
        "Enter your command",
        placeholder="Example: Remind me to call mom at 6 PM",
        key="manual_command",
    )
    if st.button("Execute Command", type="primary", use_container_width=False):
        if command_text.strip():
            try:
                with st.spinner("Processing your command..."):
                    result = call_safely(execute_command, command_text.strip())
                st.session_state["last_command_result"] = as_text(result)
                st.session_state["last_command_text"] = command_text.strip()
                st.success("Command sent successfully.")
            except Exception as error:
                st.error(f"Unable to execute command: {error}")
        else:
            st.warning("Please enter a command first.")
else:
    st.markdown("Speak your command using the microphone.")
    try:
        audio_data = mic_recorder(
            start_prompt=" Start Recording",
            stop_prompt=" Stop Recording",
            key="voice_recorder",
        )
        if audio_data and audio_data.get("bytes"):
            with st.spinner("Converting voice to text..."):
                transcript = call_safely(convert_voice_to_text, audio_data["bytes"])
            if transcript:
                st.session_state["voice_transcript"] = as_text(transcript)
                st.info(f"Recognized: {transcript}")
                if st.button("Execute Voice Command", type="primary"):
                    try:
                        result = call_safely(execute_command, as_text(transcript))
                        st.session_state["last_command_result"] = as_text(result)
                        st.session_state["last_command_text"] = as_text(transcript)
                        st.success("Voice command executed.")
                    except Exception as error:
                        st.error(f"Unable to execute voice command: {error}")
            else:
                st.warning("No speech was recognized. Please try again.")
    except Exception as error:
        st.error(f"Microphone is unavailable: {error}")

if st.session_state.get("last_command_result"):
    render_html('<div class="section-heading"> AI Command Response</div>')
    st.markdown(
        f"""
        <div style="
            background:#FFFFFF;
            color:#17243A;
            border:1px solid #DCE3ED;
            border-left:5px solid #3B82F6;
            border-radius:12px;
            padding:16px;
            white-space:pre-wrap;
            overflow-wrap:anywhere;">
            {html.escape(st.session_state["last_command_result"])}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================================================
# REMINDERS
# ==================================================

render_html('<div class="section-heading"> Reminder Management</div>')

try:
    reminders_raw = get_reminders() or []
    reminders = [reminder_to_dict(item) for item in reminders_raw]
except Exception as error:
    reminders = []
    st.error(f"Could not load reminders: {error}")

pending_reminders = []
completed_reminders = []

for reminder in reminders:
    status_value = as_text(get_field(reminder, "status", "state", default="Pending")).lower()
    if "complete" in status_value or status_value in ("done", "finished"):
        completed_reminders.append(reminder)
    else:
        pending_reminders.append(reminder)

# Shared counts used by both the reminder cards and analytics section.
total_reminders = len(reminders)
pending_count = len(pending_reminders)
completed_count = len(completed_reminders)

m1, m2, m3 = st.columns(3)
m1.metric("Total Reminders", total_reminders)
m2.metric("Pending", pending_count)
m3.metric("Completed", completed_count)

if reminders:
    for index, reminder in enumerate(reminders):
        reminder_id = get_field(reminder, "id", "reminder_id", default=None)
        task = get_field(reminder, "task", "title", "description", "reminder", default="Untitled reminder")
        reminder_time = get_field(reminder, "reminder_time", "datetime", "due_time", "time", default="")
        status = get_field(reminder, "status", "state", default="Pending")
        status_text = as_text(status)
        edit_key = f"edit_open_{reminder_id}_{index}"
        delete_key = f"delete_open_{reminder_id}_{index}"

        with st.container(border=True):
            title_col, status_col = st.columns([4, 1])
            with title_col:
                st.markdown(f"**{html.escape(as_text(task))}**")
                st.caption(f" {html.escape(as_text(reminder_time))}")
            with status_col:
                st.caption(f"Status: {html.escape(status_text)}")

            # Keep Edit and Delete visible for every reminder, including completed ones.
            action_cols = st.columns(3)
            is_completed = "complete" in status_text.lower() or status_text.lower() in ("done", "finished")
            if not is_completed:
                with action_cols[0]:
                    if st.button("✓ Done", key=f"done_{reminder_id}_{index}", use_container_width=True):
                        try:
                            result = call_safely(mark_reminder_completed, reminder_id)
                            if result:
                                st.success("Reminder marked as completed.")
                            else:
                                st.error("Could not mark this reminder as completed.")
                            st.rerun()
                        except Exception as error:
                            st.error(f"Could not update reminder: {error}")
            with action_cols[1]:
                if st.button("✏️ Edit", key=f"edit_btn_{reminder_id}_{index}", use_container_width=True):
                    st.session_state[edit_key] = not st.session_state.get(edit_key, False)
                    st.session_state[delete_key] = False
                    st.rerun()
            with action_cols[2]:
                if st.button("🗑️ Delete", key=f"delete_btn_{reminder_id}_{index}", use_container_width=True):
                    st.session_state[delete_key] = not st.session_state.get(delete_key, False)
                    st.session_state[edit_key] = False
                    st.rerun()

            if st.session_state.get(edit_key, False):
                st.markdown("**Edit reminder details**")
                try:
                    parsed_existing = datetime.fromisoformat(as_text(reminder_time))
                    if parsed_existing.tzinfo is None:
                        parsed_existing = parsed_existing.replace(tzinfo=TIMEZONE)
                    default_date = parsed_existing.date()
                    default_time = parsed_existing.time().replace(second=0, microsecond=0, tzinfo=None)
                except (ValueError, TypeError):
                    default_date = current_time().date()
                    default_time = current_time().time().replace(second=0, microsecond=0, tzinfo=None)

                with st.form(key=f"edit_form_{reminder_id}_{index}"):
                    new_task = st.text_input("Reminder text", value=as_text(task))
                    new_date = st.date_input("Reminder date", value=default_date)
                    new_time = st.time_input("Reminder time", value=default_time)
                    save_col, cancel_col = st.columns(2)
                    with save_col:
                        save_edit = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
                    with cancel_col:
                        cancel_edit = st.form_submit_button("Cancel", use_container_width=True)

                if save_edit:
                    try:
                        combined_time = datetime.combine(new_date, new_time).strftime("%Y-%m-%d %H:%M")
                        result = call_safely(edit_reminder, reminder_id, new_task, combined_time)
                        if isinstance(result, str) and "updated successfully" in result.lower():
                            st.session_state[edit_key] = False
                            st.success(result)
                            st.rerun()
                        else:
                            st.error(as_text(result) or "Reminder was not updated.")
                    except Exception as error:
                        st.error(f"Could not edit reminder: {error}")
                elif cancel_edit:
                    st.session_state[edit_key] = False
                    st.rerun()

            if st.session_state.get(delete_key, False):
                st.warning(f"Are you sure you want to delete this reminder: {as_text(task)}?")
                confirm_col, cancel_col = st.columns(2)
                with confirm_col:
                    if st.button("Confirm Delete", type="primary", key=f"confirm_delete_{reminder_id}_{index}", use_container_width=True):
                        try:
                            result = call_safely(delete_reminder, reminder_id)
                            if isinstance(result, str) and "deleted successfully" in result.lower():
                                st.session_state[delete_key] = False
                                st.success(result)
                                st.rerun()
                            else:
                                st.error(as_text(result) or "Reminder was not deleted.")
                        except Exception as error:
                            st.error(f"Could not delete reminder: {error}")
                with cancel_col:
                    if st.button("Cancel", key=f"cancel_delete_{reminder_id}_{index}", use_container_width=True):
                        st.session_state[delete_key] = False
                        st.rerun()

else:
    st.info("No reminders found. Create one using the command center.")


# ==================================================
# COMMAND HISTORY
# ==================================================

history_heading, history_action = st.columns([5, 1])
with history_heading:
    render_html('<div class="section-heading"> Recent Command History</div>')
with history_action:
    st.markdown("<div style='height:1.35rem'></div>", unsafe_allow_html=True)
    if st.button("🗑️ Clear History", key="show_clear_history", use_container_width=True):
        st.session_state["confirm_clear_history"] = True

if st.session_state.get("confirm_clear_history", False):
    st.warning("Are you sure? This permanently deletes saved command history only. Your reminders will not be deleted.")
    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        if st.button("Yes, delete history", type="primary", key="confirm_delete_history"):
            try:
                clear_command_history()
                st.session_state["confirm_clear_history"] = False
                st.success("Command history deleted successfully.")
                st.rerun()
            except Exception as error:
                st.error(f"Could not delete command history: {error}")
    with cancel_col:
        if st.button("Cancel", key="cancel_delete_history"):
            st.session_state["confirm_clear_history"] = False
            st.rerun()

try:
    command_history = get_command_history(10)
    if command_history:
        for command in command_history:
            with st.container(border=True):
                if isinstance(command, dict):
                    command_text_display = get_field(command, "command", "user_command", "text", default=str(command))
                    command_result_display = get_field(command, "response", "result", "created_at", default="")
                    st.markdown(f"**{html.escape(as_text(command_text_display))}**")
                    if command_result_display:
                        st.caption(as_text(command_result_display))
                elif isinstance(command, (tuple, list)):
                    if len(command) >= 2:
                        st.markdown(f"**{html.escape(as_text(command[1]))}**")
                    else:
                        st.write(as_text(command))
                    if len(command) >= 3:
                        st.caption(as_text(command[2]))
                else:
                    st.write(as_text(command))
    else:
        st.info("No command history available yet.")
except Exception:
    st.info("Command history is currently unavailable.")


# ==================================================
# ACTIVITY ANALYTICS
# ==================================================

render_html('<div class="section-heading"> Reminder Analytics</div>')

analytics_col1, analytics_col2 = st.columns(2)

with analytics_col1:
    st.markdown("**Reminder Status Distribution**")
    if total_reminders > 0:
        import pandas as pd
        chart_data = pd.DataFrame({
            "Status": ["Pending", "Completed"],
            "Count": [pending_count, completed_count],
        })
        st.bar_chart(chart_data.set_index("Status"), use_container_width=True)
    else:
        st.info("Create reminders to view analytics.")

with analytics_col2:
    st.markdown("**Reminder Summary**")
    completion_rate = (
        (completed_count / total_reminders) * 100
        if total_reminders > 0 else 0
    )
    st.metric("Completion Rate", f"{completion_rate:.1f}%")
    st.progress(completion_rate / 100)
    st.caption(
        f"{completed_count} out of {total_reminders} reminders completed"
    )


# ==================================================
# COMMAND ANALYTICS
# ==================================================

try:
    command_stats = get_command_stats()
    if command_stats:
        render_html('<div class="section-heading"> Command Activity</div>')
        if isinstance(command_stats, dict):
            stat_cols = st.columns(min(3, max(1, len(command_stats))))
            for column, (label, value) in zip(stat_cols, command_stats.items()):
                column.metric(as_text(label).replace("_", " ").title(), as_text(value))
except Exception:
    pass


# ==================================================
# SYSTEM HEALTH
# ==================================================

render_html('<div class="section-heading"> System Health</div>')

ollama_status, ollama_message = get_ollama_status()
database_status, database_message = get_database_status()
voice_status, voice_message = get_voice_status()

health1, health2, health3 = st.columns(3)
health_items = [
    (health1, " Ollama AI", ollama_status, ollama_message),
    (health2, " SQLite Database", database_status, database_message),
    (health3, " Voice Recognition", voice_status, voice_message),
]

for column, title, status, message in health_items:
    with column:
        render_html(f"""
        <div class="panel-card">
            <strong style="color:#17243A;">{html.escape(title)}</strong>
        </div>
        """)
        if status in ["Online", "Available"]:
            st.success(status)
        elif status == "Offline":
            st.error(status)
        else:
            st.warning(status)
        st.caption(message)


# ==================================================
# FOOTER
# ==================================================

st.divider()
render_html("""
<div class="footer">
    <b>Voice-to-Action Smart Assistant</b><br>
    Built with Python • Streamlit • Ollama • Faster-Whisper • SQLite<br>
    © 2026 | AI-Powered Productivity Platform
</div>
""")
