from pathlib import Path

APP_DIR = Path.home() / "AppData" / "Local" / "DailyTodoWidget"
DATA_FILE = APP_DIR / "todos.json"
CONFIG_FILE = APP_DIR / "config.json"
SCHEDULE_FILE = APP_DIR / "scheduled_todos.json"
WEEKLY_FILE = APP_DIR / "weekly_todos.json"
BASE_WIDTH = 360

# 연속 달성 메시지 테스트용 값입니다.
# 테스트가 끝나면 0으로 바꾸면 실제 완료 기록만 표시됩니다.
TEST_STREAK_DAYS = 0
