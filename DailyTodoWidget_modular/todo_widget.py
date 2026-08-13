import sys
import uuid
from datetime import date

from PySide6.QtCore import QEvent, QPoint, QTimer, QLocale, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QCalendarWidget,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from config.constants import (
    APP_DIR,
    BASE_WIDTH,
    CONFIG_FILE,
    SCHEDULE_FILE,
    WEEKLY_FILE,
)
from data.config import load_config as load_config_file, save_config as save_config_file
from data.storage import load_json_list
from features.schedule import ScheduleFeatureMixin
from features.streak import StreakFeatureMixin
from features.todo import TodoFeatureMixin
from ui.calendar import CuteCalendar
from ui.widgets import CenteredHeader, ThemedCheckBox


class TodoWidget(TodoFeatureMixin, ScheduleFeatureMixin, StreakFeatureMixin, QWidget):
    def __init__(self):
        super().__init__()
        APP_DIR.mkdir(parents=True, exist_ok=True)
        self.dragging = False
        self.drag_position = QPoint()
        self.is_ready = False
        self.calendar_mode = False
        self.selected_weekday = None

        self.config = self.load_config()
        self.dark_mode = self.config["dark_mode"]
        self.size_percent = self.config["size_percent"]
        self.background_opacity = self.config["opacity"]
        self.scheduled_todos = load_json_list(SCHEDULE_FILE)
        self.weekly_todos = load_json_list(WEEKLY_FILE)
        self.todos = self.load_today_todos()
        self.todo_date = date.today()

        self.setObjectName("root")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.make_ui()
        self.apply_style()
        self.apply_config()
        QApplication.instance().installEventFilter(self)
        self.is_ready = True
        self.refresh_todos()
        self.save_todos()

        self.day_change_timer = QTimer(self)
        self.day_change_timer.setInterval(60_000)
        self.day_change_timer.timeout.connect(self.reset_todos_on_new_day)
        self.day_change_timer.start()

    # ----- UI -----
    def make_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(14, 12, 14, 14)
        self.main_layout.setSpacing(8)

        self.header = CenteredHeader()
        self.back_button = self.header.back_button
        self.back_button.clicked.connect(self.go_back)
        self.streak_label = self.header.streak_label
        self.settings_button = self.header.settings_button
        self.settings_button.clicked.connect(self.toggle_settings)
        self.main_layout.addWidget(self.header)

        self.make_settings_panel()
        self.make_daily_panel()
        self.make_calendar_panel()
        self.main_layout.addWidget(self.calendar_panel)

    def make_settings_panel(self):
        self.settings_panel = QWidget()
        layout = QVBoxLayout(self.settings_panel)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(5)

        self.lock_checkbox = ThemedCheckBox("위치 고정", lambda: self.dark_mode)
        self.lock_checkbox.setChecked(self.config["position_locked"])
        self.lock_checkbox.stateChanged.connect(self.save_config)
        self.dark_checkbox = ThemedCheckBox("다크 모드", lambda: self.dark_mode)
        self.dark_checkbox.setChecked(self.dark_mode)
        self.dark_checkbox.stateChanged.connect(self.change_dark_mode)
        layout.addWidget(self.lock_checkbox)
        layout.addWidget(self.dark_checkbox)
        layout.addWidget(QLabel("위젯 크기"))

        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(65, 150)
        self.size_slider.setValue(self.size_percent)
        self.size_slider.valueChanged.connect(self.change_size)
        layout.addWidget(self.size_slider)
        layout.addWidget(QLabel("배경 투명도"))

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(self.background_opacity)
        self.opacity_slider.valueChanged.connect(self.change_opacity)
        layout.addWidget(self.opacity_slider)

        close_button = QPushButton("위젯 닫기")
        close_button.setObjectName("closeButton")
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button)

        calendar_button = QPushButton("날짜별 할 일 추가")
        calendar_button.clicked.connect(self.enter_calendar)
        layout.addWidget(calendar_button)

        self.settings_panel.hide()
        self.main_layout.addWidget(self.settings_panel)

    def make_daily_panel(self):
        self.input_row = QWidget()
        input_layout = QHBoxLayout(self.input_row)
        input_layout.setContentsMargins(0, 0, 0, 0)
        self.input = QLineEdit()
        self.input.setObjectName("todoInput")
        self.input.setPlaceholderText("새 할 일을 입력하세요")
        self.input.returnPressed.connect(self.add_todo)
        self.add_button = QPushButton("추가")
        self.add_button.setObjectName("todoAddButton")
        self.add_button.clicked.connect(self.add_todo)
        input_layout.addWidget(self.input, 1)
        input_layout.addWidget(self.add_button)
        self.main_layout.addWidget(self.input_row)

        self.complete_label = QLabel("오늘 할 일 완료")
        self.complete_label.setObjectName("completeMessage")
        self.complete_label.setAlignment(Qt.AlignCenter)
        self.complete_label.hide()
        self.main_layout.addWidget(self.complete_label)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(2)
        self.list_scroll = QScrollArea()
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setWidget(self.list_container)
        self.list_scroll.hide()
        self.main_layout.addWidget(self.list_scroll)

    def make_calendar_panel(self):
        self.calendar_panel = QWidget()
        self.calendar_panel.hide()
        layout = QVBoxLayout(self.calendar_panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header = QWidget()
        header.setObjectName("calendarHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(4, 2, 4, 2)
        previous = QPushButton("‹")
        previous.setObjectName("calendarMoveButton")
        previous.clicked.connect(lambda: self.shift_month(-1))
        next_button = QPushButton("›")
        next_button.setObjectName("calendarMoveButton")
        next_button.clicked.connect(lambda: self.shift_month(1))
        self.calendar_title = QLabel()
        self.calendar_title.setObjectName("calendarTitle")
        self.calendar_title.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(previous)
        header_layout.addStretch()
        header_layout.addWidget(self.calendar_title)
        header_layout.addStretch()
        header_layout.addWidget(next_button)
        layout.addWidget(header)

        self.weekday_bar = QWidget()
        self.weekday_bar.setObjectName("calendarWeekdayBar")
        weekday_row = QHBoxLayout(self.weekday_bar)
        weekday_row.setContentsMargins(0, 0, 0, 0)
        weekday_row.setSpacing(2)
        self.weekday_buttons = {}
        weekday_order = [(7, "일"), (1, "월"), (2, "화"), (3, "수"), (4, "목"), (5, "금"), (6, "토")]
        for number, name in weekday_order:
            button = QPushButton(name)
            button.setObjectName("calendarWeekdayButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked, day=number: self.select_weekday(day))
            self.weekday_buttons[number] = button
            weekday_row.addWidget(button)
        layout.addWidget(self.weekday_bar)

        self.calendar = CuteCalendar(lambda: self.dark_mode, lambda: self.background_opacity)
        self.calendar.setLocale(QLocale(QLocale.Korean, QLocale.SouthKorea))
        self.calendar.currentPageChanged.connect(self.update_calendar_title)
        self.calendar.selectionChanged.connect(self.select_calendar_date)
        self.update_calendar_title(self.calendar.yearShown(), self.calendar.monthShown())
        layout.addWidget(self.calendar)

        self.schedule_input = QLineEdit()
        self.schedule_input.setObjectName("todoInput")
        self.schedule_input.setPlaceholderText("선택한 날짜에 할 일을 추가하세요")
        self.schedule_input.returnPressed.connect(self.add_scheduled_todo)
        self.calendar_add_button = QPushButton("추가")
        self.calendar_add_button.setObjectName("todoAddButton")
        self.calendar_add_button.clicked.connect(self.add_scheduled_todo)
        schedule_input_row = QWidget()
        schedule_input_layout = QHBoxLayout(schedule_input_row)
        schedule_input_layout.setContentsMargins(0, 0, 0, 0)
        schedule_input_layout.addWidget(self.schedule_input, 1)
        schedule_input_layout.addWidget(self.calendar_add_button)
        layout.addWidget(schedule_input_row)

        self.scheduled_list_container = QWidget()
        self.scheduled_list_layout = QVBoxLayout(self.scheduled_list_container)
        self.scheduled_list_layout.setContentsMargins(0, 0, 0, 0)
        self.scheduled_list_layout.setSpacing(2)
        self.scheduled_list_scroll = QScrollArea()
        self.scheduled_list_scroll.setWidgetResizable(True)
        self.scheduled_list_scroll.setWidget(self.scheduled_list_container)
        self.scheduled_list_scroll.hide()
        layout.addWidget(self.scheduled_list_scroll)
        self.refresh_scheduled_todos()

    # ----- Visuals -----
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        alpha = max(1, int(255 * self.background_opacity / 100))
        painter.setPen(Qt.NoPen)
        painter.setBrush(
            QColor(0, 0, 0, alpha)
            if self.dark_mode
            else QColor(248, 249, 252, alpha)
        )
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 16, 16)

    def apply_style(self):
        scale = self.size_percent / 100
        self.back_button.set_dark_mode(self.dark_mode)
        text = "#ffffff" if self.dark_mode else "#222222"
        input_bg = "#000000" if self.dark_mode else "#ffffff"
        border = "#555555" if self.dark_mode else "#d6d9e0"
        font_size = max(9, int(14 * scale))
        padding = max(4, int(8 * scale))
        min_height = max(24, int(34 * scale))
        self.main_layout.setContentsMargins(
            max(7, int(14 * scale)),
            max(6, int(12 * scale)),
            max(7, int(14 * scale)),
            max(7, int(14 * scale)),
        )
        self.setStyleSheet(f"""
            QWidget {{ background: transparent; color: {text}; font-family: 'Segoe UI Rounded', 'Malgun Gothic'; font-size: {font_size}px; font-weight: 600; }}
            QLineEdit {{ background: {input_bg}; color: {text}; border: 1px solid {border}; border-radius: 8px; padding: {padding}px; min-height: {min_height}px; }}
            QPushButton {{ background: #4f46e5; color: white; border: none; border-radius: 8px; padding: {padding}px; min-height: {min_height}px; }}
            QLineEdit#todoInput, QPushButton#todoAddButton {{ padding: {max(3, int(5 * scale))}px; min-height: {max(22, int(26 * scale))}px; }}
            QPushButton:hover {{ background: #4338ca; }}
            QPushButton#settingsButton {{ background: transparent; color: {text}; font-size: 18px; padding: 0; min-height: 0; }}
            QPushButton#deleteButton {{ background: transparent; color: #888888; font-size: 18px; padding: 0; min-height: 0; }}
            QPushButton#closeButton {{ background: #64748b; }}
            QPushButton#calendarBackButton {{ background: transparent; border: none; padding: 0; min-height: 0; }}
            QLabel#completeMessage {{ color: #4f46e5; font-size: {max(13, int(20 * scale))}px; font-weight: 700; }}
            QLabel#streakLabel {{ color: #f59e0b; font-size: {max(10, int(13 * scale))}px; font-weight: 700; padding: 2px; }}
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{ background: transparent; width: 7px; }}
            QScrollBar::handle:vertical {{ background: #64748b; border-radius: 3px; min-height: 28px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """)
        if hasattr(self, "calendar"):
            self.apply_calendar_style()
        if hasattr(self, "add_button"):
            button_width = max(42, int(50 * scale))
            self.add_button.setFixedWidth(button_width)
            if hasattr(self, "calendar_add_button"):
                self.calendar_add_button.setFixedWidth(button_width)
        self.update_weekday_buttons()
        self.update()

    def apply_calendar_style(self):
        text = "#ffffff" if self.dark_mode else "#333333"
        self.calendar.setStyleSheet(f"""
            QCalendarWidget {{ background: transparent; color: {text}; border: none; }}
            QCalendarWidget QWidget {{ background: transparent; }}
            QCalendarWidget QHeaderView::section {{ background: transparent; border: none; font-weight: bold; padding: 5px; }}
            QCalendarWidget QAbstractItemView {{ background: transparent; color: transparent; selection-color: transparent; selection-background-color: transparent; outline: none; }}
            QCalendarWidget QAbstractItemView::item:selected, QCalendarWidget QAbstractItemView::item:focus {{ background: transparent; border: 0px; outline: 0px; }}
            QCalendarWidget QTableView::item:selected, QCalendarWidget QTableView::item:focus {{ background-color: transparent; border: 0px; outline: 0px; }}
        """)
        self.weekday_bar.setStyleSheet("border: none;")
        self.calendar_title.setStyleSheet(
            f"color: {text}; font-size: 18px; font-weight: bold;"
        )
        for button in self.calendar_panel.findChildren(QPushButton, "calendarMoveButton"):
            button.setStyleSheet(
                f"background: transparent; color: {text}; border: none; font-size: 28px; min-height: 0;"
            )
        self.calendar.update()

    # ----- View state -----
    def reflow(self):
        self.main_layout.invalidate()
        self.main_layout.activate()
        width = int(BASE_WIDTH * self.size_percent / 100)
        required = self.main_layout.sizeHint().height()
        self.setFixedSize(
            width,
            max(int(150 * self.size_percent / 100), required),
        )

    def enter_calendar(self):
        self.calendar_mode = True
        self.settings_panel.hide()
        self.input_row.hide()
        self.complete_label.hide()
        self.list_scroll.hide()
        self.calendar_panel.show()
        self.back_button.show()
        self.refresh_scheduled_todos()
        self.reflow()
        QTimer.singleShot(0, self.reflow)

    def exit_calendar(self):
        self.calendar_mode = False
        self.calendar_panel.hide()
        self.back_button.hide()
        self.settings_panel.hide()
        self.input_row.show()
        self.refresh_todos()

    def go_back(self):
        """Close settings first; otherwise leave the calendar."""
        if not self.calendar_mode:
            self.settings_panel.hide()
            self.back_button.hide()
            self.refresh_todos()
            return
        if self.settings_panel.isVisible():
            self.settings_panel.hide()
            self.calendar_panel.show()
            self.reflow()
            QTimer.singleShot(0, self.reflow)
            return
        if self.calendar_mode:
            self.exit_calendar()

    def toggle_settings(self):
        if self.calendar_mode:
            if self.settings_panel.isVisible():
                self.settings_panel.hide()
                self.calendar_panel.show()
            else:
                self.calendar_panel.hide()
                self.settings_panel.show()
            self.reflow()
            QTimer.singleShot(0, self.reflow)
            return
        self.settings_panel.setVisible(not self.settings_panel.isVisible())
        self.back_button.setVisible(self.settings_panel.isVisible())
        self.reflow()
        QTimer.singleShot(0, self.reflow)

    # ----- Configuration -----
    def load_config(self):
        return load_config_file()

    def apply_config(self):
        if self.config["x"] is not None and self.config["y"] is not None:
            self.move(self.config["x"], self.config["y"])

    def save_config(self):
        if not self.is_ready:
            return
        self.config.update({
            "position_locked": self.lock_checkbox.isChecked(),
            "size_percent": self.size_percent,
            "opacity": self.background_opacity,
            "dark_mode": self.dark_mode,
            "x": self.x(),
            "y": self.y(),
        })
        save_config_file(self.config)

    def change_size(self, percent):
        self.size_percent = percent
        self.apply_style()
        if self.is_ready:
            if not self.calendar_mode:
                self.refresh_todos()
            self.reflow()
            QTimer.singleShot(0, self.reflow)
        self.save_config()

    def change_opacity(self, opacity):
        self.background_opacity = opacity
        if hasattr(self, "calendar"):
            self.calendar.update()
        self.update()
        self.save_config()

    def change_dark_mode(self):
        self.dark_mode = self.dark_checkbox.isChecked()
        self.lock_checkbox.set_text_color("#ffffff" if self.dark_mode else "#222222")
        self.dark_checkbox.set_text_color("#ffffff" if self.dark_mode else "#222222")
        self.apply_style()
        if not self.calendar_mode:
            self.refresh_todos()
        self.save_config()

    # ----- Utility -----
    def new_id(self):
        return str(uuid.uuid4())

    # ----- Move widget -----
    def eventFilter(self, watched, event):
        if not isinstance(watched, QWidget) or (
            not self.isAncestorOf(watched) and watched is not self
        ):
            return super().eventFilter(watched, event)

        current = watched
        while isinstance(current, QWidget):
            if isinstance(
                current,
                (QPushButton, QCheckBox, QLineEdit, QSlider, QScrollArea, QCalendarWidget),
            ):
                return super().eventFilter(watched, event)
            if current is self:
                break
            current = current.parentWidget()

        if self.lock_checkbox.isChecked():
            return super().eventFilter(watched, event)

        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_position = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
        elif (
            event.type() == QEvent.MouseMove
            and self.dragging
            and event.buttons() & Qt.LeftButton
        ):
            self.move(event.globalPosition().toPoint() - self.drag_position)
        elif event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
            self.dragging = False
            self.save_config()

        return super().eventFilter(watched, event)

    def closeEvent(self, event):
        self.save_config()
        event.accept()
