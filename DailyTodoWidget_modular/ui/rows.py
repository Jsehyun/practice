from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from ui.widgets import ThemedCheckBox


class TodoRow(QWidget):
    def __init__(self, todo, row_height, dark_mode, changed, deleted):
        super().__init__()
        self.todo = todo
        self.dark_mode = dark_mode
        self.changed = changed
        self.deleted = deleted
        self.setMinimumHeight(row_height)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        self.checkbox = ThemedCheckBox(todo["text"], lambda: self.dark_mode)
        self.checkbox.setChecked(todo["completed"])
        self.checkbox.stateChanged.connect(self.toggle)
        self.delete_button = QPushButton("×")
        self.delete_button.setObjectName("deleteButton")
        self.delete_button.setFixedWidth(max(24, row_height - 6))
        self.delete_button.clicked.connect(lambda: self.deleted(self.todo))
        layout.addWidget(self.checkbox, 1)
        layout.addWidget(self.delete_button)
        self.apply_state()

    def toggle(self):
        self.todo["completed"] = self.checkbox.isChecked()
        self.apply_state()
        self.changed()

    def apply_state(self):
        font = self.checkbox.font()
        font.setStrikeOut(self.todo["completed"])
        font.setWeight(QFont.DemiBold)
        self.checkbox.setFont(font)
        if self.todo["completed"]:
            color = "#a1a1aa" if self.dark_mode else "#8b8b8b"
            self.checkbox.set_mark_color(color)
        else:
            color = "#ffffff" if self.dark_mode else "#222222"
            self.checkbox.set_mark_color(None)
        self.checkbox.set_text_color(color)


class ScheduledTodoRow(QWidget):
    """A calendar task row with a delete button, without a completion checkbox."""

    def __init__(self, todo, row_height, deleted):
        super().__init__()
        self.todo = todo
        self.setMinimumHeight(row_height)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        self.label = QLabel(todo["text"])
        self.label.setWordWrap(True)
        self.delete_button = QPushButton("×")
        self.delete_button.setObjectName("deleteButton")
        self.delete_button.setFixedWidth(max(24, row_height - 6))
        self.delete_button.clicked.connect(lambda: deleted(todo))
        layout.addWidget(self.label, 1)
        layout.addWidget(self.delete_button)
