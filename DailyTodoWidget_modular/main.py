import sys

from PySide6.QtWidgets import QApplication

from todo_widget import TodoWidget


if __name__ == "__main__":
    app = QApplication(sys.argv)
    widget = TodoWidget()
    widget.show()
    sys.exit(app.exec())
