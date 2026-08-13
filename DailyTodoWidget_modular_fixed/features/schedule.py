import uuid
from datetime import date

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QDialog

from config.constants import SCHEDULE_FILE, WEEKLY_FILE
from data.storage import merge_due_todos, save_json_list
from ui.dialogs import DeleteConfirmDialog
from ui.rows import ScheduledTodoRow


class ScheduleFeatureMixin:
    def add_scheduled_todo(self):
        text = self.schedule_input.text().strip()
        if not text:
            return

        if self.selected_weekday is not None:
            self.weekly_todos.append(
                {
                    "id": str(uuid.uuid4()),
                    "weekday": self.selected_weekday,
                    "text": text,
                }
            )
            save_json_list(WEEKLY_FILE, self.weekly_todos)
            self.schedule_input.clear()
            if date.today().isoweekday() == self.selected_weekday:
                self.todos = self.merge_due_todos(
                    self.todos, date.today().isoformat()
                )
                self.save_todos()
            self.refresh_scheduled_todos()
            return

        selected = self.calendar.selectedDate().toString("yyyy-MM-dd")
        self.scheduled_todos.append(
            {"id": str(uuid.uuid4()), "date": selected, "text": text}
        )
        save_json_list(SCHEDULE_FILE, self.scheduled_todos)
        self.schedule_input.clear()

        if selected == date.today().isoformat():
            self.todos = self.merge_due_todos(self.todos, selected)
            self.save_todos()

        self.refresh_scheduled_todos()

    def merge_due_todos(self, todos, target_date):
        return merge_due_todos(
            todos,
            self.scheduled_todos,
            self.weekly_todos,
            target_date,
        )

    def refresh_scheduled_todos(self):
        """Show tasks saved for the selected date (or selected weekday)."""
        if not hasattr(self, "scheduled_list_layout"):
            return

        while self.scheduled_list_layout.count():
            item = self.scheduled_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if self.selected_weekday is None:
            selected = self.calendar.selectedDate().toString("yyyy-MM-dd")
            entries = [
                item for item in self.scheduled_todos
                if item["date"] == selected
            ]
            delete_callback = self.remove_scheduled_todo
        else:
            entries = [
                item for item in self.weekly_todos
                if item["weekday"] == self.selected_weekday
            ]
            delete_callback = self.remove_weekly_todo

        self.scheduled_list_scroll.setVisible(bool(entries))
        scale = self.size_percent / 100
        row_height = max(30, int(38 * scale))

        for item in entries:
            self.scheduled_list_layout.addWidget(
                ScheduledTodoRow(item, row_height, delete_callback)
            )

        if entries:
            shown = min(len(entries), 4)
            self.scheduled_list_scroll.setFixedHeight(row_height * shown + 8)
            self.scheduled_list_scroll.setVerticalScrollBarPolicy(
                Qt.ScrollBarAlwaysOff
                if len(entries) <= 4
                else Qt.ScrollBarAsNeeded
            )

        self.reflow()
        QTimer.singleShot(0, self.reflow)

    def remove_scheduled_todo(self, todo):
        if not self.confirm_calendar_delete(todo["text"]):
            return
        self.scheduled_todos = [
            item for item in self.scheduled_todos
            if item["id"] != todo["id"]
        ]
        save_json_list(SCHEDULE_FILE, self.scheduled_todos)
        self.todos = [
            item for item in self.todos
            if item.get("scheduled_id") != todo["id"]
        ]
        self.save_todos()
        self.refresh_scheduled_todos()

    def remove_weekly_todo(self, todo):
        if not self.confirm_calendar_delete(todo["text"]):
            return
        self.weekly_todos = [
            item for item in self.weekly_todos
            if item["id"] != todo["id"]
        ]
        save_json_list(WEEKLY_FILE, self.weekly_todos)
        self.todos = [
            item for item in self.todos
            if item.get("weekly_id") != todo["id"]
        ]
        self.save_todos()
        self.refresh_scheduled_todos()

    def confirm_calendar_delete(self, text):
        dialog = DeleteConfirmDialog(
            text,
            self.dark_mode,
            self.calendar_add_button.size(),
            self,
        )
        dialog.adjustSize()
        center = self.mapToGlobal(self.rect().center())
        dialog.move(center - dialog.rect().center())
        return dialog.exec() == QDialog.Accepted

    def select_weekday(self, weekday):
        self.selected_weekday = weekday
        self.calendar.show_date_selection = False
        for number, button in self.weekday_buttons.items():
            button.setChecked(number == weekday)
        self.update_weekday_buttons()
        names = {1: "월", 2: "화", 3: "수", 4: "목", 5: "금", 6: "토", 7: "일"}
        self.schedule_input.setPlaceholderText(
            f"매주 {names[weekday]}요일에 할 일을 입력하세요"
        )
        self.calendar_add_button.setText("추가")
        self.calendar.update()
        self.refresh_scheduled_todos()

    def select_calendar_date(self):
        # 날짜를 고르면 다시 날짜별 할 일 모드가 됩니다.
        self.selected_weekday = None
        self.calendar.show_date_selection = True
        for button in self.weekday_buttons.values():
            button.setChecked(False)
        self.update_weekday_buttons()
        self.schedule_input.setPlaceholderText("선택한 날짜에 할 일을 추가하세요")
        self.calendar_add_button.setText("추가")
        self.calendar.update()
        self.refresh_scheduled_todos()

    def update_weekday_buttons(self):
        if not hasattr(self, "weekday_buttons"):
            return
        for day, button in self.weekday_buttons.items():
            if button.isChecked():
                button.setStyleSheet(
                    "background: #7dd3fc; color: #17324a; border-radius: 10px; padding: 2px;"
                )
            else:
                if day == 6:
                    color = "#4285f4"
                elif day == 7:
                    color = "#ef6262"
                else:
                    color = "#ffffff" if self.dark_mode else "#64748b"
                button.setStyleSheet(
                    f"background: transparent; color: {color}; border: none; "
                    "border-radius: 10px; padding: 2px;"
                )

    def add_weekly_todo(self):
        self.add_scheduled_todo()

    def update_calendar_title(self, year, month):
        self.calendar_title.setText(f"{year}년 {month}월")

    def shift_month(self, delta):
        year, month = self.calendar.yearShown(), self.calendar.monthShown() + delta
        if month == 0:
            year, month = year - 1, 12
        elif month == 13:
            year, month = year + 1, 1
        self.calendar.setCurrentPage(year, month)
