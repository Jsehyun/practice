import json
import uuid
from datetime import date

from config.constants import DATA_FILE


def load_json_list(file_path):
    if not file_path.exists():
        return []
    try:
        return json.loads(file_path.read_text(encoding="utf-8")).get("todos", [])
    except (OSError, json.JSONDecodeError):
        return []


def save_json_list(file_path, todos):
    file_path.write_text(
        json.dumps({"todos": todos}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def merge_due_todos(todos, scheduled_todos, weekly_todos, target_date):
    existing_scheduled = {todo.get("scheduled_id") for todo in todos}
    existing_weekly = {todo.get("weekly_id") for todo in todos}

    for item in scheduled_todos:
        if item["date"] == target_date and item["id"] not in existing_scheduled:
            todos.append({
                "id": str(uuid.uuid4()),
                "text": item["text"],
                "completed": False,
                "scheduled_id": item["id"],
            })

    weekday = date.fromisoformat(target_date).isoweekday()
    for item in weekly_todos:
        if item["weekday"] == weekday and item["id"] not in existing_weekly:
            todos.append({
                "id": str(uuid.uuid4()),
                "text": item["text"],
                "completed": False,
                "weekly_id": item["id"],
            })

    return todos


def load_today_todos(scheduled_todos, weekly_todos):
    today = date.today().isoformat()
    todos = []

    if DATA_FILE.exists():
        try:
            saved = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if saved.get("date") == today:
                todos = saved.get("todos", [])
            else:
                # Retain manually entered daily items, but reset their checks.
                # Scheduled and weekly items are recreated only when due.
                todos = [
                    {**todo, "completed": False}
                    for todo in saved.get("todos", [])
                    if not todo.get("scheduled_id") and not todo.get("weekly_id")
                ]
        except (OSError, json.JSONDecodeError):
            pass

    return merge_due_todos(todos, scheduled_todos, weekly_todos, today)


def save_todos(todos):
    DATA_FILE.write_text(
        json.dumps(
            {"date": date.today().isoformat(), "todos": todos},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
