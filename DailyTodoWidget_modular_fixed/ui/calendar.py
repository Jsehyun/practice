try:
    import holidays
except ImportError:
    holidays = None

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QCalendarWidget


class CuteCalendar(QCalendarWidget):
    """Calendar with its own cells, avoiding the native selection artifacts."""

    def __init__(self, dark_mode_provider, opacity_provider, parent=None):
        super().__init__(parent)
        self.dark_mode_provider = dark_mode_provider
        self.opacity_provider = opacity_provider
        self.holiday_cache = {}
        self.show_date_selection = True
        self.setNavigationBarVisible(False)
        self.setGridVisible(False)
        self.setFocusPolicy(Qt.NoFocus)
        self.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.setHorizontalHeaderFormat(QCalendarWidget.NoHorizontalHeader)

    def is_holiday(self, calendar_date):
        if holidays is None:
            return False
        year = calendar_date.year()
        if year not in self.holiday_cache:
            self.holiday_cache[year] = holidays.KR(years=[year])
        return calendar_date.toPython() in self.holiday_cache[year]

    def paintCell(self, painter, rect, calendar_date):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        alpha = max(1, int(255 * self.opacity_provider() / 100))
        calendar_background = (
            QColor(0, 0, 0, alpha)
            if self.dark_mode_provider()
            else QColor(248, 249, 252, alpha)
        )
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(rect, calendar_background)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        dark = self.dark_mode_provider()
        current_month = (
            calendar_date.year() == self.yearShown()
            and calendar_date.month() == self.monthShown()
        )
        selected = self.show_date_selection and calendar_date == self.selectedDate()
        weekday = calendar_date.dayOfWeek()

        if not current_month:
            painter.restore()
            return
        if self.is_holiday(calendar_date) or weekday == 7:
            color = QColor("#ef6262")
        elif weekday == 6:
            color = QColor("#4285f4")
        else:
            color = QColor("#ffffff" if dark else "#333333")

        if selected:
            size = min(26, min(rect.width(), rect.height()) - 2)
            circle = QRect(
                rect.center().x() - size // 2,
                rect.center().y() - size // 2,
                size,
                size,
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#7dd3fc"))
            painter.drawEllipse(circle)
            color = QColor("#17324a")

        font = QFont("Segoe UI Rounded")
        font.setPointSize(11)
        font.setBold(selected)
        painter.setFont(font)
        painter.setPen(color)
        painter.drawText(rect, Qt.AlignCenter, str(calendar_date.day()))
        painter.restore()

    def mousePressEvent(self, event):
        self._page_before_click = (self.yearShown(), self.monthShown())
        self._date_before_click = self.selectedDate()
        super().mousePressEvent(event)
        self.restore_page_after_blank_click()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self.restore_page_after_blank_click()

    def restore_page_after_blank_click(self):
        """Ignore clicks on hidden dates belonging to the adjacent month."""
        if not hasattr(self, "_page_before_click"):
            return
        old_year, old_month = self._page_before_click
        if (self.yearShown(), self.monthShown()) == (old_year, old_month):
            return
        self.blockSignals(True)
        self.setSelectedDate(self._date_before_click)
        self.blockSignals(False)
        self.setCurrentPage(old_year, old_month)
