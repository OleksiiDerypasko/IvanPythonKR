"""
ui/dialogs.py

Стандартні діалоги для GUI-застосунку:

    - show_error     – повідомлення про помилку
    - show_info      – інформаційне повідомлення
    - show_about     – вікно "Про програму"
    - show_summary   – діалог зі зведеною таблицею ResultsSummary
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QMessageBox,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QDialogButtonBox,
    QHeaderView,   # <-- ДОДАНО
    QSizePolicy,
)

from core.results_summary import ResultsSummary
from .styles import MARGIN, SPACING, apply_table_style, apply_label_muted


# ---------------------------------------------------------------------------
# Простi діалоги: помилка / інформація / about
# ---------------------------------------------------------------------------


def show_error(parent: Optional[QWidget], message: str, title: str = "Помилка") -> None:
    """
    Показати діалог помилки з червоною іконкою.
    """
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Icon.Critical)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    dlg.setStandardButtons(QMessageBox.StandardButton.Ok)
    dlg.exec()


def show_info(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    Показати інформаційний діалог (з синьою "i").
    """
    dlg = QMessageBox(parent)
    dlg.setIcon(QMessageBox.Icon.Information)
    dlg.setWindowTitle(title)
    dlg.setText(message)
    dlg.setStandardButtons(QMessageBox.StandardButton.Ok)
    dlg.exec()


def show_about(parent: Optional[QWidget]) -> None:
    """
    Показати діалог "Про програму".
    """
    dlg = AboutDialog(parent)
    dlg.exec()


def _humanize_stop_reason(code: str | None) -> str:
    """
    Перетворити машинний код причини зупинки на людське пояснення.
    """
    if not code:
        return "Невідомо"

    mapping = {
        "step_norm": "Крок став досить малим (критерій норми кроку)",
        "f_change": "Зміна значення функції стала малою",
        "grad_norm": "Норма градієнта стала малою",
        "max_iter": "Досягнуто граничної кількості ітерацій",
        "nan": "Обчислення зупинено через некоректні значення (NaN/∞)",
        "user_stop": "Зупинено користувачем",
    }

    # Якщо код невідомий — все одно щось показати
    return mapping.get(code, f"Інша причина ({code})")


# ---------------------------------------------------------------------------
# Діалог зі зведеною таблицею ResultsSummary
# ---------------------------------------------------------------------------


class SummaryDialog(QDialog):
    """
    Діалог, що показує зведену таблицю результатів для всіх методів
    (ResultsSummary).
    """

    def __init__(self, parent: Optional[QWidget], summary: ResultsSummary) -> None:
        super().__init__(parent)
        self.summary = summary

        self.setWindowTitle("Зведена таблиця результатів")
        self.setModal(True)
        self.resize(800, 400)

        self._build_ui()
        self._populate()

    # ------------------------- UI -------------------------

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(SPACING)

        self.label_title = QLabel(
            "Результати мінімізації для всіх методів\n"
            "(обрана функція та однакові стартові умови)",
            self,
        )
        self.label_title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label_title.setWordWrap(True)

        self.table = QTableWidget(self)
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            [
                "Метод",
                "f*",
                "x*",
                "Ітерацій",
                "Виклики f",
                "Виклики grad",
                "Виклики hess",
                "Причина зупинки",
            ]
        )
        apply_table_style(self.table)

        # --- ГОЛОВНЕ: дозволь користувачу розширювати колонки мишкою ---
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok,
            orientation=Qt.Orientation.Horizontal,
            parent=self,
        )
        buttons.accepted.connect(self.accept)

        layout.addWidget(self.label_title)
        layout.addWidget(self.table)
        layout.addWidget(buttons)

    # --------------------- Заповнення даних ---------------------

    def _populate(self) -> None:
        """
        Заповнити таблицю даними з ResultsSummary.

        Очікується, що summary.as_rows() повертає список словників:
            {
                "method_name": str,
                "f_star": float,
                "x_star": np.ndarray | list | tuple,
                "n_iter": int,
                "func_evals": int,
                "grad_evals": int,
                "hess_evals": int,
                "stopped_by": str,
            }
        """
        rows: list[dict[str, Any]] = self.summary.as_rows()
        self.table.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):
            method_name = row.get("method_name", row.get("method", ""))
            f_star = row.get("f_star", None)
            x_star = row.get("x_star", None)
            n_iter = row.get("n_iter", None)
            func_evals = row.get("func_evals", None)
            grad_evals = row.get("grad_evals", None)
            hess_evals = row.get("hess_evals", None)
            stopped_by = row.get("stopped_by", "")

            # x* форматуємо як [x1, x2, ...]
            if x_star is None:
                x_star_str = ""
            else:
                try:
                    xs = list(x_star)
                    x_star_str = "[" + ", ".join(f"{v:.4f}" for v in xs) + "]"
                except Exception:
                    x_star_str = str(x_star)

            def _item(val: Any) -> QTableWidgetItem:
                it = QTableWidgetItem(str(val))
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                return it

            self.table.setItem(row_idx, 0, _item(method_name))

            if f_star is None:
                self.table.setItem(row_idx, 1, _item(""))
            else:
                self.table.setItem(row_idx, 1, _item(f"{float(f_star):.6e}"))

            self.table.setItem(row_idx, 2, _item(x_star_str))
            self.table.setItem(
                row_idx, 3, _item("" if n_iter is None else n_iter)
            )
            self.table.setItem(
                row_idx, 4, _item("" if func_evals is None else func_evals)
            )
            self.table.setItem(
                row_idx, 5, _item("" if grad_evals is None else grad_evals)
            )
            self.table.setItem(
                row_idx, 6, _item("" if hess_evals is None else hess_evals)
            )
            stopped_text = _humanize_stop_reason(stopped_by)
            self.table.setItem(row_idx, 7, _item(stopped_text))


def show_summary(parent: Optional[QWidget], summary: ResultsSummary) -> None:
    """
    Зручна обгортка для показу SummaryDialog.
    """
    dlg = SummaryDialog(parent, summary)
    dlg.exec()


class AboutDialog(QDialog):
    """Мінімалістичний діалог "Про програму"."""

    def __init__(self, parent: Optional[QWidget]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Про програму")
        self.setModal(True)

        base_width = 720
        base_height = parent.height() if parent is not None else 640
        self.resize(base_width, base_height)
        self.setMinimumHeight(base_height)

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(SPACING)

        left_panel = QFrame(self)
        left_panel.setFrameShape(QFrame.Shape.NoFrame)
        left_panel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        left_panel.setMinimumWidth(380)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        left_layout.setSpacing(SPACING)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("<b>Мінімізація багатовимірних унімодальних функцій</b>", left_panel)
        title.setWordWrap(True)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        desc = QLabel(
            "Навчальний програмний продукт для дослідження методів мінімізації "
            "функцій двох змінних та візуалізації процесу пошуку мінімуму.",
            left_panel,
        )
        desc.setWordWrap(True)
        apply_label_muted(desc)

        methods = QLabel(
            "<p><b>Реалізовані методи:</b></p>"
            "<ul>"
            "<li>Метод Коші (градієнтний спуск)</li>"
            "<li>Метод Флетчера–Рівза</li>"
            "<li>Метод Полака–Ріб’єра</li>"
            "<li>Метод Ньютона</li>"
            "<li>Метод Нелдера–Міда</li>"
            "<li>Метод Хука–Дживса</li>"
            "</ul>"
            "<p>Застосунок показує таблицю ітерацій, графік f(k) та траєкторію на контурних рівнях цільової функції.</p>",
            left_panel,
        )
        methods.setWordWrap(True)

        version = QLabel("Версія: 1.0", left_panel)
        apply_label_muted(version)

        left_layout.addWidget(title)
        left_layout.addWidget(desc)
        left_layout.addWidget(methods)
        left_layout.addStretch(1)
        left_layout.addWidget(version)

        layout.addWidget(left_panel)
        layout.setStretch(0, 1)


def show_error_dialog(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    Сумісна з app.py обгортка навколо show_error
    з сигнатурою (parent, title, message).
    """
    show_error(parent, message=message, title=title)
