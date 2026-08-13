from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QWidget


class ThemedCheckBox(QCheckBox):
    """Theme-aware checkbox drawn consistently on Windows."""

    def __init__(self, text, dark_mode_provider, parent=None):
        super().__init__(text, parent)
        self.dark_mode_provider = dark_mode_provider
        self.text_color = None
        self.mark_color = None
        self.stateChanged.connect(lambda _: self.update())

    def set_text_color(self, color):
        self.text_color = color
        self.update()

    def set_mark_color(self, color):
        self.mark_color = color
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        dark_mode = self.dark_mode_provider()

        indicator = QRect(1, (self.height() - 17) // 2, 17, 17)
        text_rect = self.rect().adjusted(25, 0, 0, 0)

        box_color = QColor("#ffffff" if dark_mode else "#64748b")
        default_mark = QColor("#7dd3fc" if dark_mode else "#4f46e5")
        mark_color = QColor(self.mark_color) if self.mark_color else default_mark

        if self.isChecked():
            check_font = QFont("Segoe UI Symbol")
            check_font.setPointSize(12)
            check_font.setBold(True)
            check_font.setStrikeOut(False)
            painter.setFont(check_font)
            painter.setPen(mark_color)
            painter.drawText(indicator.adjusted(0, -1, 0, 0), Qt.AlignCenter, "✓")
        else:
            painter.setPen(QPen(box_color, 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(indicator, 4, 4)

        color = self.text_color or ("#ffffff" if dark_mode else "#222222")
        painter.setFont(self.font())
        painter.setPen(QColor(color))
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, self.text())

    def hitButton(self, position):
        """Only the drawn square, not the task text, can toggle this box."""
        indicator = QRect(1, (self.height() - 17) // 2, 17, 17)
        return indicator.contains(position)


class BackArrowButton(QPushButton):
    """A compact, light back arrow matching the reference proportion."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.dark_mode = False
        self.setCursor(Qt.PointingHandCursor)

    def set_dark_mode(self, dark_mode):
        self.dark_mode = dark_mode
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        color = QColor("#ffffff" if self.dark_mode else "#171717")
        pen = QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)

        middle_y = self.height() // 2
        point_x = 7
        painter.drawLine(QPoint(point_x, middle_y), QPoint(22, middle_y))
        painter.drawLine(QPoint(point_x, middle_y), QPoint(13, middle_y - 6))
        painter.drawLine(QPoint(point_x, middle_y), QPoint(13, middle_y + 6))


class CenteredHeader(QWidget):
    """Header whose center label stays centered even when back is shown."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(30)

        self.back_button = BackArrowButton(self)
        self.back_button.setObjectName("calendarBackButton")
        self.back_button.setFixedSize(30, 30)
        self.back_button.hide()

        self.streak_label = QLabel(self)
        self.streak_label.setObjectName("streakLabel")
        self.streak_label.setAlignment(Qt.AlignCenter)
        self.streak_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.streak_label.hide()

        self.settings_button = QPushButton("⚙", self)
        self.settings_button.setObjectName("settingsButton")
        self.settings_button.setFixedSize(30, 30)

    def set_streak_emphasis(self, emphasized):
        """Give the completed-streak message its own generous header space."""
        self.setFixedHeight(54 if emphasized else 30)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        height = self.height()
        button_y = 0
        self.back_button.move(0, button_y)
        self.settings_button.move(max(0, self.width() - 30), button_y)
        self.streak_label.setGeometry(0, 0, self.width(), height)
