from datetime import date

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog

from config.constants import BASE_WIDTH
from data.storage import load_today_todos, save_todos
from ui.dialogs import DeleteConfirmDialog
from ui.rows import TodoRow


class TodoFeatureMixin:
    def load_today_todos(self):
        return load_today_todos(self.scheduled_todos, self.weekly_todos)

    def reset_todos_on_new_day(self):
        """Refresh the in-memory list after midnight while the app stays open."""
        if date.today() == self.todo_date:
            return
        self.todo_date = date.today()
        self.todos = self.load_today_todos()
        self.save_todos()
        if not self.calendar_mode:
            self.refresh_todos()

    def save_todos(self):
        save_todos(self.todos)

    def refresh_todos(self):
        if self.calendar_mode:
            return

        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        completed = bool(self.todos) and all(todo["completed"] for todo in self.todos)
        if completed:
            self.record_completion_and_get_streak()
        else:
            self.remove_today_completion_record()

        streak = self.get_display_streak()
        show_completed_streak = completed and streak >= 2
        self.header.set_streak_emphasis(show_completed_streak)
        self.streak_label.setVisible(streak >= 2)

        if streak >= 2:
            suffix = "달성" if show_completed_streak else "달성 중"
            self.streak_label.setText(f"🔥{streak}일 연속 {suffix}🔥")

        if show_completed_streak:
            scale = self.size_percent / 100
            self.streak_label.setStyleSheet(
                f"color: #f59e0b; font-size: {max(21, int(26 * scale))}px; "
                "font-weight: 800; padding: 0;"
            )
        else:
            self.streak_label.setStyleSheet("")

        self.complete_label.setVisible(completed and not show_completed_streak)
        self.list_scroll.setVisible(bool(self.todos) and not completed)
        self.arrange_daily_widgets(completed)

        if not completed:
            scale = self.size_percent / 100
            height = max(30, int(38 * scale))
            for todo in sorted(self.todos, key=lambda item: item["completed"]):
                self.list_layout.addWidget(
                    TodoRow(
                        todo,
                        height,
                        self.dark_mode,
                        self.todo_changed,
                        self.remove_todo,
                    )
                )

            if self.todos:
                shown = min(len(self.todos), 5)
                self.list_scroll.setFixedHeight(height * shown + 8)
                self.list_scroll.setVerticalScrollBarPolicy(
                    Qt.ScrollBarAlwaysOff
                    if len(self.todos) <= 5
                    else Qt.ScrollBarAsNeeded
                )

        self.reflow()
        QTimer.singleShot(0, self.reflow)

    def arrange_daily_widgets(self, completed):
        """Put the input below the completion message only on a completed day."""
        for widget in (self.input_row, self.complete_label, self.list_scroll):
            self.main_layout.removeWidget(widget)

        calendar_index = self.main_layout.indexOf(self.calendar_panel)
        if completed:
            ordered = (self.complete_label, self.input_row, self.list_scroll)
        else:
            ordered = (self.input_row, self.complete_label, self.list_scroll)

        for offset, widget in enumerate(ordered):
            self.main_layout.insertWidget(calendar_index + offset, widget)

    def add_todo(self):
        text = self.input.text().strip()
        if text:
            self.todos.append(
                {"id": self.new_id(), "text": text, "completed": False}
            )
            self.input.clear()
            self.save_todos()
            self.refresh_todos()

    def todo_changed(self):
        self.save_todos()
        self.refresh_todos()

    def remove_todo(self, todo):
        dialog = DeleteConfirmDialog(
            todo["text"],
            self.dark_mode,
            self.add_button.size(),
            self,
        )
        dialog.adjustSize()
        center = self.mapToGlobal(self.rect().center())
        dialog.move(center - dialog.rect().center())
        if dialog.exec() != QDialog.Accepted:
            return
        self.todos.remove(todo)
        self.save_todos()
        self.refresh_todos()
