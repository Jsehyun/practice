from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class DeleteConfirmDialog(QDialog):
    """Small confirmation dialog styled to look like the todo widget."""

    def __init__(self, todo_text, dark_mode, button_size, parent=None):
        super().__init__(parent)
        self.dark_mode = dark_mode
        self.button_width = button_size.width()
        self.button_height = button_size.height()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 15, 20, 14)
        layout.setSpacing(10)

        question = QLabel(f'"{todo_text}"을 삭제하겠습니까?')
        question.setObjectName("dialogQuestion")
        question.setWordWrap(True)
        question.setAlignment(Qt.AlignCenter)
        layout.addWidget(question)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("취소")
        cancel.setObjectName("dialogCancel")
        cancel.setFixedSize(self.button_width, self.button_height)
        cancel.clicked.connect(self.reject)
        delete = QPushButton("삭제")
        delete.setObjectName("dialogDelete")
        delete.setFixedSize(self.button_width, self.button_height)
        delete.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(delete)
        layout.addLayout(buttons)

        text = "#ffffff" if dark_mode else "#222222"
        panel = "#20212b" if dark_mode else "#eef2ff"
        border = "#818cf8" if dark_mode else "#6366f1"
        self.setStyleSheet(f"""
            QDialog {{ background: transparent; border: none; }}
            QLabel {{ background: transparent; color: {text}; font-family: 'Segoe UI Rounded', 'Malgun Gothic'; font-weight: 600; }}
            QLabel#dialogQuestion {{ font-size: 13px; }}
            QPushButton {{ color: white; border: none; border-radius: 8px; font-weight: 700; }}
            QPushButton#dialogCancel {{ background: #64748b; min-width: {self.button_width}px; max-width: {self.button_width}px; min-height: {self.button_height}px; max-height: {self.button_height}px; padding: 0; }}
            QPushButton#dialogDelete {{ background: #4f46e5; min-width: {self.button_width}px; max-width: {self.button_width}px; min-height: {self.button_height}px; max-height: {self.button_height}px; padding: 0; }}
            QPushButton#dialogDelete:hover {{ background: #4338ca; }}
        """)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#818cf8" if self.dark_mode else "#6366f1"), 2))
        painter.setBrush(QColor("#20212b" if self.dark_mode else "#eef2ff"))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -2, -2), 14, 14)
