import time
from winotify import Notification
from actions import get_due_reminders, mark_reminder_completed


print("Background Reminder Service Started!")

while True:

    try:
        due_reminders = get_due_reminders()

        for reminder in due_reminders:

            reminder_id, task, reminder_time = reminder

            notification = Notification(
                app_id="Ranjani.VoiceToActionAssistant",
                title="Reminder Alert!",
                msg=f"It's time to: {task}",
                duration="long"
            )

            notification.show()

            mark_reminder_completed(reminder_id)

            print(f"Notification sent: {task}")

    except Exception as e:

        print(f"Reminder Service Error: {e}")

    time.sleep(1)