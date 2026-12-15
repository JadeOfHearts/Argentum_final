

# ─────────────────────────────────────────────────────────────────────────────
# Stdlib
# ─────────────────────────────────────────────────────────────────────────────
import math
import sys
import os
import re
import csv
import datetime
import traceback
import tempfile
import uuid
from decimal import Decimal

# ─────────────────────────────────────────────────────────────────────────────
# Third-party (non-graph)
# ─────────────────────────────────────────────────────────────────────────────
import sympy as sp

# ─────────────────────────────────────────────────────────────────────────────
# Graph libs
# ─────────────────────────────────────────────────────────────────────────────
import pyqtgraph as pg
import matplotlib
matplotlib.use("QtAgg")                        # use Qt backend (prevents GUI conflict)

# ─────────────────────────────────────────────────────────────────────────────
# PyQt6
# ─────────────────────────────────────────────────────────────────────────────
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget,
    QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QLabel, QComboBox, QTextEdit, QScrollArea, QFrame,
    QGridLayout, QDateEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QInputDialog,
    QMessageBox, QFileDialog, QListWidget, QTableView,
    QGroupBox, QStackedWidget, QSpinBox, QSplashScreen,
    QListWidgetItem, QSplitter, QMenu, QAbstractItemView, QAbstractItemDelegate, )
from PyQt6.QtCore import (
    Qt, pyqtSignal, QEvent, QTimer, QDateTime, QAbstractTableModel, QModelIndex, QPointF,
)
from PyQt6.QtGui import (
    QColor, QFont, QFontDatabase,
    QIcon, QShortcut, QKeySequence, QPixmap, QPainter, QPainterPath, QPen, QBrush, QPolygonF,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

# ─────────────────────────────────────────────────────────────────────────────
# Argentum's internal files
# ─────────────────────────────────────────────────────────────────────────────
from Main_files.utilities.utils import (DatabaseManager,
                                        ArgentumHighlighter, QuoteManager, symbol_conversion)
from Main_files.engine import FinancialEngine
from Aesthetics.Aesthetic import (themes)
from Main_files.graphs.graph_engine import GraphEngine

# ─────────────────────────────────────────────────────────────────────────────
# Theme  (must happen before any widget is created)
# ─────────────────────────────────────────────────────────────────────────────

def get_active_theme():
    db = DatabaseManager()
    name = db.get_setting("active_theme", "Argentum_Terminal_Dark")
    return themes.get(name, themes["Argentum_Terminal_Dark"])

active_theme = get_active_theme()
cp = active_theme["pallet"]
fs = active_theme["fonts"]
ts = active_theme["text"]
bd = active_theme["buttons"]
cb = active_theme["custom_buttons"]
el = active_theme["elements"]

# ─────────────────────────────────────────────────────────────────────────────
#  colour aliases for convenience (kept for legacy code in handlers)
# ─────────────────────────────────────────────────────────────────────────────
C_BLACK       = cp["C_BLACK"]
C_NAVY        = cp["C_NAVY"]
C_WHITE       = cp["C_WHITE"]
C_SLATE       = cp["C_SLATE"]
C_POLICE      = cp["C_POLICE"]
C_PURPLE      = cp["C_PURPLE"]
C_CYAN        = cp["C_CYAN"]
C_CRIMSON     = cp["C_CRIMSON"]
C_EMERALD     = cp["C_EMERALD"]
C_YELLOW      = cp["C_YELLOW"]
C_ORCHID      = cp["C_ORCHID"]
C_ROYAL_BLUE  = cp["C_ROYAL_BLUE"]
C_BOLD_CYAN   = cp["C_BOLD_CYAN"]
C_DIMMED      = cp["C_DIMMED"]
C_SOFT_RED    = cp["C_SOFT_RED"]
C_DARKER_BG   = cp["C_DARKER_BG"]
C_DARKEST_BG  = cp["C_DARKEST_BG"]

# ─────────────────────────────────────────────────────────────────────────────
# Global stylesheet
# ─────────────────────────────────────────────────────────────────────────────

def _build_global_style() -> str:
    return f"""
    QMainWindow {{ background-color: {el['window']['main_background']}; }}
    QWidget     {{ color: {cp['C_WHITE']}; font-family: {fs['primary']}; }}
    QTabWidget::pane {{
        border: 1px solid {el['window']['border_color']};
        background-color: {el['window']['content_background']};
    }}
    QTabBar::tab {{
        background: {el['tabs']['header_background']};
        padding: 10px 20px; margin-right: 2px;
        border-top-left-radius: {el['tabs']['border_radius']};
        border-top-right-radius: {el['tabs']['border_radius']};
    }}
    QTabBar::tab:selected {{
        background: {el['tabs']['header_selected_background']};
        border-bottom: 4px solid {el['tabs']['active_indicator_cyan']};
    }}
    QTabBar::tab:hover {{ background: {el['tabs']['header_hover_background']}; }}
    QLineEdit {{
        background-color: {el['inputs']['field_background']};
        border: {el['inputs']['field_border']};
        border-radius: {el['inputs']['field_border_radius']};
        padding: 8px;
        selection-background-color: {el['inputs']['selection_background']};
    }}
    QPushButton {{
        {bd['shaded']['normal']}
        border-radius: 8px; padding: 10px;
        font-family: {fs['primary']};
        {ts['bold']} {ts['uppercase']}
    }}
    QPushButton:hover   {{ {bd['shaded']['hover']}    }}
    QPushButton:pressed {{ {bd['shaded']['pressed']}  }}
    QPushButton#Destructive {{
        {cb['crimson']['shaded']['normal']}
        border-bottom: 3px solid {cb['crimson']['lower_border_shade']};
    }}
    QPushButton#Destructive:hover {{
        {cb['crimson']['shaded']['hover']}
        border-bottom: 3px solid {cb['crimson']['lower_border_shade']};
    }}
    QPushButton#Destructive:pressed {{ {cb['crimson']['shaded']['pressed']} }}
    QComboBox {{
        background-color: {el['inputs']['field_background']};
        border: {el['inputs']['field_border']};
        border-radius: {el['dropdowns']['border_radius']};
        padding: 5px;
    }}
    QComboBox::drop-down  {{ border: none; background: transparent; width: 30px; }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 5px solid {el['dropdowns']['arrow_color']};
        margin-right: 10px;
    }}
    QComboBox::down-arrow:hover {{ border-top: 5px solid {el['tabs']['active_indicator_cyan']}; }}
    QCalendarWidget QWidget#qt_calendar_navigationbar {{
        background-color: {el['window']['header_background']};
    }}
    QCalendarWidget QAbstractItemView {{
        background-color: {el['window']['content_background']};
        color: {cp['C_WHITE']};
        selection-background-color: {el['inputs']['selection_background']};
        selection-color: {cp['C_WHITE']};
        border: none; outline: none; font-size: 13px; padding: 5px;
    }}
    QCalendarWidget {{
        min-height: 400px; min-width: 450px;
        border: 2px solid {el['window']['border_color']};
        background-color: {el['window']['content_background']};
    }}
    QCalendarWidget QToolButton {{
        height: 30px; width: 80px; color: {cp['C_WHITE']};
        font-size: 14px; icon-size: 20px,20px;
        background-color: {cp['C_BG_1A1A1A']};
    }}
    QCalendarWidget QTableView {{ alternate-background-color: {cp['C_DARKER_BG']}; }}
    QTableWidget {{
        background-color: {cp['C_BLACK']};
        gridline-color: {cp['C_BORDER_222']};
        border: none;
        selection-background-color: {cp['C_BORDER_111']};
    }}
    QHeaderView::section {{
        background-color: {cp['C_BG_1A1A1A']}; color: {cp['C_WHITE']};
        padding: 5px; border: 1px solid {cp['C_BORDER_333']}; font-weight: bold;
    }}
    QTextEdit, QTableView, QListWidget {{
        background-color: {el['window']['content_background']};
        border: 1px solid {el['window']['border_color']};
        border-radius: 4px;
    }}
    QScrollBar:vertical {{
        background: {cp['C_NAVY']}; width: 12px; margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {cp['C_BORDER_333']}; min-height: 20px; border-radius: 6px;
    }}
    QScrollBar::handle:vertical:hover  {{
        background: {QColor(cp['C_BORDER_333']).lighter(130).name()};
    }}
    QScrollBar::handle:vertical:pressed {{
        background: {QColor(cp['C_BORDER_333']).darker(110).name()};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: {cp['C_NAVY']}; height: 12px; margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {cp['C_BORDER_333']}; min-width: 20px; border-radius: 6px;
    }}
    QScrollBar::add-page:vertical,  QScrollBar::sub-page:vertical,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: none;
    }}
    QSpinBox {{
        background-color: {el['inputs']['field_background']};
        border: {el['inputs']['field_border']};
        border-radius: 4px; padding: 4px;
    }}
"""

GLOBAL_STYLE   = _build_global_style()
shortcut_key   = "Alt"

# ─────────────────────────────────────────────────────────────────────────────
# Shared widget helpers
# ─────────────────────────────────────────────────────────────────────────────
FREQ_MAPPING = {
    "Annual": "1",    "Semi-annual": "2",  "Quarterly": "4",
    "Bimonthly": "6", "Monthly": "12",     "Semi-monthly": "24",
    "Biweekly": "26", "Weekly": "52",      "Semi-weekly": "104",
    "Daily": "365",
}


def _make_divider() -> QFrame:
    """ stays 1 px - prevent merging with adjacent content."""
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFrameShadow(QFrame.Shadow.Sunken)
    line.setFixedHeight(1)
    line.setStyleSheet(
        f"background-color: {cp['C_BORDER_222']}; border: none; margin: 4px 0;")
    return line


def _make_round_row(default: int = 6) -> tuple[QWidget, QSpinBox]:
    """Returns (container_widget, spinbox) for a 'Round to N d.p.' row."""
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 2, 0, 2)
    h.setSpacing(6)
    lbl = QLabel("Round:")
    lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;")
    sb = QSpinBox()
    sb.setRange(0, 15)
    sb.setValue(default)
    # Wide enough for two digits PLUS the up/down arrow buttons
    sb.setFixedWidth(72)
    sb.setFixedHeight(24)
    sb.setStyleSheet(
        f"QSpinBox{{background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};"
        f"border-radius:4px;padding-left:4px;padding-right:20px;font-size:10px;}}"
        f"QSpinBox::up-button{{width:18px;border-left:1px solid {cp['C_BORDER_333']};}}"
        f"QSpinBox::down-button{{width:18px;border-left:1px solid {cp['C_BORDER_333']};}}"
    )
    unit = QLabel("d.p.")
    unit.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;")
    h.addStretch()
    h.addWidget(lbl)
    h.addWidget(sb)
    h.addWidget(unit)
    return w, sb


def _apply_round(value, spinbox: QSpinBox):
    """Format a numeric value using the rounding spinbox setting."""
    dp = spinbox.value()
    try:
        return f"{float(value):,.{dp}f}"
    except Exception:
        return str(value)


def _result_html(label: str, value: str, colour: str = None) -> str:
    c = colour or cp["C_CYAN"]
    return (
        f"<div style='margin:4px 0; padding:4px 6px; "
        f"border-left:3px solid {c}; white-space:nowrap;'>"
        f"<span style='color:{cp['C_SLATE']};'>{label}:&nbsp;</span>"
        f"<span style='color:{c}; font-weight:bold;'>{value}</span>"
        f"</div>"
    )


def _section_divider_html() -> str:
    return f"<hr style='border:0; border-top:1px solid {cp['C_BORDER_222']}; margin:6px 0;'>"


# ─────────────────────────────────────────────────────────────────────────────
# LoanTableModel
# ─────────────────────────────────────────────────────────────────────────────
class LoanTableModel(QAbstractTableModel):
    _HEADERS = ["Date/Period", "Opening Balance", "Payment",
                "Interest", "Capital", "Closing Balance"]
    _KEYS    = ["Date", "Opening_Balance", "Payment",
                "Interest", "Capital", "Closing_Balance"]

    def __init__(self, data=None, show_dates: bool = True):
        super().__init__()
        self._data       = data or []
        self._show_dates = show_dates
        self._update_hdrs()

    def _update_hdrs(self):
        self._KEYS[0] = "Date" if self._show_dates else "Period"

    def set_show_dates(self, show: bool):
        self.beginResetModel()
        self._show_dates = show
        self._update_hdrs()
        self.endResetModel()

    def rowCount(self, parent=None):    return len(self._data)
    def columnCount(self, parent=None): return 6

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._data)):
            return None
        row = self._data[index.row()]

        match role:
            case Qt.ItemDataRole.DisplayRole:
                match row:
                    case {"Message": msg}:
                        return msg if index.column() == 0 else ""
                    case _:
                        key = self._KEYS[index.column()]
                        val = row.get(key, "")
                        match key:
                            case "Date" if val:
                                return str(val).split("T")[0]
                            case _ if isinstance(val, (int, float)) and key != "Period":
                                return f"{val:,.2f}"
                            case _:
                                return str(val)

            case Qt.ItemDataRole.TextAlignmentRole:
                match index.column():
                    case 0:
                        return Qt.AlignmentFlag.AlignCenter
                    case _:
                        return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

            case Qt.ItemDataRole.ForegroundRole:
                match row:
                    case {"Message": _}:
                        return QColor(cp["C_YELLOW"])
                    case _:
                        return None

            case _:
                return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        match (orientation, role):
            case (Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole):
                return self._HEADERS[section]
            case _:
                return None

    def update_data(self, new_data: list):
        self.beginResetModel()
        self._data = new_data
        self.endResetModel()

# ─────────────────────────────────────────────────────────────────────────────
# SheetTableModel & SheetTableView (Stochastic DAG Grid + Bezier Arrow Overlay)
# ─────────────────────────────────────────────────────────────────────────────

def _sheet_col_to_idx(col: str) -> int:
    n = 0
    for ch in col.upper():
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n - 1


def _sheet_idx_to_col(idx: int) -> str:
    s = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        s = chr(ord("A") + rem) + s
    return s


class SheetTableModel(QAbstractTableModel):
    sheet_changed = pyqtSignal()

    def __init__(self, graph, rows: int = 100, cols: int = 26, parent=None):
        super().__init__(parent)
        from Main_files.utilities.sheet_engine import StochasticDist
        self._stoch_cls = StochasticDist
        self.graph = graph
        self._rows = rows
        self._cols = cols

        # Interactive overlay states
        self.heatmap_active: bool = False
        self.heatmap_data: dict[str, dict] = {}
        self.shock_active: bool = False
        self.shock_map: dict[str, float] = {}
        self.shock_deltas: dict[str, dict] = {}
        self.dead_wood_active: bool = False
        self.dead_wood_set: set[str] = set()

    def rowCount(self, parent=QModelIndex()):
        return self._rows

    def columnCount(self, parent=QModelIndex()):
        return self._cols

    @staticmethod
    def addr_from_rc(row: int, col: int) -> str:
        return f"{_sheet_idx_to_col(col)}{row + 1}"

    @staticmethod
    def rc_from_addr(addr: str) -> tuple[int, int] | None:
        m = re.match(r"^([A-Za-z]+)([1-9]\d*)$", addr.strip())
        match m:
            case None:
                return None
            case _:
                return int(m.group(2)) - 1, _sheet_col_to_idx(m.group(1))

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return (
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
            | Qt.ItemFlag.ItemIsEditable
        )

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        match (orientation, role):
            case (Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole):
                return _sheet_idx_to_col(section)
            case (Qt.Orientation.Vertical, Qt.ItemDataRole.DisplayRole):
                return str(section + 1)
            case _:
                return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        addr = self.addr_from_rc(index.row(), index.column())
        node = self.graph.cells.get(addr)

        match role:
            case Qt.ItemDataRole.DisplayRole:
                if node is None:
                    return ""
                if self.shock_active and addr in self.shock_map:
                    dp = node.visual_dp if node.visual_dp is not None else 4
                    return f"⚡ {self.shock_map[addr]:,.{dp}f}"
                if self.shock_active and addr in self.shock_deltas:
                    d = self.shock_deltas[addr]
                    dp = node.visual_dp if node.visual_dp is not None else 4
                    return f"{d['shock']:,.{dp}f} ({d['delta']:+,.{dp}f})"
                return node.display_text()

            case Qt.ItemDataRole.EditRole:
                if self.shock_active and addr in self.shock_map:
                    return str(self.shock_map[addr])
                return node.raw_input if node is not None else ""

            case Qt.ItemDataRole.TextAlignmentRole:
                if node is not None and isinstance(node.cached_value, str):
                    return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

            case Qt.ItemDataRole.ForegroundRole:
                if node is None:
                    return None
                if node.error:
                    return QColor(cp["C_CRIMSON"])
                if self.shock_active and (addr in self.shock_map or addr in self.shock_deltas):
                    return QColor(cp["C_YELLOW"])
                if isinstance(node.cached_value, self._stoch_cls):
                    return QColor(cp["C_CYAN"])
                return QColor(cp["C_WHITE"])

            case Qt.ItemDataRole.BackgroundRole:
                if node is not None and node.error:
                    c = QColor(cp["C_CRIMSON"])
                    c.setAlpha(55)
                    return c
                if self.heatmap_active and addr in self.heatmap_data:
                    elast = self.heatmap_data[addr]["elasticity"]
                    max_e = max(
                        (abs(v["elasticity"]) for v in self.heatmap_data.values()),
                        default=1.0,
                    ) or 1.0
                    intensity = min(1.0, abs(elast) / max_e)
                    c = QColor(cp["C_EMERALD"] if elast >= 0 else cp["C_CRIMSON"])
                    c.setAlpha(int(35 + 145 * intensity))
                    return c
                if self.dead_wood_active and addr in self.dead_wood_set:
                    c = QColor(cp["C_YELLOW"])
                    c.setAlpha(40)
                    return c
                if node is not None and node.pinned_hud:
                    c = QColor(cp["C_ROYAL_BLUE"])
                    c.setAlpha(45)
                    return c
                return None

            case Qt.ItemDataRole.ToolTipRole:
                if node is None or not node.raw_input:
                    return None
                lines = [f"{addr}: {node.raw_input}"]
                if node.core_dp is not None:
                    lines.append(f"Core Rounding: {node.core_dp} d.p.")
                if isinstance(node.cached_value, self._stoch_cls):
                    d = node.cached_value
                    lines.append(f"E[X] = {d.mean:,.6f}  |  SD = {d.std:,.6f}")
                    try:
                        q05, q95 = d.quantile(0.05), d.quantile(0.95)
                        lines.append(f"5% / 95%: {q05:,.4f} / {q95:,.4f}")
                    except Exception:
                        pass
                if self.heatmap_active and addr in self.heatmap_data:
                    h = self.heatmap_data[addr]
                    lines.append(f"∂Y/∂{addr} = {h['partial']:,.6f}  |  Elasticity = {h['elasticity']:+.4f}")
                if self.shock_active and addr in self.shock_deltas:
                    s = self.shock_deltas[addr]
                    lines.append(f"Base: {s['base']:,.4f} -> Shock: {s['shock']:,.4f} ({s['pct']:+.2f}%)")
                return "\n".join(lines)

            case _:
                return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        addr = self.addr_from_rc(index.row(), index.column())
        text = str(value).strip()

        match self.shock_active:
            case True:
                if text == "":
                    self.shock_map.pop(addr, None)
                else:
                    try:
                        self.shock_map[addr] = float(self.graph.evaluator.evaluate(text))
                    except Exception:
                        return False
                self._recompute_shocks()
            case False:
                self.graph.set_cell(addr, text)
                if self.dead_wood_active:
                    self.dead_wood_set = set(self.graph.find_dead_wood())

        self.refresh_all()
        return True

    def _recompute_shocks(self):
        self.shock_deltas.clear()
        if not self.shock_map:
            return
        for addr, node in self.graph.cells.items():
            if node.upstream and node.root_expr is not None:
                try:
                    self.shock_deltas[addr] = self.graph.evaluate_shock_delta(addr, self.shock_map)
                except Exception:
                    pass

    def update_heatmap_for(self, target_addr: str | None):
        self.heatmap_data = {}
        if self.heatmap_active and target_addr and target_addr in self.graph.cells:
            try:
                self.heatmap_data = self.graph.compute_sensitivities(target_addr)
            except Exception:
                self.heatmap_data = {}
        self.refresh_all()

    def refresh_all(self):
        tl = self.index(0, 0)
        br = self.index(self._rows - 1, self._cols - 1)
        self.dataChanged.emit(tl, br)
        self.sheet_changed.emit()


class SheetTableView(QTableView):
    """QTableView with anti-aliased cubic Bezier DAG dependency arrows painted on viewport."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.show_dag: bool = False
        self.selected_addr: str | None = None

    def set_dag_state(self, enabled: bool, selected_addr: str | None = None):
        self.show_dag = enabled
        if selected_addr is not None:
            self.selected_addr = selected_addr
        self.viewport().update()

    def paintEvent(self, event):
        # 1. Paint standard grid & cells first
        super().paintEvent(event)

        if not self.show_dag or not self.selected_addr:
            return
        model = self.model()
        if not isinstance(model, SheetTableModel):
            return
        node = model.graph.cells.get(self.selected_addr)
        if node is None:
            return
        center_rc = model.rc_from_addr(self.selected_addr)
        if center_rc is None:
            return
        center_rect = self.visualRect(model.index(*center_rc))
        if not center_rect.isValid():
            return
        center_pt = QPointF(center_rect.center())

        painter = QPainter(self.viewport())
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

            # Upstream -> Selected cell (C_CYAN)
            for up_addr in node.upstream:
                rc = model.rc_from_addr(up_addr)
                if rc is None:
                    continue
                rect = self.visualRect(model.index(*rc))
                if rect.isValid():
                    self._draw_bezier_arrow(
                        painter, QPointF(rect.center()), center_pt, QColor(cp["C_CYAN"])
                    )

            # Selected cell -> Downstream dependents (C_ORCHID)
            for dn_addr in node.downstream:
                rc = model.rc_from_addr(dn_addr)
                if rc is None:
                    continue
                rect = self.visualRect(model.index(*rc))
                if rect.isValid():
                    self._draw_bezier_arrow(
                        painter, center_pt, QPointF(rect.center()), QColor(cp["C_ORCHID"])
                    )
        finally:
            painter.end()

    @staticmethod
    def _draw_bezier_arrow(painter: QPainter, start: QPointF, end: QPointF, colour: QColor):
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        dist = math.hypot(dx, dy)
        if dist < 2.0:
            return

        # Curve control points offset perpendicular to chord for clear readability
        bend = min(45.0, dist * 0.25)
        nx, ny = -dy / dist, dx / dist
        c1 = QPointF(start.x() + dx * 0.33 + nx * bend, start.y() + dy * 0.33 + ny * bend)
        c2 = QPointF(start.x() + dx * 0.67 + nx * bend, start.y() + dy * 0.67 + ny * bend)

        path = QPainterPath(start)
        path.cubicTo(c1, c2, end)

        pen = QPen(colour, 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

        # Source anchor dot
        painter.setBrush(QBrush(colour))
        painter.drawEllipse(start, 3.0, 3.0)

        # Arrowhead tangent to the curve's arrival vector (c2 -> end)
        angle = math.atan2(end.y() - c2.y(), end.x() - c2.x())
        arrow_len = 9.0
        spread = math.pi / 6.5
        p1 = QPointF(
            end.x() - arrow_len * math.cos(angle - spread),
            end.y() - arrow_len * math.sin(angle - spread),
        )
        p2 = QPointF(
            end.x() - arrow_len * math.cos(angle + spread),
            end.y() - arrow_len * math.sin(angle + spread),
        )
        painter.drawPolygon(QPolygonF([end, p1, p2]))

# ─────────────────────────────────────────────────────────────────────────────
# ScrollableTabBar
# ─────────────────────────────────────────────────────────────────────────────
class ScrollableTabBar(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tabBar().installEventFilter(self)

    def eventFilter(self, obj, event):
        match (obj == self.tabBar(), event.type()):
            case (True, QEvent.Type.Wheel):
                match event.angleDelta().y() > 0:
                    case True:
                        self.setCurrentIndex(max(0, self.currentIndex() - 1))
                    case False:
                        self.setCurrentIndex(min(self.count() - 1, self.currentIndex() + 1))
                return True
            case _:
                return super().eventFilter(obj, event)


# ─────────────────────────────────────────────────────────────────────────────
# MeanRateSegment
# ─────────────────────────────────────────────────────────────────────────────
class MeanRateSegment(QFrame):
    remove_requested = pyqtSignal(object)

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            f"QFrame {{ background-color: {el['window']['header_background']};"
            f" border-radius: 4px; margin: 2px; }}")

        layout = QHBoxLayout()
        layout.setSpacing(6)

        self.lbl_index = QLabel(f"»{index}")
        self.lbl_index.setFixedWidth(30)
        layout.addWidget(self.lbl_index)

        self.rate_input = QLineEdit()
        self.rate_input.setPlaceholderText("Rate(%)")
        layout.addWidget(self.rate_input)

        self.comp_dropdown = QComboBox()
        self.comp_dropdown.addItems(["Simple", "Effective", "Nominal", "Continuous"])
        self.comp_dropdown.currentIndexChanged.connect(self._on_comp_changed)
        layout.addWidget(self.comp_dropdown)

        self.freq_dropdown = QComboBox()
        self.freq_dropdown.addItems([
            "Annual", "Semi-annual", "Quarterly", "Bimonthly", "Monthly",
            "Semi-monthly", "Biweekly", "Weekly", "Semi-weekly", "Daily", "Custom"
        ])
        self.freq_dropdown.setCurrentIndex(4)
        self.freq_dropdown.currentIndexChanged.connect(self._update_freq_val)
        layout.addWidget(self.freq_dropdown)

        self.freq_val_input = QLineEdit()
        self.freq_val_input.setFixedWidth(45)
        self.freq_val_input.setPlaceholderText("n")
        self.freq_val_input.setStyleSheet(
            f"background-color:{cp['C_DARKER_BG']}; border:{el['inputs']['field_border_222']};"
            f" color:{cp['C_CYAN']}; padding:2px;")
        layout.addWidget(self.freq_val_input)
        self._update_freq_val()

        self.duration_input = QLineEdit()
        self.duration_input.setPlaceholderText("Years")
        self.duration_input.setFixedWidth(60)
        layout.addWidget(self.duration_input)

        # Calendar mode widgets
        self.date_container = QWidget()
        self.date_container.setVisible(False)
        dl = QHBoxLayout(self.date_container)
        dl.setContentsMargins(0, 0, 0, 0)
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDateTime(QDateTime.currentDateTime())
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDateTime(
            QDateTime.currentDateTime().addSecs(365 * 86400))
        dl.addWidget(QLabel("S:"))
        dl.addWidget(self.start_date)
        dl.addWidget(QLabel("E:"))
        dl.addWidget(self.end_date)
        layout.addWidget(self.date_container)

        btn_remove = QPushButton("✖")
        btn_remove.setFixedWidth(30)
        btn_remove.setObjectName("Destructive")
        btn_remove.clicked.connect(lambda: self.remove_requested.emit(self))
        layout.addWidget(btn_remove)

        self.setLayout(layout)

    # ── internal ──────────────────────────────────────────────────────────────

    def _update_freq_val(self):
        text = self.freq_dropdown.currentText()
        match FREQ_MAPPING.get(text):
            case None:                           # Custom
                self.freq_val_input.setReadOnly(False)
                self.freq_val_input.setStyleSheet(
                    f"background-color:{el['inputs']['field_background_focus']};"
                    f" border:{el['inputs']['field_border']}; color:{cp['C_CYAN']};")
                if self.freq_val_input.text() in FREQ_MAPPING.values():
                    self.freq_val_input.clear()
            case val:
                self.freq_val_input.setText(val)
                self.freq_val_input.setReadOnly(True)
                self.freq_val_input.setStyleSheet(
                    f"background-color:{cp['C_DARKER_BG']};"
                    f" border:{el['inputs']['field_border_222']}; color:{cp['C_DIMMED']};")

    def _on_comp_changed(self):
        is_cont = self.comp_dropdown.currentText() == "Continuous"
        self.freq_dropdown.setEnabled(not is_cont)
        self.freq_val_input.setEnabled(not is_cont)
        if is_cont:
            self.freq_val_input.setText("1")
            self.freq_val_input.setStyleSheet(
                f"background-color:{cp['C_DARKER_BG']};"
                f" border:{el['inputs']['field_border_222']}; color:{cp['C_DIMMED']};")

    # ── public API ────────────────────────────────────────────────────────────

    def set_calendar_mode(self, enabled: bool):
        self.duration_input.setVisible(not enabled)
        self.date_container.setVisible(enabled)

    def get_data(self) -> tuple:
        """Returns (rate_str, comp, freq, dur_str, freq_val_str, start_date, end_date)
        where dates are Python datetime.date objects (no more QuantLib ig)."""
        sd = self.start_date.date().toPyDate()
        ed = self.end_date.date().toPyDate()
        return (
            self.rate_input.text(),
            self.comp_dropdown.currentText(),
            self.freq_dropdown.currentText(),
            self.duration_input.text(),
            self.freq_val_input.text(),
            sd, ed,
        )

    def set_data(self, rate, comp, freq, duration, freq_val=None, *_):
        """Populate all fields (used by duplicate)."""
        self.rate_input.setText(str(rate))
        self.comp_dropdown.setCurrentText(str(comp))
        self.freq_dropdown.setCurrentText(str(freq))
        self.duration_input.setText(str(duration))
        if freq_val:
            self.freq_val_input.setText(str(freq_val))
        self._update_freq_val()


# ─────────────────────────────────────────────────────────────────────────────
# CurrencyAxis helper for pyqtgraph
# ─────────────────────────────────────────────────────────────────────────────
class CurrencyAxis(pg.AxisItem):
    def tickStrings(self, values, scale, spacing):
        return [f"R {v:,.0f}" for v in values]


# ─────────────────────────────────────────────────────────────────────────────
# Plotly helper  (generates self-contained HTML for QWebEngineView)
# ─────────────────────────────────────────────────────────────────────────────
def _plotly_html(traces: list[dict], layout_extra: dict = None) -> str:
    """
    Minimal Plotly renderer - returns a standalone HTML page.
    Each trace dict: {"x": [...], "y": [...], "name": str, "color": str}
    """
    import json
    trace_js = []
    for t in traces:
        trace_js.append({
            "x": t["x"], "y": t["y"],
            "mode": "lines", "name": t.get("name", ""),
            "line": {"color": t.get("color", cp["C_CYAN"]), "width": 2},
            "type": "scatter",
        })
    layout = {
        "paper_bgcolor": cp["C_BLACK"],
        "plot_bgcolor":  cp["C_BLACK"],
        "font":    {"color": cp["C_WHITE"], "family": "Inter, sans-serif"},
        "xaxis":   {"gridcolor": cp["C_BORDER_333"], "zerolinecolor": cp["C_BORDER_222"]},
        "yaxis":   {"gridcolor": cp["C_BORDER_333"], "zerolinecolor": cp["C_BORDER_222"]},
        "legend":  {"bgcolor": "rgba(0,0,0,0)", "font": {"color": cp["C_WHITE"]}},
        "margin":  {"l": 60, "r": 20, "t": 40, "b": 50},
        "hovermode": "x unified",
    }
    if layout_extra:
        layout.update(layout_extra)
    data_json   = json.dumps(trace_js)
    layout_json = json.dumps(layout)
    return f"""<!DOCTYPE html><html>
<head>
<script src="https://cdn.plot.ly/plotly-2.30.0.min.js" charset="utf-8"></script>
<style>
  body,html{{margin:0;padding:0;background:{cp["C_BLACK"]};}}
  #chart{{width:100%;height:100vh;}}
</style>
</head>
<body>
<div id="chart"></div>
<script>
Plotly.newPlot('chart', {data_json}, {layout_json}, {{responsive:true, displaylogo:false}});
</script>
</body></html>"""


def _write_temp_html(html: str) -> str:
    path = os.path.join(tempfile.gettempdir(),
                        f"argentum_{uuid.uuid4().hex}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


# ─────────────────────────────────────────────────────────────────────────────
# HoloViews + Bokeh + Colorcet chart builders
# Bloomberg Terminal meets Cyberpunk aesthetic
# ─────────────────────────────────────────────────────────────────────────────

_BG      = "#06080f"   # deep midnight navy - richer than pure black
_BG_CARD = "#0a0d1a"
_GRID    = "#1a1d2e"
_CYAN_N  = "#00f0ff"
_GREEN_N = "#00ff9f"
_PINK_N  = "#ff003c"
_GOLD_N  = "#f3e600"
_ORCHID =  "#DA70D6"


def _bokeh_base_theme() -> dict:
    return {
        "attrs": {
            "Plot": {
                "background_fill_color": _BG,
                "border_fill_color":     _BG,
                "outline_line_color":    _GRID,
            },
            "Axis": {
                "axis_line_color":        _GRID,
                "major_tick_line_color":  _GRID,
                "minor_tick_line_color":  _GRID,
                "major_label_text_color": "#6070a0",
                "axis_label_text_color":  "#6070a0",
                "major_label_text_font_size": "10px",
            },
            "Grid": {
                "grid_line_color": _GRID,
                "grid_line_alpha": 0.25,
            },
            "Title": {
                "text_color":      "#fcfcfc",
                "text_font_size":  "13px",
                "text_font_style": "normal",
            },
            "Legend": {
                "background_fill_color": _BG_CARD,
                "background_fill_alpha": 0.85,
                "label_text_color":      "#fcfcfc",
                "label_text_font_size":  "10px",
                "border_line_color":     _GRID,
            },
        }
    }


def _inject_atmosphere(raw_html: str, accent: str = _CYAN_N) -> str:
    """Inject cyberpunk CSS: scanlines, vignette, neon canvas glow."""
    r, g, b = int(accent[1:3],16), int(accent[3:5],16), int(accent[5:7],16)
    css = f"""
<style>
  html,body{{ margin:0;padding:0;background:{_BG};overflow:hidden; }}
  .bk-canvas-wrapper{{
    box-shadow:0 0 18px rgba({r},{g},{b},.28),0 0 45px rgba({r},{g},{b},.10);
  }}
  body::after{{
    content:'';position:fixed;inset:0;pointer-events:none;z-index:9998;
    background:repeating-linear-gradient(0deg,
      rgba(0,0,0,.04) 0px,rgba(0,0,0,.04) 1px,
      transparent 1px,transparent 3px);
  }}
  body::before{{
    content:'';position:fixed;inset:0;pointer-events:none;z-index:9997;
    background:radial-gradient(ellipse at center,
      transparent 52%,rgba(0,0,0,.6) 100%);
  }}
</style>
"""
    return raw_html.replace("</head>", css + "</head>", 1)


def _glow_annular(p, src, inner, outer, key="color", n_layers=3):
    """Multi-layer glow on annular wedge glyphs - returns primary data renderer."""
    configs = [
        (inner - 0.06, outer + 0.06, 0.06),
        (inner - 0.03, outer + 0.03, 0.14),
        (inner,        outer,        0.92),
    ]
    last_renderer = None
    for inn, out, al in configs:
        last_renderer = p.annular_wedge(
            x=0, y=0,
            inner_radius=inn, outer_radius=out,
            start_angle="start", end_angle="end",
            fill_color=key, line_color=None,
            fill_alpha=al,
            source=src,
        )
    return last_renderer  # Hand back to main loop to restrict hover triggers


def _safe_cc_palette(ramp_style, n: int) -> list[str]:
    """
    Robust palette engine. Handles legacy Colorcet lists AND
    new custom string-key ramps.
    """
    # 1. Determine the base ramp (handle both list input and string-key lookup)
    if isinstance(ramp_style, list):
        base_ramp = ramp_style
    else:
        ramps = {
            "fire": ["#1a0500", "#3d0c00", "#6b1100", "#9e1b00", "#d43100",
                     "#ff5500", "#ff8800", "#ffb300", "#ffd470", "#ffeed1"],
            "hot_copper": ["#0d0d0d", "#26140a", "#4d1d0f", "#732911", "#993b12",
                           "#bf5115", "#e66b19", "#ff8c2b", "#ffb166", "#ffdbb3"],
            "amethyst": ["#14001a", "#2b0033", "#45004d", "#600066", "#7c0080",
                         "#990099", "#b300b3", "#cc00cc", "#e600e6", "#ff1aff"],
            "plasma": ["#0d0887", "#46039f", "#7201a8", "#9c179e", "#bd3786",
                       "#d8576b", "#ed7953", "#fb9f3a", "#fdca26", "#f0f921"]
        }
        base_ramp = ramps.get(ramp_style, ["#00f0ff", "#00bfff", "#0080ff", "#4040ff", "#8000ff"])

    # 2. Sample 'n' colors evenly from the determined base_ramp
    length = len(base_ramp)
    indices = [min(int(i * length / n), length - 1) for i in range(n)]
    return [base_ramp[i] for i in indices]


# ── 1. SUNBURST ───────────────────────────────────────────────────────────────

def _build_sunburst_html(pv: float, nom_rate: float,
                         inflation: float, years: int, graph_engine) -> str:
    """Purchasing Power Decay sunburst driven entirely by graph_engine arrays."""
    import math, colorcet as cc
    from bokeh.plotting import figure
    from bokeh.models import ColumnDataSource, HoverTool
    from bokeh.embed import file_html
    from bokeh.resources import CDN
    from bokeh.themes import Theme
    from bokeh.io import curdoc

    # Fetch vectors instantly from our lambdified backend engine passed as an argument
    milestones, nom_vals, real_vals = graph_engine.evaluate_lump_sum_trace(pv, nom_rate, inflation, years)
    n = len(milestones)

    angle_each = 2 * math.pi / n
    starts = [i * angle_each for i in range(n)]
    ends = [(i + 1) * angle_each for i in range(n)]

    nom_pal = _safe_cc_palette(cc.b_linear_blue_95_50_c20, n)
    real_pal = _safe_cc_palette(cc.b_linear_kgy_5_95_c69, n)

    def _fmt_rand(v: float) -> str:
        return f"R {v / 1_000_000:,.2f}M" if v >= 1_000_000 else f"R {v:,.0f}"

    nom_src = ColumnDataSource(dict(
        start=starts, end=ends,
        nom=[_fmt_rand(v) for v in nom_vals],
        real=[_fmt_rand(v) for v in real_vals],
        year=milestones.tolist(), color=nom_pal,
    ))
    real_src = ColumnDataSource(dict(
        start=starts, end=ends,
        nom=[_fmt_rand(v) for v in nom_vals],
        real=[_fmt_rand(v) for v in real_vals],
        year=milestones.tolist(),
        pct=[f"{rv / nv * 100:.1f}%" for nv, rv in zip(nom_vals, real_vals)],
        color=real_pal,
    ))

    p = figure(
        width=720, height=720, x_range=(-2.2, 2.2), y_range=(-2.2, 2.2),
        toolbar_location="above", tools="pan,wheel_zoom,reset",  # Let Hover handle itself
        title=f"Purchasing Power Decay  │  {_fmt_rand(pv)}  │  {nom_rate}% nominal  │  {inflation}% inflation  │  {years} yr",
    )
    p.axis.visible = p.grid.visible = False

    # HARDCODE DARK CANVAS PROPERTIES DIRECTLY ON THE VIEW OBJECT
    p.background_fill_color = _BG
    p.border_fill_color = _BG
    p.outline_line_color = _GRID

    # Capture data ring render maps explicitly
    r_nom = _glow_annular(p, nom_src, inner=0.62, outer=1.10, key="color")
    r_real = _glow_annular(p, real_src, inner=1.15, outer=1.60, key="color")

    erosion_src = ColumnDataSource(dict(start=starts, end=ends))
    p.annular_wedge(x=0, y=0, inner_radius=1.10, outer_radius=1.15,
                    start_angle="start", end_angle="end",
                    fill_color=_PINK_N, fill_alpha=0.12, line_color=None, source=erosion_src)

    p.circle(x=0, y=0, radius=0.58, fill_color=_BG_CARD, line_color=_CYAN_N, line_width=1.8, line_alpha=0.85)
    p.text(x=[0], y=[0.14], text=[_fmt_rand(pv)], text_align="center", text_baseline="middle", text_color=_CYAN_N,
           text_font_size="16px", text_font_style="bold")
    p.text(x=[0], y=[-0.10], text=["Today"], text_align="center", text_baseline="middle", text_color="#6070a0",
           text_font_size="10px")

    for i, yr in enumerate(milestones):
        if yr % 5 == 0:
            mid = starts[i] + angle_each / 2
            p.text(x=[1.78 * math.cos(mid)], y=[1.78 * math.sin(mid)], text=[f"Y{yr}"], text_align="center",
                   text_baseline="middle", text_color="#c0d0ff", text_font_size="9px")
            p.text(x=[0.86 * math.cos(mid)], y=[0.86 * math.sin(mid)], text=[_fmt_rand(nom_vals[i])],
                   text_align="center", text_baseline="middle", text_color="#ffffff", text_font_size="8px")

    # DEFINE AN ISOLATED HOVER TOOL SCOPED ONLY TO THE TRUE DATA LAYERS
    hover = HoverTool(
        renderers=[r_nom, r_real],
        tooltips=[
            ("Timeline Horizon", "Year @year"),
            ("Nominal Outturn", "@nom"),
            ("Real Value", "@real"),
            ("Purchasing Power", "@pct")
        ]
    )
    p.add_tools(hover)

    curdoc().theme = Theme(json=_bokeh_base_theme())
    return _inject_atmosphere(file_html(p, CDN, "Argentum - Sunburst"), _CYAN_N)


def _build_opp_cost_html(loan_pmt: float, loan_rate_pct: float,
                         invest_rate_pct: float, years: int, graph_engine) -> str:
    """Opportunity cost line chart driven entirely by graph_engine vectors."""
    # Fetch pre-calculated timeline tracking blocks directly from our NumPy arrays parameter
    xs, paid, shadow = graph_engine.evaluate_opportunity_cost_trace(loan_pmt, loan_rate_pct, invest_rate_pct, years)

    traces = [
        {"x": xs.tolist(), "y": paid.tolist(),   "name": "Total Repaid",     "color": cp["C_CRIMSON"]},
        {"x": xs.tolist(), "y": shadow.tolist(), "name": "Shadow Investment", "color": cp["C_EMERALD"]},
    ]
    gap_final = shadow[-1] - paid[-1]
    layout_extra = {
        "title": {
            "text": f"Opportunity Cost  │  R {loan_pmt:,.0f}/mo loan  │  {invest_rate_pct}% invest  │  Ghost money: R {gap_final:,.0f}",
            "font": {"color": cp["C_WHITE"], "size": 13},
        },
        "xaxis": {"title": "Month", "gridcolor": cp["C_BORDER_333"]},
        "yaxis": {"title": "R", "gridcolor": cp["C_BORDER_333"]},
        "fill": "tozeroy",
    }
    return _plotly_html(traces, layout_extra)


def _build_annuity_sunburst_html(x: float, i_nominal: float, fp: int, fg: int, g: float, n_years: int,
                                 timing: str = "arrears") -> str:
    """Generates a Bokeh-powered Sunburst matrix visualizing increasing annuity accumulation over time."""
    import math, colorcet as cc
    from bokeh.plotting import figure
    from bokeh.models import ColumnDataSource, HoverTool
    from bokeh.embed import file_html
    from bokeh.resources import CDN
    from bokeh.themes import Theme
    from bokeh.io import curdoc

    years_list = list(range(1, int(n_years) + 1))
    n = len(years_list)

    # Trace values through step-by-step matrix iterations
    nom_accum = []
    real_accum = []

    per_rate = i_nominal / fp
    v_ann = 1.0 / (1.0 + per_rate)

    running_nom_total = 0.0
    running_real_total = 0.0

    # Calculate step-by-step cumulative tracking lists
    for y in years_list:
        growth_cycles = math.floor((y - 1) * fg)
        current_pmt_size = x * ((1.0 + g) ** growth_cycles)

        # Aggregate yearly value chunks
        year_cashflow = current_pmt_size * fp
        running_nom_total += year_cashflow

        # Back out purchasing power base erosion
        running_real_total += year_cashflow / ((1.0 + g) ** y)

        nom_accum.append(running_nom_total)
        real_accum.append(running_real_total)

    angle_each = 2 * math.pi / n
    starts = [i * angle_each for i in range(n)]
    ends = [(i + 1) * angle_each for i in range(n)]

    nom_pal = _safe_cc_palette(cc.b_linear_blue_95_50_c20, n)
    real_pal = _safe_cc_palette(cc.b_linear_kgy_5_95_c69, n)

    nom_src = ColumnDataSource(
        dict(start=starts, end=ends, val=[f"R {v:,.0f}" for v in nom_accum], year=years_list, color=nom_pal))
    real_src = ColumnDataSource(
        dict(start=starts, end=ends, val=[f"R {v:,.0f}" for v in real_accum], year=years_list, color=real_pal))

    p = figure(width=720, height=720, x_range=(-2.2, 2.2), y_range=(-2.2, 2.2), toolbar_location="above",
               tools="hover,pan,wheel_zoom,reset",
               title=f"Increasing Annuity Sunburst Trace | First Payment: R {x:,.2f} | Duration: {n_years} Yrs")
    p.axis.visible = p.grid.visible = False

    _glow_annular(p, nom_src, inner=0.65, outer=1.10, key="color")
    _glow_annular(p, real_src, inner=1.15, outer=1.60, key="color")

    p.circle(x=0, y=0, radius=0.60, fill_color=_BG_CARD, line_color=_CYAN_N, line_width=2)
    p.text(x=[0], y=[0.0], text=[f"R {nom_accum[-1]:,.0f}"], text_align="center", text_baseline="middle",
           text_color=_CYAN_N, text_font_size="14px", text_font_style="bold")
    p.text(x=[0], y=[-0.2], text=["Total Nominal Outturn"], text_align="center", text_baseline="middle",
           text_color="#6070a0", text_font_size="8px")

    p.select(HoverTool).tooltips = [("Timeline Year", "@year"), ("Cumulative Value", "@val")]
    curdoc().theme = Theme(json=_bokeh_base_theme())
    return _inject_atmosphere(file_html(p, CDN, "Annuity Sunburst"), _CYAN_N)

def _build_fv_pv_split_sunburst_html(pv: float, nom_rate: float, years: int, graph_engine) -> str:
    """Visualizes Principal stabilization vs. Compound Interest scaling via an amber fire layout."""
    import math
    from bokeh.plotting  import figure
    from bokeh.models    import ColumnDataSource, HoverTool
    from bokeh.embed     import file_html
    from bokeh.resources import CDN
    from bokeh.themes    import Theme
    from bokeh.io        import curdoc

    milestones, nom_vals, _ = graph_engine.evaluate_lump_sum_trace(pv, nom_rate, 0.0, years)
    n = len(milestones)

    angle_each = 2 * math.pi / n
    starts     = [i * angle_each       for i in range(n)]
    ends       = [(i + 1) * angle_each for i in range(n)]

    # Pass direct style keys to the new bulletproof sampler engine
    p_pal = _safe_cc_palette("hot_copper", n)
    i_pal = _safe_cc_palette("fire", n)

    def _fmt_rand(v: float) -> str:
        return f"R {v/1_000_000:,.2f}M" if v >= 1_000_000 else f"R {v:,.0f}"

    src_data = ColumnDataSource(dict(
        start=starts, end=ends, year=milestones.tolist(),
        principal=[_fmt_rand(pv)] * n,
        interest =[_fmt_rand(max(0.0, nv - pv)) for nv in nom_vals],
        total    =[_fmt_rand(nv) for nv in nom_vals],
        p_color  =p_pal, i_color=i_pal
    ))

    p = figure(
        width=720, height=720, x_range=(-2.2, 2.2), y_range=(-2.2, 2.2),
        toolbar_location="above", tools="pan,wheel_zoom,reset",
        title=f"Compounding Distribution Trace  │  Initial Principal: {_fmt_rand(pv)}  │  +{nom_rate}% p.a."
    )
    p.axis.visible = p.grid.visible = False
    p.background_fill_color = _BG
    p.border_fill_color     = _BG
    p.outline_line_color    = _GRID

    # Inner Layer = Base Fixed Deposit
    r_p = _glow_annular(p, src_data, inner=0.62, outer=1.00, key="p_color")
    # Outer Layer = Accumulated Compound Interest Expansion
    r_i = _glow_annular(p, src_data, inner=1.05, outer=1.55, key="i_color")

    p.circle(x=0, y=0, radius=0.58, fill_color=_BG_CARD, line_color=_GOLD_N, line_width=1.8, line_alpha=0.85)
    p.text(x=[0], y=[0.0], text=[_fmt_rand(nom_vals[-1])], text_align="center", text_baseline="middle", text_color=_GOLD_N, text_font_size="15px", text_font_style="bold")
    p.text(x=[0], y=[-0.16], text=["Terminal Value"], text_align="center", text_baseline="middle", text_color="#6070a0", text_font_size="9px")

    for i, yr in enumerate(milestones):
        if yr % 5 == 0:
            mid = starts[i] + angle_each / 2
            p.text(x=[1.72 * math.cos(mid)], y=[1.72 * math.sin(mid)], text=[f"Y{yr}"], text_align="center", text_baseline="middle", text_color="#ffb070", text_font_size="9px")

    hover = HoverTool(
        renderers=[r_p, r_i],
        tooltips=[
            ("Timeline Horizon", "Year @year"),
            ("Base Deposit",     "@principal"),
            ("Interest Accrued", "@interest"),
            ("Aggregate Value",  "@total")
        ]
    )
    p.add_tools(hover)

    curdoc().theme = Theme(json=_bokeh_base_theme())
    return _inject_atmosphere(file_html(p, CDN, "Argentum - Corona"), _GOLD_N)

def _build_annuity_vector_sunburst_html(x: float, nom_rate: float, ann_g: float, years: int, graph_engine) -> str:
    """Visualizes escalating cashflow momentum across a custom deep purple amethyst color ramp."""
    import math
    from bokeh.plotting  import figure
    from bokeh.models    import ColumnDataSource, HoverTool
    from bokeh.embed     import file_html
    from bokeh.resources import CDN
    from bokeh.themes    import Theme
    from bokeh.io        import curdoc

    # Pull fully optimized, step-wise scaling vectors straight out of the graph_engine
    milestones, nom_accum, real_accum = graph_engine.evaluate_annuity_trace(x, ann_g, fp=12, fg=1, total_years=years)
    n = len(milestones)

    angle_each = 2 * math.pi / n
    starts     = [i * angle_each       for i in range(n)]
    ends       = [(i + 1) * angle_each for i in range(n)]

    # Dynamic dark violet configurations
    nom_pal = _safe_cc_palette("amethyst", n)
    real_pal = _safe_cc_palette("plasma", n)

    def _fmt_rand(v: float) -> str:
        return f"R {v/1_000_000:,.2f}M" if v >= 1_000_000 else f"R {v:,.0f}"

    nom_src = ColumnDataSource(dict(
        start=starts, end=ends,
        nom  =[_fmt_rand(v) for v in nom_accum],
        real =[_fmt_rand(v) for v in real_accum],
        year =milestones.tolist(), color=nom_pal
    ))
    real_src = ColumnDataSource(dict(
        start=starts, end=ends,
        nom  =[_fmt_rand(v) for v in nom_accum],
        real =[_fmt_rand(v) for v in real_accum],
        year =milestones.tolist(), color=real_pal
    ))

    p = figure(
        width=720, height=720, x_range=(-2.2, 2.2), y_range=(-2.2, 2.2),
        toolbar_location="above", tools="pan,wheel_zoom,reset",
        title=f"Increasing Annuity Momentum  │  Base Input: {_fmt_rand(x)}/mo  │  +{ann_g*100:.1f}% growth p.a."
    )
    p.axis.visible = p.grid.visible = False
    p.background_fill_color = _BG
    p.border_fill_color     = _BG
    p.outline_line_color    = _GRID

    r_n = _glow_annular(p, nom_src,  inner=0.62, outer=1.10, key="color")
    r_r = _glow_annular(p, real_src, inner=1.15, outer=1.60, key="color")

    p.circle(x=0, y=0, radius=0.58, fill_color=_BG_CARD, line_color=_ORCHID, line_width=1.8, line_alpha=0.85)
    p.text(x=[0], y=[0.0], text=[_fmt_rand(nom_accum[-1])], text_align="center", text_baseline="middle", text_color=_ORCHID, text_font_size="14px", text_font_style="bold")
    p.text(x=[0], y=[-0.16], text=["Cumulative Outturn"], text_align="center", text_baseline="middle", text_color="#6070a0", text_font_size="9px")

    for i, yr in enumerate(milestones):
        if yr % 5 == 0:
            mid = starts[i] + angle_each / 2
            p.text(x=[1.78 * math.cos(mid)], y=[1.78 * math.sin(mid)], text=[f"Y{yr}"], text_align="center", text_baseline="middle", text_color="#e0b0ff", text_font_size="9px")

    hover = HoverTool(
        renderers=[r_n, r_r],
        tooltips=[
            ("Timeline Horizon", "Year @year"),
            ("Nominal Stash",    "@nom"),
            ("Real Value Base",  "@real")
        ]
    )
    p.add_tools(hover)

    curdoc().theme = Theme(json=_bokeh_base_theme())
    return _inject_atmosphere(file_html(p, CDN, "Argentum - Annuity"), _ORCHID)

# ── 3. OPPORTUNITY COST LINE CHART (Plotly) ───────────────────────────────────



# ─────────────────────────────────────────────────────────────────────────────
# FORMULA CATALOG  (module-level constant)
# ─────────────────────────────────────────────────────────────────────────────

_FORMULA_CATALOG = [
    {
        "category": "Interest Rates",
        "icon": "📈",
        "items": [
            {
                "id": "simple_interest",
                "name": "Simple Interest",
                "layman": {
                    "intro": (
                        "The most basic form of interest where only the original principal earns interest. "
                        "Accumulated interest does not itself earn interest."
                    ),
                    "formulas": [
                        ("Future Value", "\\mathrm{FV} = \\mathrm{PV}\\cdot(1 + i\\cdot t)"),
                        ("Present Value (solving back)", "\\mathrm{PV} = \\dfrac{\\mathrm{FV}}{1 + i\\cdot t}"),
                    ],
                    "vars": [
                        ("\\mathrm{FV}", "Future Value", "The final balance after time t."),
                        ("\\mathrm{PV}", "Present Value / Principal", "The initial deposit or loan amount."),
                        ("i", "Interest rate p.a.", "e.g. 8% → 0.08."),
                        ("t", "Time in years", "Can be fractional — e.g. 6 months = 0.5."),
                    ],
                    "note": "Simple interest is mostly used for short-term instruments (money market, treasury bills). For multi-year horizons, it simply pretends compounding hasn't been invented.",
                    "copy": [
                        ("Solve for FV, PV, i, or t", "FV - PV*(1 + i*t)"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Under simple interest, the accumulation function is linear: $A(t) = 1 + i\\cdot t$. "
                        "This violates the time-consistency principle $A(s+t) = A(s)\\cdot A(t)$."
                    ),
                    "formulas": [
                        ("Accumulation function", "A(t) = 1 + i\\cdot t"),
                        ("Discount function", "a(t) = \\dfrac{1}{A(t)} = \\dfrac{1}{1+i\\cdot t}"),
                        ("FV / PV relationship", "\\mathrm{FV} = \\mathrm{PV}\\cdot A(t)"),
                    ],
                    "vars": [
                        ("A(t)", "Accumulation function", "Value of 1 unit invested at t=0. A(0)=1."),
                        ("a(t)", "Discount function", "PV of 1 unit due at t: a(t) = 1/A(t)."),
                        ("i", "Annual simple interest rate", "Decimal."),
                        ("t", "Time (years)", ""),
                    ],
                    "note": "Under simple interest: $A(s+t) \\neq A(s)\\cdot A(t)$ in general. Math does not appreciate this inconsistency.",
                    "copy": [
                        ("Solve for FV, PV, i, or t", "FV - PV*(1 + i*t)"),
                    ],
                },
            },
            {
                "id": "compound_effective",
                "name": "Compound Interest — Effective",
                "layman": {
                    "intro": (
                        "Compound interest means you earn interest on your interest. "
                        "The effective annual rate (EAR) gives the true annual growth per rand invested, "
                        "accounting for all compounding periods during the year."
                    ),
                    "formulas": [
                        ("Future Value", "\\mathrm{FV} = \\mathrm{PV}\\cdot(1+i)^{t}"),
                        ("Present Value (discounting)", "\\mathrm{PV} = \\mathrm{FV}\\cdot v^{t}"),
                        ("Discount factor", "v = \\dfrac{1}{1+i}"),
                    ],
                    "vars": [
                        ("\\mathrm{FV}", "Future Value", "Value at end of t years."),
                        ("\\mathrm{PV}", "Present Value", "Value at time 0."),
                        ("i", "Effective annual rate", "Decimal — e.g. 0.08 for 8% p.a."),
                        ("t", "Time (years)", "Can be fractional."),
                        ("v", "Annual discount factor", "v = $(1+i)^{-1}$. One year of backward discounting."),
                    ],
                    "note": "An account earning 1% per month has an effective annual rate of $(1.01)^{12}-1 \\approx 12.68\\%$. Compounding is the 8th wonder of the world.",
                    "copy": [
                        ("Solve for FV, PV, i, or t", "FV - PV*(1+i)**t"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Under compound interest, accumulation is exponential and satisfies time-consistency: "
                        "$A(s+t) = A(s)\\cdot A(t)$. "
                        "Four equivalent quantities ($i, v, d, \\delta$) measure the same environment — all roads lead to Rome."
                    ),
                    "formulas": [
                        ("Accumulation function", "A(t) = (1+i)^{t}"),
                        ("Discount factor", "v^{t} = (1+i)^{-t}"),
                        ("Discount rate", "d = \\dfrac{i}{1+i} = 1-v \\qquad(\\Leftrightarrow\\; iv=d)"),
                        ("Force of interest (constant)", "\\delta = \\ln(1+i)"),
                        ("Master identity", "1+i = \\dfrac{1}{v} = \\dfrac{1}{1-d} = e^{\\delta}"),
                    ],
                    "vars": [
                        ("i", "Effective annual interest rate", "Benchmark annual growth rate."),
                        ("v", "Annual discount factor", "v = $(1+i)^{-1}$."),
                        ("d", "Annual discount rate", "d = 1-v = $\\dfrac{i}{1+i}$. Rate of discount."),
                        ("\\delta", "Force of interest", "\\delta = \\ln(1+i)$ for constant i."),
                    ],
                    "note": "The Rate Converter tab converts between all of them. ('interest'-ing fact)",
                    "copy": [
                        ("Solve for FV, PV, i, or t", "FV - PV*(1+i)**t"),
                    ],
                },
            },
            {
                "id": "nominal_interest",
                "name": "Nominal Interest Rate",
                "layman": {
                    "intro": (
                        "A nominal rate is the annual figure, but compounding happens "
                        "$p$ times per year. Each compounding period earns $\\dfrac{i^{(p)}}{p}$. "
                        "To compare investments, convert to the effective annual rate."
                    ),
                    "formulas": [
                        ("Future Value", "\\mathrm{FV} = \\mathrm{PV}\\cdot\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{pt}"),
                        ("Nominal → Effective", "(1+i) = \\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p}"),
                        ("Periodic rate", "i_{\\text{per}} = \\dfrac{i^{(p)}}{p}"),
                    ],
                    "vars": [
                        ("i^{(p)}", "Nominal rate", "Annual rate, compounded p times/year."),
                        ("p", "Compounding frequency", "Periods per year — e.g. 12 for monthly."),
                        ("i", "Effective annual rate", "True per-annum growth after all compounding."),
                        ("t", "Time (years)", ""),
                        ("i_{\\text{per}}", "Periodic rate", "Rate per sub-period = $i^{(p)}/p$."),
                    ],
                    "note": "12% nominal compounded monthly → 1% per month → EAR = $(1.01)^{12} - 1 \\approx 12.68\\%$.",
                    "copy": [
                        ("FV with nominal rate", "FV - PV*(1 + i_nom/p)**(p*t)"),
                        ("Nominal ↔ Effective", "(1+i_eff) - (1 + i_nom/p)**p"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Nominal rates compounded $p$-thly are written $i^{(p)}$. "
                        "As $p \\to \\infty$, $i^{(p)} \\to \\delta$ (the force of interest). "
                        "A parallel nominal discount rate $d^{(p)}$ also exists."
                    ),
                    "formulas": [
                        ("Nominal interest definition", "\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p} = 1+i = e^{\\delta}"),
                        ("Nominal discount definition", "\\left(1-\\dfrac{d^{(p)}}{p}\\right)^{p} = 1-d = v"),
                        ("Limit as p→∞", "i^{(\\infty)} = d^{(\\infty)} = \\delta"),
                    ],
                    "vars": [
                        ("$i^{(p)}$", "Nominal interest rate p-thly", "Compounded p times per year."),
                        ("$d^{(p)}$", "Nominal discount rate p-thly", "$(1-d^{(p)}/p)^p = v$."),
                        ("$\\delta$", "Force of interest", "Continuous limit."),
                    ],
                    "note": "The Rate Converter tab handles all $i^{(p)} \\leftrightarrow i \\leftrightarrow \\delta$ conversions automatically.",
                    "copy": [
                        ("Nominal ↔ Effective", "(1+i_eff) - (1 + i_nom/p)**p"),
                    ],
                },
            },
        ],
    },
    {
        "category": "Continuous Compounding",
        "icon": "♾",
        "items": [
            {
                "id": "force_of_interest",
                "name": "Force of Interest & Continuous FV/PV",
                "layman": {
                    "intro": (
                        "The force of interest $\\delta$ is the instantaneous rate of growth — "
                        "the limit of compounding infinitely often. "
                        "It equals the natural log of the annual growth factor: $\\delta = \\ln(1+i)$."
                    ),
                    "formulas": [
                        ("Force ↔ effective rate", "\\delta = \\ln(1+i) \\quad\\Leftrightarrow\\quad e^{\\delta} = 1+i"),
                        ("Continuous Future Value", "\\mathrm{FV} = \\mathrm{PV}\\cdot e^{\\delta t}"),
                        ("Continuous Present Value", "\\mathrm{PV} = \\mathrm{FV}\\cdot e^{-\\delta t}"),
                    ],
                    "vars": [
                        ("\\delta", "Force of interest", "Instantaneous growth rate; $\\delta = \\ln(1+i)$."),
                        ("e", "Euler's number", "$\\approx 2.71828$. Base of natural logarithms."),
                        ("t", "Time (years)", ""),
                        ("i", "Effective annual rate", ""),
                    ],
                    "note": "For a given effective rate, the force of interest is always slightly less: $\\delta < i$.",
                    "copy": [
                        ("Force ↔ effective rate", "delta - log(1+i)"),
                        ("Continuous FV", "FV - PV*exp(delta*t)"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "The force of interest $\\delta(t)$ is defined as the logarithmic derivative of the "
                        "accumulation function: $\\delta(t) = \\frac{\\mathrm{d}}{\\mathrm{d}t}\\ln A(t)$. "
                        "Under a variable force, integrate over the exposure period."
                    ),
                    "formulas": [
                        ("General definition", "\\delta(t) = \\dfrac{\\mathrm{d}}{\\mathrm{d}t}\\ln A(t) = \\dfrac{A'(t)}{A(t)}"),
                        ("Constant force", "A(t) = e^{\\delta t}"),
                        ("Variable force", "A(t) = \\exp\\!\\left(\\int_{0}^{t}\\delta(s)\\,\\mathrm{d}s\\right)"),
                        ("Master identity", "e^{\\delta} = 1+i = \\tfrac{1}{1-d} = \\tfrac{1}{v}"),
                    ],
                    "vars": [
                        ("\\delta(t)", "Force of interest at time t", "May be time-varying."),
                        ("A(t)", "Accumulation function", "A(0)=1; $A(t) = e^{\\int_0^t \\delta(s)\\mathrm{d}s}$."),
                    ],
                    "note": "Variable force: $A(t) = e^{\\int_0^t \\delta(s)\\mathrm{d}s}$. This is the most general accumulation function.",
                    "copy": [
                        ("Constant δ ↔ effective i", "delta - log(1+i)"),
                        ("Continuous FV", "FV - PV*exp(delta*t)"),
                    ],
                },
            },
        ],
    },
    {
        "category": "Rate Conversions",
        "icon": "⇄",
        "items": [
            {
                "id": "rate_equivalence",
                "name": "Rate Equivalence",
                "layman": {
                    "intro": (
                        "Any interest rate — simple, effective, nominal, or continuous — "
                        "can be converted to any other as long as they describe the same growth environment. "
                        "The master identity links them all."
                    ),
                    "formulas": [
                        ("Master identity", "(1+i) = \\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p} = e^{\\delta}"),
                        ("Nominal → Effective", "i = \\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p}-1"),
                        ("Effective → Nominal", "i^{(p)} = p\\left[(1+i)^{1/p}-1\\right]"),
                        ("Effective → Continuous", "\\delta = \\ln(1+i)"),
                        ("Continuous → Effective", "i = e^{\\delta}-1"),
                    ],
                    "vars": [
                        ("i", "Effective annual rate", "The benchmark."),
                        ("i^{(p)}", "Nominal p-thly rate", "Divide by p to get per-period rate."),
                        ("p", "Compounding frequency", "Periods per year."),
                        ("\\delta", "Force of interest", "Continuous rate."),
                    ],
                    "note": "The Rate Converter tab automates all of these conversions. Simply enter your rate and source/target types.",
                    "copy": [
                        ("Nominal → Effective", "(1+i_eff) - (1 + i_nom/p)**p"),
                        ("Effective → Force", "delta - log(1+i)"),
                        ("Simple ↔ Effective (t=1)", "(1+i_eff) - (1 + i_simple*t)"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "The six fundamental quantities $i, v, d, i^{(p)}, d^{(p)}, \\delta$ "
                        "all measure the same environment — another case of all roads leading to Rome."
                    ),
                    "formulas": [
                        ("Full equivalence wheel",
                         "1+i = \\dfrac{1}{v} = \\dfrac{1}{1-d} = "
                         "\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p} = "
                         "\\left(1-\\dfrac{d^{(p)}}{p}\\right)^{-p} = e^{\\delta}"),
                        ("Nominal discount", "d^{(p)} = p\\left[1-v^{1/p}\\right]"),
                    ],
                    "vars": [
                        ("i", "Effective interest rate", ""),
                        ("d", "Effective discount rate", "d = 1 - v = $\\dfrac{i}{1+i}$."),
                        ("v", "Discount factor", "v = $(1+i)^{-1}$."),
                        ("i^{(p)}", "Nominal interest rate p-thly", ""),
                        ("d^{(p)}", "Nominal discount rate p-thly", ""),
                        ("\\delta", "Force of interest", ""),
                    ],
                    "note": "All six quantities carry identical information. Knowing any one determines all others.",
                    "copy": [
                        ("Nominal ↔ Effective", "(1+i_eff) - (1 + i_nom/p)**p"),
                    ],
                },
            },
        ],
    },
    {
        "category": "Annuities — Level",
        "icon": "💰",
        "items": [
            {
                "id": "annuity_immediate",
                "name": "Level Annuity — Arrears (Immediate)",
                "layman": {
                    "intro": (
                        "A level annuity-immediate pays equal amount $x$ at the END of each period "
                        "for $n$ periods (at $t = 1, 2, \\dots, n$). "
                        "The present value discounts all payments back to $t = 0$."
                    ),
                    "formulas": [
                        ("Present Value", "\\mathrm{PV} = x\\cdot\\dfrac{1-v^{n}}{i}"),
                        ("Future Value (at t = n)", "\\mathrm{FV} = x\\cdot\\dfrac{(1+i)^{n}-1}{i}"),
                        ("PV ↔ FV", "\\mathrm{FV} = \\mathrm{PV}\\cdot(1+i)^{n}"),
                        ("Payment from PV", "x = \\mathrm{PV}\\cdot\\dfrac{i}{1-v^{n}}"),
                    ],
                    "vars": [
                        ("x", "Periodic payment", "Equal amount paid at end of each period."),
                        ("i", "Effective rate per period", "Must match payment frequency — e.g. monthly payments → monthly $i$."),
                        ("n", "Number of periods", "Total number of payments."),
                        ("v", "Discount factor", "v = $(1+i)^{-1}$."),
                    ],
                    "note": "Critical: $i$ must match the payment frequency. Monthly payments at 12% p.a. nominal → $i$ = 1% per month, $n$ in months.",
                    "copy": [
                        ("PV — solve for PV, x, i, or n", "PV - x*(1-(1+i)**(-n))/i"),
                        ("FV — solve for FV, x, i, or n", "FV - x*((1+i)**n - 1)/i"),
                        ("Payment from PV (loan formula)", "X - PV*i/(1-(1+i)**(-n))"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "The annuity-immediate $a_{\\overline{n}|i}$ is the PV at $t=0$ of $n$ payments "
                        "of 1 each at $t = 1, 2, \\dots, n$. "
                        "$s_{\\overline{n}|}$ is the FV at $t = n$ of the same stream."
                    ),
                    "formulas": [
                        ("PV factor", "a_{\\overline{n}|i} = v+v^2+\\cdots+v^n = \\dfrac{1-v^n}{i}"),
                        ("FV factor", "s_{\\overline{n}|i} = 1+(1+i)+\\cdots+(1+i)^{n-1} = \\dfrac{(1+i)^n-1}{i}"),
                        ("Relationship", "s_{\\overline{n}|} = (1+i)^n\\cdot a_{\\overline{n}|}"),
                        ("Perpetuity", "a_{\\overline{\\infty}|} = \\dfrac{1}{i}"),
                    ],
                    "vars": [
                        ("a_{\\overline{n}|i}", "Annuity-immediate factor", "PV of 1/period for n periods, paid in arrears."),
                        ("s_{\\overline{n}|i}", "Accumulation factor", "FV at t=n of 1/period for n periods."),
                        ("v", "Discount factor", "v = $(1+i)^{-1}$."),
                        ("i", "Effective periodic rate", "Must match payment period."),
                    ],
                    "note": "As $n \\to \\infty$: $a_{\\overline{n}|} \\to 1/i$ (finite present value if $i > 0$).",
                    "copy": [
                        ("PV of annuity", "PV - x*(1-(1+i)**(-n))/i"),
                        ("FV of annuity", "FV - x*((1+i)**n - 1)/i"),
                    ],
                },
            },
            {
                "id": "annuity_due",
                "name": "Level Annuity — Advance (Due)",
                "layman": {
                    "intro": (
                        "An annuity-due pays $x$ at the START of each period "
                        "(at $t = 0, 1, 2, \\dots, n-1$). "
                        "Each payment is received one period earlier than arrears, "
                        "so multiply by $(1+i)$ to get the advance version."
                    ),
                    "formulas": [
                        ("Present Value", "\\mathrm{PV}_{\\text{adv}} = x\\cdot(1+i)\\cdot\\dfrac{1-v^{n}}{i}"),
                        ("Future Value", "\\mathrm{FV}_{\\text{adv}} = x\\cdot(1+i)\\cdot\\dfrac{(1+i)^{n}-1}{i}"),
                        ("Advance vs Arrears", "\\mathrm{PV}_{\\text{adv}} = \\mathrm{PV}_{\\text{arr}}\\cdot(1+i)"),
                    ],
                    "vars": [
                        ("x", "Periodic payment", "Paid at the START of each period."),
                        ("i", "Effective rate per period", ""),
                        ("n", "Number of periods", ""),
                        ("(1+i)", "Advance multiplier", "Every cash flow is one period earlier, so multiply by (1+i)."),
                    ],
                    "note": "Rent, leases, and SaaS subscriptions are annuities-due because landlords and software companies prefer getting paid before you move in or hit 'login'.",
                    "copy": [
                        ("PV of annuity-due", "PV - x*(1+i)*(1-(1+i)**(-n))/i"),
                        ("FV of annuity-due", "FV - x*(1+i)*((1+i)**n - 1)/i"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "The annuity-due $\\ddot{a}_{\\overline{n}|}$ pays 1 at $t = 0, 1, \\dots, n-1$. "
                        "It equals $(1+i)$ times the annuity-immediate, and uses $d$ (not $i$) in its denominator."
                    ),
                    "formulas": [
                        ("PV factor", "\\ddot{a}_{\\overline{n}|i} = \\dfrac{1-v^n}{d} = (1+i)\\,a_{\\overline{n}|i}"),
                        ("FV factor", "\\ddot{s}_{\\overline{n}|i} = \\dfrac{(1+i)^n-1}{d} = (1+i)\\,s_{\\overline{n}|i}"),
                        ("Discount rate identity", "d = \\dfrac{i}{1+i} = iv"),
                        ("Perpetuity-due", "\\ddot{a}_{\\overline{\\infty}|} = \\dfrac{1}{d}"),
                    ],
                    "vars": [
                        ("\\ddot{a}_{\\overline{n}|}", "Annuity-due factor", "PV of 1/period, n periods, paid at start."),
                        ("\\ddot{s}_{\\overline{n}|}", "Accumulation factor (due)", "FV at t=n."),
                        ("d", "Effective discount rate", "d = iv = 1-v."),
                    ],
                    "note": "The due factor uses $d$ in the denominator; arrears uses $i$.",
                    "copy": [
                        ("PV of annuity-due", "PV - x*(1+i)*(1-(1+i)**(-n))/i"),
                    ],
                },
            },
            {
                "id": "perpetuity",
                "name": "Perpetuity",
                "layman": {
                    "intro": (
                        "A perpetuity pays $x$ forever. Despite infinite payments, "
                        "the present value is finite because distant payments are heavily discounted."
                    ),
                    "formulas": [
                        ("Perpetuity — arrears", "\\mathrm{PV} = \\dfrac{x}{i}"),
                        ("Perpetuity — advance", "\\mathrm{PV} = \\dfrac{x(1+i)}{i}"),
                        ("Growing perpetuity (g < i)", "\\mathrm{PV} = \\dfrac{x}{i-g}"),
                    ],
                    "vars": [
                        ("x", "Level payment", "Amount paid each period."),
                        ("i", "Effective rate per period", ""),
                        ("g", "Growth rate per period", "For growing perpetuity; must have g < i."),
                    ],
                    "note": "The growing perpetuity (Gordon Growth Model) is widely used in equity valuation for dividend discount models (I also don't know what this means).",
                    "copy": [
                        ("Level perpetuity (arrears)", "PV - x/i"),
                        ("Growing perpetuity", "PV - x/(i - g)"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Perpetuity-immediate: $a_{\\overline{\\infty}|} = \\frac{1}{i}$. "
                        "Perpetuity-due: $\\ddot{a}_{\\overline{\\infty}|} = \\frac{1}{d}$. "
                        "Both follow from taking $n \\to \\infty$ in the finite annuity formulae."
                    ),
                    "formulas": [
                        ("Perpetuity-immediate", "a_{\\overline{\\infty}|i} = \\lim_{n\\to\\infty}a_{\\overline{n}|} = \\dfrac{1}{i}"),
                        ("Perpetuity-due", "\\ddot{a}_{\\overline{\\infty}|i} = \\dfrac{1}{d} = \\dfrac{1+i}{i}"),
                    ],
                    "vars": [
                        ("i", "Effective periodic rate", ""),
                        ("d", "Discount rate", "d = $\\dfrac{i}{1+i}$."),
                    ],
                    "note": "Limit follows from $v^n \\to 0$ as $n \\to \\infty$ (since $0 < v < 1$ for $i > 0$).",
                    "copy": [
                        ("Perpetuity-immediate", "PV - x/i"),
                    ],
                },
            },
        ],
    },
    {
        "category": "Annuities — Increasing",
        "icon": "📊",
        "items": [
            {
                "id": "increasing_annuity",
                "name": "Geometrically Increasing Annuity",
                "layman": {
                    "intro": (
                        "Each group of $f_p$ payments is level, then the level steps up by factor $(1+g)$ "
                        "every growth period. $f_p$ = payment frequency per year, "
                        "$f_g$ = growth frequency per year, $g$ = growth rate per growth period, "
                        "$x$ = first payment."
                    ),
                    "formulas": [
                        ("Present Value (arrears)",
                         "\\mathrm{PV} = x\\cdot v\\cdot"
                         "\\underbrace{\\left[\\dfrac{1-v^{f_p/f_g}}{1-v}\\right]}_{\\text{within-group}}"
                         "\\cdot"
                         "\\underbrace{\\left[\\dfrac{1-\\left[(1+g)v^{f_p/f_g}\\right]^{n\\cdot f_g}}{1-(1+g)v^{f_p/f_g}}\\right]}_{\\text{between-group}}"),
                        ("Future Value", "\\mathrm{FV} = \\mathrm{PV}\\cdot(1+i/f_p)^{n\\cdot f_p}"),
                        ("Advance version", "\\mathrm{PV}_{\\text{adv}} = \\mathrm{PV}_{\\text{arr}}\\cdot(1+i/f_p)"),
                    ],
                    "vars": [
                        ("x", "First payment", "Amount of the very first payment."),
                        ("i", "Nominal annual rate", "Decimal; periodic rate = $i/f_p$ per payment."),
                        ("f_p", "Payment frequency", "Payments per year — e.g. 12 for monthly."),
                        ("f_g", "Growth frequency", "How many times per year the level steps up."),
                        ("g", "Growth rate per growth period", "Decimal — e.g. 0.06 for 6% p.a. if $f_g = 1$."),
                        ("n", "Duration (years)", "Total annuity length."),
                        ("v", "Per-payment discount factor", "v = $(1+i/f_p)^{-1}$."),
                    ],
                    "note": "Use the Increasing Annuity tab to solve for any of x, PV, FV, g, i, or n directly.",
                    "copy": [
                        ("Direct Solve — use Annuity tab", "# See Annuity tab → Increasing Annuity"),
                        ("PV formula (symbolic)", "PV - x/(1+i/fp)*((1-(1/(1+i/fp))**(fp/fg))/(1-1/(1+i/fp)))*((1-((1+g)*(1/(1+i/fp))**(fp/fg))**(n*fg))/(1-(1+g)*(1/(1+i/fp))**(fp/fg)))"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Geometrically escalating cash flows. University notation: "
                        "$k = f_p/f_g$ (payments per growth period), $m = f_g$ (growth periods/year), "
                        "$j = i^{(p)}/p$ (periodic payment rate), $N = n\\cdot m$ (total growth periods). "
                        "Two cases: normal-then-increasing (first block level at x) "
                        "and increasing-immediate (first block already inflated by (1+g))."
                    ),
                    "formulas": [
                        ("Modified yield definitions",
                         "v^{*} = \\frac{1+g}{\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p/m}} \\qquad i^{*} = \\frac{\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p/m}}{1+g} - 1"),
                        ("Normal then increasing — compact",
                         "\\mathrm{PV} = x\\cdot a_{\\overline{k}|j}\\cdot\\ddot{a}_{\\overline{N}|i^{*}}"),
                        ("Normal then increasing — expanded",
                         "\\mathrm{PV} = x\\cdot\\left[\\frac{1-\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{-k}}{\\dfrac{i^{(p)}}{p}}\\right]\\cdot\\left[\\frac{1-(v^{*})^{N}}{1-v^{*}}\\right]"),
                        ("Increasing immediate — compact",
                         "\\mathrm{PV} = x(1+g)\\cdot a_{\\overline{k}|j}\\cdot\\ddot{a}_{\\overline{N}|i^{*}}"),
                        ("Increasing immediate — alternative",
                         "\\mathrm{PV} = x\\cdot\\left(1+\\dfrac{i^{(p)}}{p}\\right)^{p/m}\\cdot a_{\\overline{k}|j}\\cdot a_{\\overline{N}|i^{*}}"),
                    ],
                    "vars": [
                        ("k",                            "Payments per growth period",     "k = $f_p/f_g$."),
                        ("m",                            "Growth periods per year",         "m = $f_g$."),
                        ("j",                            "Periodic payment rate",           "j = $i^{(p)}/p$."),
                        ("N",                            "Total growth periods",            "N = n\\cdot m."),
                        ("g",                            "Growth rate per growth period",   "Same as layman g."),
                        ("v^{*}",                        "Modified discount factor",        "$v^{*} = (1+g)/(1+j)^k$."),
                        ("i^{*}",                        "Modified interest rate",          "$i^{*} = 1/v^{*} - 1$."),
                        ("a_{\\overline{k}|j}",        "Level annuity (k periods at j)",  "PV of k level payments."),
                        ("\\ddot{a}_{\\overline{N}|i^{*}}", "Annuity-due (N periods at $i^{*}$)", "Values at start of growth block."),
                    ],
                    "note": (
                        "Normal-then-increasing: first payment x, grows by (1+g) after each growth period. "
                        "Increasing-immediate: first payment is x(1+g) — stream is already inflated. "
                        "The annuity-due factor in compact form values at the START of each growth block."
                    ),
                    "copy": [
                        ("Increasing Annuity tab → Direct Solve", "# See Annuity tab → Increasing Annuity"),
                    ],
                },
            },
        ],
    },
    {
        "category": "Loans & Amortisation",
        "icon": "🏦",
        "items": [
            {
                "id": "loan_payment",
                "name": "Level Payment (Mortgage Formula)",
                "layman": {
                    "intro": (
                        "A loan $L$ is repaid in $n$ equal instalments $X$, each at the end of a period. "
                        "The loan is fully amortised when the PV of all payments equals $L$: "
                        "$L = X \\cdot a_{\\overline{n}|i}$."
                    ),
                    "formulas": [
                        ("Payment from loan amount", "X = \\dfrac{L\\cdot i}{1-v^{n}}"),
                        ("Loan from payment", "L = X\\cdot\\dfrac{1-v^{n}}{i}"),
                        ("Number of periods", "n = -\\dfrac{\\ln\\!\\left(1-\\dfrac{Li}{X}\\right)}{\\ln(1+i)}"),
                    ],
                    "vars": [
                        ("L", "Loan amount / Principal", "The initial borrowed amount."),
                        ("X", "Periodic payment", "Equal instalment each period."),
                        ("i", "Effective rate per period", "Monthly payments at 12% p.a. nominal → $i$ = 1%."),
                        ("n", "Number of periods", "Total repayment periods."),
                        ("v", "Discount factor", "v = $(1+i)^{-1}$."),
                    ],
                    "note": "The Loan Engine tab computes the full amortisation schedule, outstanding balance, and interest/capital split.",
                    "copy": [
                        ("Payment from L, i, n", "X - L*i/(1-(1+i)**(-n))"),
                        ("Loan from X, i, n", "L - X*(1-(1+i)**(-n))/i"),
                        ("n from L, X, i", "n - (-log(1 - L*i/X))/log(1+i)"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "A loan amortised by $n$ level payments $X$ in arrears: $L = X \\cdot a_{\\overline{n}|i}$. "
                        "For advance (annuity-due): $L = X \\cdot \\ddot{a}_{\\overline{n}|i}$."
                    ),
                    "formulas": [
                        ("Arrears (immediate)", "L = X\\cdot a_{\\overline{n}|i} = X\\cdot\\dfrac{1-v^n}{i}"),
                        ("Advance (due)", "L = X\\cdot\\ddot{a}_{\\overline{n}|i} = X\\cdot(1+i)\\cdot\\dfrac{1-v^n}{i}"),
                    ],
                    "vars": [
                        ("L", "Loan principal", ""),
                        ("X", "Level instalment", ""),
                        ("a_{\\overline{n}|i}", "Annuity-immediate factor", ""),
                        ("\\ddot{a}_{\\overline{n}|i}", "Annuity-due factor", ""),
                    ],
                    "note": "Advance loan: multiply the arrears payment by $(1+i)^{-1}$ to get the smaller advance instalment.",
                    "copy": [
                        ("Arrears payment", "X - L*i/(1-(1+i)**(-n))"),
                        ("Advance payment", "X - L*i/((1+i)*(1-(1+i)**(-n)))"),
                    ],
                },
            },
            {
                "id": "loan_balance",
                "name": "Outstanding Balance & Interest Split",
                "layman": {
                    "intro": (
                        "The outstanding balance $B_k$ after $k$ payments can be found two ways — "
                        "both give identical answers. "
                        "Prospective (forward-looking): PV of remaining payments. "
                        "Retrospective (backward-looking): original loan grown less payments made."
                    ),
                    "formulas": [
                        ("Prospective balance", "B_k = X\\cdot\\dfrac{1-v^{n-k}}{i}"),
                        ("Retrospective balance", "B_k = L(1+i)^{k} - X\\cdot\\dfrac{(1+i)^{k}-1}{i}"),
                        ("Recursion", "B_k = B_{k-1}(1+i) - X"),
                        ("Interest component", "I_k = i\\cdot B_{k-1}"),
                        ("Capital component", "C_k = X - I_k"),
                    ],
                    "vars": [
                        ("B_k", "Outstanding balance after k payments", ""),
                        ("I_k", "Interest portion of k-th payment", ""),
                        ("C_k", "Capital (principal) portion of k-th payment", ""),
                        ("L", "Original loan", ""),
                        ("X", "Periodic payment", ""),
                        ("i", "Periodic rate", ""),
                        ("n", "Total periods", ""),
                        ("k", "Current period", "1 ≤ k ≤ n."),
                    ],
                    "note": "Prospective method is faster when X and remaining term ($n-k$) are known. Both methods give exactly the same $B_k$ [Except when i try it in a test :(].",
                    "copy": [
                        ("Prospective balance", "B_k - X*(1-(1+i)**(-(n-k)))/i"),
                        ("Retrospective balance", "B_k - (L*(1+i)**k - X*((1+i)**k - 1)/i)"),
                        ("Interest at period k (need B_prev)", "I_k - i*B_prev"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "Prospective: $B_k = X \\cdot a_{\\overline{n-k}|i}$. "
                        "Retrospective: $B_k = L(1+i)^k - X \\cdot s_{\\overline{k}|i}$. "
                        "The capital component $C_k$ forms a geometric sequence."
                    ),
                    "formulas": [
                        ("Prospective", "B_k = X\\cdot a_{\\overline{n-k}|i}"),
                        ("Retrospective", "B_k = L(1+i)^k - X\\cdot s_{\\overline{k}|i}"),
                        ("Capital component", "C_k = X(1-v^{n-k+1}) = C_1\\cdot(1+i)^{k-1}"),
                        ("Interest component", "I_k = X\\cdot v^{n-k+1}\\cdot\\dfrac{1}{i}\\cdot i = X(1-v^{n-k+1}) \\;\\Leftarrow\\; I_k = i\\cdot B_{k-1}"),
                    ],
                    "vars": [
                        ("B_k", "Balance after k payments", ""),
                        ("I_k", "Interest component of k-th payment", "$I_k = i\\cdot B_{k-1}$."),
                        ("C_k", "Capital component", "$C_k = X - I_k$. Geometric: $C_{k+1} = C_k(1+i)$."),
                        ("s_{\\overline{k}|}", "Accumulation factor", "$s_{\\overline{k}|} = ((1+i)^k-1)/i$."),
                    ],
                    "note": "The capital components form a geometric sequence: $C_{k+1} = C_k\\cdot(1+i)$. Each period's principal repaid grows by the interest factor.",
                    "copy": [
                        ("Prospective balance", "B_k - X*(1-(1+i)**(-(n-k)))/i"),
                    ],
                },
            },
            {
                "id": "geometric_mean_rate",
                "name": "Geometric Mean Rate",
                "layman": {
                    "intro": (
                        "When an investment earns different rates over different sub-periods, "
                        "the geometric mean rate is the single constant effective rate that "
                        "produces the same total accumulation."
                    ),
                    "formulas": [
                        ("Definition", "(1+\\bar{i})^{T} = \\prod_{k=1}^{N}(1+i_k)^{t_k}"),
                        ("Solving for mean rate", "\\bar{i} = \\left[\\prod_{k=1}^{N}(1+i_k)^{t_k}\\right]^{1/T}-1"),
                        ("Total time", "T = \\sum_{k=1}^{N}t_k"),
                    ],
                    "vars": [
                        ("\\bar{i}", "Geometric mean rate", "Single equivalent constant effective rate."),
                        ("i_k", "Rate in sub-period k", "Effective annual rate during period k."),
                        ("t_k", "Duration of sub-period k (years)", ""),
                        ("T", "Total duration", "Sum of all sub-period lengths."),
                        ("N", "Number of sub-periods", ""),
                    ],
                    "note": "The Mean Rate tab computes this. The arithmetic mean overstates multi-period performance — the geometric mean accounts for compounding across changing rates.",
                    "copy": [
                        ("Two-period example", "(1+i_mean)**T - (1+i1)**t1*(1+i2)**t2"),
                        ("Three-period example", "(1+i_mean)**T - (1+i1)**t1*(1+i2)**t2*(1+i3)**t3"),
                    ],
                },
                "actuarial": {
                    "intro": (
                        "The geometric mean follows from the time-consistency of compound interest: "
                        "$A(0,T) = A(0,t_1)\\cdot A(t_1,t_2)\\cdots A(t_{N-1},T)$."
                    ),
                    "formulas": [
                        ("Accumulation product", "A(0,T) = \\prod_{k=1}^{N}A(t_{k-1},t_k)"),
                        ("Geometric mean", "(1+\\bar{i}) = \\left[\\prod_k(1+i_k)^{t_k}\\right]^{1/T}"),
                        ("Under variable force", "A(0,T) = \\exp\\!\\left(\\int_{0}^{T}\\delta(s)\\,\\mathrm{d}s\\right)"),
                    ],
                    "vars": [
                        ("A(s,t)", "Accumulation from s to t", "$A(s,t) = (1+i)^{t-s}$ under constant $i$."),
                        ("\\bar{i}", "Geometric mean rate", ""),
                    ],
                    "note": "Under variable force: mean force $\\bar{\\delta} = \\frac{1}{T}\\int_0^T \\delta(s)\\mathrm{d}s$. The geometric mean rate satisfies $e^{T\\cdot\\bar{\\delta}} = A(0,T)$.",
                    "copy": [
                        ("Geometric mean rate", "(1+i_mean)**T - (1+i1)**t1*(1+i2)**t2"),
                    ],
                },
            },
        ],
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# HTML BUILDER  (module-level function)
# ─────────────────────────────────────────────────────────────────────────────

def _formula_welcome_html(cp: dict) -> str:
    bg = cp['C_BLACK']; slate = cp['C_SLATE']; cyan = cp['C_CYAN']
    return (
        f"<!DOCTYPE html><html><head>"
        f"<style>*{{margin:0;padding:0;box-sizing:border-box}}"
        f"body{{background:{bg};color:{slate};font-family:'Inter',sans-serif;"
        f"display:flex;flex-direction:column;justify-content:center;"
        f"align-items:center;height:100vh;gap:16px;text-align:center;padding:40px}}"
        f"h2{{color:{cyan};font-size:1.2em}}</style></head><body>"
        f"<span style='font-size:3em;'>📐</span>"
        f"<h2>Financial Mathematics Reference</h2>"
        f"<p>Select a formula from the list on the left.</p>"
        f"<p style='font-size:.85em;'>Toggle between Layman and Actuarial notation above.</p>"
        f"</body></html>"
    )


def _build_formula_html(item: dict, notation: str, cp: dict) -> str:
    data = item.get(notation) or item.get('layman', {})
    bg      = cp['C_BLACK']
    text    = cp['C_WHITE']
    cyan    = cp['C_CYAN']
    slate   = cp['C_SLATE']
    yellow  = cp['C_YELLOW']
    emerald = cp['C_EMERALD']
    darker  = cp['C_DARKER_BG']
    border  = cp['C_BORDER_333']
    police  = cp['C_POLICE']

    CSS = (
        f"*{{box-sizing:border-box;margin:0;padding:0}}"
        f"body{{background:{bg};color:{text};font-family:'Inter',sans-serif;"
        f"padding:24px 28px;line-height:1.65;font-size:14px;max-width:900px}}"
        f"h1{{color:{cyan};font-size:1.35em;margin-bottom:4px}}"
        f".badge{{display:inline-block;font-size:.72em;padding:2px 9px;"
        f"border-radius:3px;margin-bottom:14px}}"
        f".lay{{background:{cyan}22;color:{cyan}}}"
        f".act{{background:{yellow}22;color:{yellow}}}"
        f".intro{{color:{slate};margin-bottom:18px;font-size:.93em}}"
        f"h2{{font-size:.8em;color:{slate};text-transform:uppercase;"
        f"letter-spacing:.08em;margin:20px 0 8px;"
        f"border-bottom:1px solid {border};padding-bottom:4px}}"
        f".fcard{{background:{darker};border:1px solid {border};"
        f"border-radius:6px;padding:14px 16px;margin:6px 0;overflow-x:auto}}"
        f".flbl{{font-size:.74em;color:{slate};text-transform:uppercase;"
        f"letter-spacing:.05em;margin-bottom:6px}}"
        f".vtable{{width:100%;border-collapse:collapse;font-size:.88em}}"
        f".vtable td{{padding:5px 8px;border-bottom:1px solid {border}22;vertical-align:top}}"
        f".vsym{{color:{cyan};font-weight:bold;white-space:nowrap;width:130px}}"
        f".vname{{color:{yellow};width:180px}}"
        f".vdesc{{color:{slate}}}"
        f".note{{border-left:3px solid {yellow};padding:10px 14px;"
        f"margin:14px 0;font-size:.88em;color:{slate};"
        f"background:{yellow}0d;border-radius:0 4px 4px 0}}"
        f".cbox{{background:#080808;border:1px solid {emerald}44;"
        f"border-radius:6px;padding:9px 12px;margin:5px 0;"
        f"display:flex;align-items:center;gap:10px;flex-wrap:wrap}}"
        f".clbl{{font-size:.76em;color:{slate};flex-shrink:0;min-width:80px}}"
        f".ccode{{font-family:'Fira Code','JetBrains Mono',monospace;"
        f"color:{emerald};font-size:.88em;flex:1;word-break:break-all}}"
        f".cbtn{{background:{emerald}22;border:1px solid {emerald};"
        f"color:{emerald};border-radius:4px;padding:3px 10px;"
        f"cursor:pointer;font-size:.78em;flex-shrink:0;white-space:nowrap}}"
        f".cbtn:hover{{background:{emerald}44}}"
        f".katex{{color:{text}}}"
        f".katex-display{{overflow-x:auto;margin:4px 0}}"
    )

    # Synchronous textarea+execCommand - reliable in QWebEngineView
    JS_CPX = (
        "function cpx(code,btn){"
        "var ta=document.createElement('textarea');"
        "ta.value=code;"
        "ta.style.cssText='position:fixed;top:-999px;opacity:0;';"
        "document.body.appendChild(ta);ta.focus();ta.select();"
        "var ok=false;try{ok=document.execCommand('copy');}catch(e){}"
        "document.body.removeChild(ta);"
        "btn.textContent=ok?'\\u2713 Copied':'\\u2716 Failed';"
        "setTimeout(function(){btn.textContent='\\ud83d\\udccb Copy';},1400);}"
    )

    # Auto-wrap \\cmd LaTeX patterns ONLY if explicit '$' delimiters are absent
    JS_RENDER = (
        "document.addEventListener('DOMContentLoaded',function(){"
        "document.querySelectorAll('.intro,.note,.vdesc').forEach(function(el){"
        "  if (el.innerHTML.includes('$')) return;"  # <-- EXCEPTION: Skip if already delimited
        "  el.innerHTML=el.innerHTML"
        "    .replace(/(\\\\[a-zA-Z]+(?:\\{[^<>{}]*\\})*)/g,' $$$1$$ ');"
        "});"
        "renderMathInElement(document.body,{"
        "  delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],"
        "  throwOnError:false,strict:false"
        "});"
        "});"
    )

    parts = [
        "<!DOCTYPE html><html><head>",
        "<link rel='stylesheet' href='https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css'>",
        "<script src='https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js'></script>",
        "<script src='https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js'></script>",
        f"<style>{CSS}</style>",
        f"<script>{JS_CPX}</script>",
        "</head><body>",
    ]

    icon = item.get('icon', '')
    parts.append(f"<h1>{icon}&nbsp; {item['name']}</h1>")
    badge_cls  = 'lay' if notation == 'layman' else 'act'
    badge_text = 'Layman Notation' if notation == 'layman' else 'Actuarial Notation'
    parts.append(f"<span class='badge {badge_cls}'>{badge_text}</span>")

    if data.get('intro'):
        parts.append(f"<p class='intro'>{data['intro']}</p>")

    if data.get('formulas'):
        parts.append("<h2>Formulas</h2>")
        for label, latex in data['formulas']:
            parts.append(f"<div class='fcard'><div class='flbl'>{label}</div>$${latex}$$</div>")

    if data.get('vars'):
        parts.append("<h2>Variables</h2><table class='vtable'>")
        for row in data['vars']:
            sym  = row[0]; vname = row[1]
            desc = row[2] if len(row) > 2 else ''
            parts.append(
                f"<tr><td class='vsym'>${sym}$</td>"
                f"<td class='vname'>{vname}</td>"
                f"<td class='vdesc'>{desc}</td></tr>"
            )
        parts.append("</table>")

    if data.get('note'):
        parts.append(f"<div class='note'>&#x1F4A1;&nbsp; {data['note']}</div>")

    if data.get('copy'):
        parts.append("<h2>Variable Calculator Expressions</h2>")
        parts.append(
            f"<p style='color:{slate};font-size:.82em;margin-bottom:8px;'>"
            "Paste into the Variable Calculator tab. "
            "Leave the target variable blank - the solver finds it.</p>"
        )
        for label, code in data['copy']:
            safe = code.replace("\\", "\\\\").replace("'", "\\'")
            parts.append(
                f"<div class='cbox'>"
                f"<span class='clbl'>{label}</span>"
                f"<code class='ccode'>{code}</code>"
                f"<button class='cbtn' onclick=\"cpx('{safe}',this)\">&#x1F4CB; Copy</button>"
                f"</div>"
            )

    parts.append(f"<script>{JS_RENDER}</script></body></html>")
    return ''.join(parts)


# ─────────────────────────────────────────────────────────────────────────────
# SYMBOL PALETTE GROUPS  (module-level constant, used by init_calculator_tab)
# ─────────────────────────────────────────────────────────────────────────────

# Tuple schema: (button_label, text_to_insert, cursor_backstep_from_end)
_CALC_SYMBOL_GROUPS = [
    ("CONST",    [("π", "π", 0), ("e", "e", 0), ("∞", "∞", 0), ("Ans", "Ans", 0)]),
    ("OPS",      [("×", "×", 0), ("÷", "÷", 0), ("%", "%", 0), ("xⁿ", "^", 0),
                  ("x²", "²", 0), ("x!", "!", 0), ("[ ]", "[]", 1), ("{ }", "{}", 1)]),
    ("MATH",     [("√", "sqrt()", 1), ("|x|", "abs()", 1),
                  ("⌊x⌋", "floor()", 1), ("⌈x⌉", "ceil()", 1)]),
    ("TRIG",     [("sin", "sin()", 1), ("cos", "cos()", 1), ("tan", "tan()", 1),
                  ("asin", "asin()", 1), ("acos", "acos()", 1), ("atan", "atan()", 1),
                  ("atan2", "atan2(, )", 3), ("sinh", "sinh()", 1), ("cosh", "cosh()", 1)]),
    ("LOG",      [("ln", "ln()", 1), ("log₁₀", "log10()", 1),
                  ("log₂", "log2()", 1), ("logₐ", "log(, )", 3), ("eˣ", "exp()", 1)]),
    ("CALC",     [("∫", "∫(, (x, 0, 1))", 12), ("d/dx", "diff(, x)", 4),
                  ("Σ", "Sum(, (k, 1, 10))", 13), ("∏", "Product(, (k, 1, 5))", 12)]),
]

_RATE_VAR_EXACT = {"i", "r", "g", "j", "d", "delta", "rate", "interest", "yield", "apr", "ear"}


def _is_rate_var(name: str) -> bool:
    low = name.lower()
    return (
            low in _RATE_VAR_EXACT
            or low.startswith(("i_", "r_", "rate_"))
            or low.endswith(("_rate", "_pct"))
    )


def _build_var_katex_shell(cp_dict: dict) -> str:
    """Persistent, zero-reload KaTeX display for Variable Calc previews & multi-root results."""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<style>
  :root {{
    --bg: {cp_dict['C_BLACK']}; --card: {cp_dict['C_DARKER_BG']};
    --border: {cp_dict['C_BORDER_333']}; --text: {cp_dict['C_WHITE']};
    --slate: {cp_dict['C_SLATE']}; --cyan: {cp_dict['C_CYAN']};
    --emerald: {cp_dict['C_EMERALD']}; --crimson: {cp_dict['C_CRIMSON']};
    --yellow: {cp_dict['C_YELLOW']};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: var(--bg); color: var(--text);
    font-family: 'Inter', 'Segoe UI', sans-serif;
    padding: 12px 16px; min-height: 100vh;
    display: flex; align-items: center; justify-content: center;
  }}
  .panel {{
    width: 100%; background: var(--card);
    border: 1px solid var(--border); border-left: 3px solid var(--cyan);
    border-radius: 10px; padding: 14px 18px;
  }}
  .panel.err {{ border-left-color: var(--crimson); }}
  .hdr {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 8px; font-size: 10px; color: var(--slate);
    text-transform: uppercase; letter-spacing: 0.08em;
  }}
  .badge {{
    padding: 2px 8px; border-radius: 4px; font-weight: 700;
    background: rgba(4, 207, 41, 0.14); color: var(--emerald);
    border: 1px solid rgba(4, 207, 41, 0.4);
  }}
  .eq-box {{ text-align: center; padding: 6px 0; overflow-x: auto; font-size: 1.2em; }}
  .roots {{
    display: flex; flex-wrap: wrap; gap: 8px; justify-content: center;
    margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--border);
  }}
  .root-chip {{
    background: rgba(63, 224, 224, 0.08); border: 1px solid var(--border);
    border-radius: 7px; padding: 6px 12px; display: flex; align-items: center; gap: 10px;
  }}
  .root-chip.primary {{
    border-color: var(--cyan); box-shadow: 0 0 12px rgba(63, 224, 224, 0.18);
  }}
  .root-val {{
    font-family: 'JetBrains Mono', monospace; font-size: 1.15em;
    font-weight: 700; color: var(--cyan);
  }}
  .cbtn {{
    background: transparent; color: var(--slate); border: 1px solid var(--border);
    border-radius: 4px; padding: 2px 7px; font-size: 10px; cursor: pointer;
  }}
  .cbtn:hover {{ color: var(--cyan); border-color: var(--cyan); }}
  .katex {{ color: var(--text); }}
</style>
</head>
<body>
<div id="root" class="panel">
  <div class="hdr"><span>Symbolic Equation Sandbox</span></div>
  <div class="eq-box" style="color:var(--slate);font-size:13px;">
    Enter any equation with (), [], or {{}} &mdash; e.g. <code>FV = PV * {{1 + [i/p]}}^[p*n]</code>
  </div>
</div>
<script>
  function cpx(txt, btn) {{
    const ta = document.createElement('textarea');
    ta.value = txt; ta.style.cssText = 'position:fixed;top:-999px;opacity:0;';
    document.body.appendChild(ta); ta.focus(); ta.select();
    try {{ document.execCommand('copy'); }} catch (e) {{}}
    document.body.removeChild(ta);
    const old = btn.textContent; btn.textContent = '✓';
    setTimeout(() => btn.textContent = old, 1100);
  }}
  function setThemeVars(vars) {{
    const root = document.documentElement.style;
    for (const [k, v] of Object.entries(vars)) root.setProperty(k, v);
  }}
  function renderVarView(p) {{
    const box = document.getElementById('root');
    if (p.error) {{
      box.className = 'panel err';
      box.innerHTML = `<div class="hdr"><span>Solver Error</span></div>` +
        `<div style="color:var(--crimson);font-family:monospace;font-size:13px;">${{p.error}}</div>`;
      return;
    }}
    box.className = 'panel';
    box.innerHTML = '';

    const hdr = document.createElement('div');
    hdr.className = 'hdr';
    const left = document.createElement('span');
    left.textContent = p.subtitle || 'Live Equation Preview';
    hdr.appendChild(left);

    const right = document.createElement('div');
    right.style.cssText = 'display:flex;gap:6px;align-items:center;';
    if (p.badge) {{
      const b = document.createElement('span');
      b.className = 'badge'; b.textContent = p.badge;
      right.appendChild(b);
    }}
    if (p.eq_tex) {{
      const bt = document.createElement('button');
      bt.className = 'cbtn'; bt.textContent = 'Copy TeX';
      bt.onclick = () => cpx(p.eq_tex, bt);
      right.appendChild(bt);
    }}
    hdr.appendChild(right);
    box.appendChild(hdr);

    const eqDiv = document.createElement('div');
    eqDiv.className = 'eq-box';
    katex.render(p.eq_tex, eqDiv, {{ displayMode: true, throwOnError: false }});
    box.appendChild(eqDiv);

    if (p.roots && p.roots.length > 0) {{
      const row = document.createElement('div');
      row.className = 'roots';
      p.roots.forEach(rt => {{
        const chip = document.createElement('div');
        chip.className = 'root-chip' + (rt.is_primary ? ' primary' : '');
        const sym = document.createElement('span');
        katex.render(`${{p.target_tex}} =`, sym, {{ displayMode: false, throwOnError: false }});
        const val = document.createElement('span');
        val.className = 'root-val'; val.textContent = rt.display;
        const cpBtn = document.createElement('button');
        cpBtn.className = 'cbtn'; cpBtn.textContent = 'Copy';
        cpBtn.onclick = () => cpx(rt.raw, cpBtn);
        chip.appendChild(sym); chip.appendChild(val); chip.appendChild(cpBtn);
        row.appendChild(chip);
      }});
      box.appendChild(row);
    }}
  }}
</script>
</body>
</html>"""

def _classify_exact_and_numeric(sym_val: sp.Expr | None, raw, dp: int) -> tuple[str | None, str, str]:
    """
    Returns (exact_latex_or_None, formatted_decimal, raw_copy_string).
    Shows an Exact pill only when the symbolic form carries genuine structure
    beyond a bare integer (e.g. fractions, pi, sqrt, e, logs, complex).
    """
    if isinstance(raw, complex):
        sign = "+" if raw.imag >= 0 else "-"
        formatted = f"{raw.real:,.{dp}f} {sign} {abs(raw.imag):,.{dp}f}i"
        raw_str = str(raw)
    else:
        try:
            formatted = f"{float(raw):,.{dp}f}"
        except Exception:
            formatted = str(raw)
        raw_str = str(raw).rstrip("0").rstrip(".") if "." in str(raw) else str(raw)
        if raw_str in ("", "-0"):
            raw_str = "0"

    if sym_val is None:
        return None, formatted, raw_str

    show_exact = False
    if sym_val.has(sp.pi, sp.E, sp.I, sp.log, sp.sin, sp.cos, sp.tan, sp.gamma):
        show_exact = True
    elif isinstance(sym_val, sp.Rational) and sym_val.q != 1:
        q = int(sym_val.q)
        while q % 2 == 0:
            q //= 2
        while q % 5 == 0:
            q //= 5
        show_exact = (q != 1) or (len(str(sym_val.q)) <= 4)
    elif sym_val.atoms(sp.Pow):
        show_exact = True

    return (sp.latex(sym_val) if show_exact else None), formatted, raw_str

def _build_calc_katex_shell(cp_dict: dict) -> str:
    """Persistent, theme-reactive KaTeX calculation tape shell for Quick Calc."""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<style>
  :root {{
    --bg: {cp_dict['C_BLACK']};
    --card: {cp_dict['C_DARKER_BG']};
    --card-hi: {cp_dict['C_BG_1A1A1A']};
    --border: {cp_dict['C_BORDER_333']};
    --text: {cp_dict['C_WHITE']};
    --slate: {cp_dict['C_SLATE']};
    --cyan: {cp_dict['C_CYAN']};
    --purple: {cp_dict['C_PURPLE']};
    --emerald: {cp_dict['C_EMERALD']};
    --crimson: {cp_dict['C_CRIMSON']};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: var(--bg); color: var(--text);
    font-family: 'Inter', 'Segoe UI', sans-serif;
    padding: 14px 16px; min-height: 100vh;
  }}
  #empty {{
    height: 82vh; display: flex; flex-direction: column;
    justify-content: center; align-items: center; gap: 8px;
    color: var(--slate); text-align: center;
  }}
  #empty .glyph {{ font-size: 2.2em; color: var(--cyan); opacity: 0.7; }}
  #tape {{ display: flex; flex-direction: column; gap: 12px; }}
  .entry {{
    background: linear-gradient(135deg, var(--card) 0%, var(--card-hi) 100%);
    border: 1px solid var(--border);
    border-left: 3px solid var(--cyan);
    border-radius: 10px;
    padding: 14px 18px;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.45);
  }}
  .entry.error {{ border-left-color: var(--crimson); }}
  .meta-row {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 10px; font-size: 11px; color: var(--slate);
    text-transform: uppercase; letter-spacing: 0.08em;
  }}
  .actions {{ display: flex; gap: 6px; }}
  .act-btn {{
    background: transparent; color: var(--slate);
    border: 1px solid var(--border); border-radius: 5px;
    padding: 2px 8px; font-size: 10px; cursor: pointer;
    font-family: 'JetBrains Mono', monospace;
  }}
  .act-btn:hover {{ color: var(--cyan); border-color: var(--cyan); }}
  .expr-line {{
    font-size: 1.15em; padding: 6px 0 10px 0;
    border-bottom: 1px dashed var(--border);
    overflow-x: auto; text-align: left;
  }}
  .res-row {{
    display: flex; align-items: baseline; justify-content: space-between;
    flex-wrap: wrap; gap: 12px; padding-top: 10px;
  }}
  .exact-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(63, 224, 224, 0.09);
    border: 1px solid rgba(63, 224, 224, 0.35);
    border-radius: 6px; padding: 4px 10px; color: var(--cyan);
    font-size: 1.05em;
  }}
  .exact-tag {{
    font-size: 9px; text-transform: uppercase; letter-spacing: 0.08em;
    color: var(--slate); font-weight: 700;
  }}
  .hero-num {{
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 1.45em; font-weight: 700; color: var(--emerald);
    margin-left: auto;
  }}
  .katex {{ color: var(--text); }}
  .exact-pill .katex {{ color: var(--cyan); }}
</style>
</head>
<body>
<div id="empty">
  <div class="glyph">&sum;</div>
  <div style="font-size:14px;font-weight:600;color:var(--text);">Symbolic LaTeX Tape Ready</div>
  <div style="font-size:12px;">Supports (), [], {{}}, &pi;, &radic;, !, %, and chained Ans.</div>
</div>
<div id="tape"></div>
<script>
  function cpx(txt, btn) {{
    const ta = document.createElement('textarea');
    ta.value = txt; ta.style.cssText = 'position:fixed;top:-999px;opacity:0;';
    document.body.appendChild(ta); ta.focus(); ta.select();
    let ok = false; try {{ ok = document.execCommand('copy'); }} catch (e) {{}}
    document.body.removeChild(ta);
    const old = btn.textContent;
    btn.textContent = ok ? '✓ Copied' : '✖ Err';
    setTimeout(() => btn.textContent = old, 1200);
  }}

  function setThemeVars(vars) {{
    const root = document.documentElement.style;
    for (const [k, v] of Object.entries(vars)) root.setProperty(k, v);
  }}

  function clearTape() {{
    document.getElementById('tape').innerHTML = '';
    document.getElementById('empty').style.display = 'flex';
  }}

  function appendCalcCard(p) {{
    document.getElementById('empty').style.display = 'none';
    const tape = document.getElementById('tape');
    const card = document.createElement('div');
    card.className = 'entry' + (p.error ? ' error' : '');

    if (p.error) {{
      card.innerHTML =
        `<div class="meta-row"><span>#${{p.idx}} &middot; Parse / Eval Error</span></div>` +
        `<div style="color:var(--crimson);font-family:monospace;font-size:13px;">${{p.error}}</div>`;
      tape.appendChild(card);
      window.scrollTo(0, document.body.scrollHeight);
      return;
    }}

    const meta = document.createElement('div');
    meta.className = 'meta-row';
    meta.innerHTML = `<span>#${{p.idx}} &middot; ${{p.timestamp}}</span>`;
    const acts = document.createElement('div');
    acts.className = 'actions';

    const btnVal = document.createElement('button');
    btnVal.className = 'act-btn'; btnVal.textContent = 'Copy Val';
    btnVal.onclick = () => cpx(p.raw_val, btnVal);

    const btnTex = document.createElement('button');
    btnTex.className = 'act-btn'; btnTex.textContent = 'Copy TeX';
    const fullTex = p.exact_tex ? `${{p.in_tex}} = ${{p.exact_tex}} \\approx ${{p.formatted}}` : `${{p.in_tex}} = ${{p.formatted}}`;
    btnTex.onclick = () => cpx(fullTex, btnTex);

    acts.appendChild(btnVal); acts.appendChild(btnTex);
    meta.appendChild(acts);
    card.appendChild(meta);

    const exprDiv = document.createElement('div');
    exprDiv.className = 'expr-line';
    try {{
      katex.render(p.in_tex, exprDiv, {{ displayMode: true, throwOnError: false }});
    }} catch (e) {{
      exprDiv.textContent = p.raw_expr;
    }}
    card.appendChild(exprDiv);

    const resRow = document.createElement('div');
    resRow.className = 'res-row';

    if (p.exact_tex) {{
      const pill = document.createElement('div');
      pill.className = 'exact-pill';
      const tag = document.createElement('span');
      tag.className = 'exact-tag'; tag.textContent = 'Exact';
      const mathSpan = document.createElement('span');
      katex.render(p.exact_tex, mathSpan, {{ displayMode: false, throwOnError: false }});
      pill.appendChild(tag); pill.appendChild(mathSpan);
      resRow.appendChild(pill);
    }}

    const hero = document.createElement('div');
    hero.className = 'hero-num';
    hero.textContent = (p.exact_tex ? '≈ ' : '= ') + p.formatted;
    resRow.appendChild(hero);
    card.appendChild(resRow);

    tape.appendChild(card);
    window.scrollTo(0, document.body.scrollHeight);
  }}
</script>
</body>
</html>"""
# ─────────────────────────────────────────────────────────────────────────────
# Main GUI
# ─────────────────────────────────────────────────────────────────────────────
class ArgentumGUI(QMainWindow):

    # ── construction ──────────────────────────────────────────────────────────

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Argentum")
        self.setWindowIcon(QIcon("../Aesthetics/Argentum_app_icon.ico"))
        self.resize(1100, 720)

        # Core engines
        self.engine       = FinancialEngine()
        self.db           = DatabaseManager()
        self.quote_engine = QuoteManager(self.db)
        self.graph_engine = GraphEngine()

        # Lazy-build tracking
        self._built_tabs: set[int] = set()
        self._switching_tab = False

        # State
        self.last_result   = ""
        self.last_equiv_val = ""
        self.last_periodic_val = ""

        # Build UI
        self.setup_ui()
        self.setup_shortcuts()
        self.apply_styles()

        # Restore default tab
        try:
            idx = int(self.db.get_setting("default_tab_index", "0"))
            self.tabs.setCurrentIndex(idx)
        except Exception:
            pass

        # Startup quote
        match self.db.get_setting("show_quote", "True"):
            case "True":
                level = self.db.get_setting("quote_level", "Default")
                quote = self.quote_engine.get_random_quote(level)
                self.calc_display.append(
                    f"<span style='color:{C_SLATE}; font-style:italic;'>"
                    f"{quote}</span>")
                self.calc_display.append(_section_divider_html())

    # ── tab registration ──────────────────────────────────────────────────────

    def setup_ui(self):
        self.tabs = ScrollableTabBar()
        self.setCentralWidget(self.tabs)

        # Tabs built immediately
        self.tabs.addTab(self.init_calculator_tab(), "Quick Calc")  # 0
        self.tabs.addTab(self.init_variable_calc_tab(), "Variable Calc")  # 1
        self.tabs.addTab(self.init_converter_tab(), "Rate Converter")  # 2
        self.tabs.addTab(self.init_mean_rate_tab(), "Mean Rate")  # 3
        self.tabs.addTab(self.init_future_present_tab(), "FV / PV")  # 4
        self.tabs.addTab(self.init_date_time_tab(), "Date / Time")  # 5
        self.tabs.addTab(self.init_history_tab(), "History")  # 6

        # Visuals (lazy)
        self.tabs.addTab(QWidget(), "Visuals")  # 7

        # Annuity
        self.tabs.addTab(self.init_annuity_tab(), "Annuity")  # 8

        # Loan Engine (lazy)
        self.tabs.addTab(QWidget(), "Loan Engine")  # 9

        # Sheet Engine (lazy)
        self.tabs.addTab(QWidget(), "Sheet")  # 10

        self.tabs.addTab(self.init_admin_tab(), "Admin")  # 11
        self.tabs.addTab(self.init_settings_tab(), "Settings")  # 12
        self.tabs.addTab(self.init_aesthetics_tab(), "Aesthetics")  # 13
        self.tabs.addTab(self.init_formulas_tab(), "📖 Formulas")  # 14
        self.tabs.addTab(self.init_help_tab(), "Help")  # 15

        self._apply_tab_colours()
        self.tabs.currentChanged.connect(self.on_tab_changed)

    def _apply_tab_colours(self):
        # 1-based nth-child indices for the 16-tab layout
        self.tabs.tabBar().setStyleSheet(f"""
            QTabBar::tab:nth-child(8)  {{ background-color:{cp['C_EMERALD']}; color:{cp['C_BLACK']}; }}
            QTabBar::tab:nth-child(9)  {{ background-color:{cp['C_ROYAL_BLUE']}; color:{cp['C_WHITE']}; }}
            QTabBar::tab:nth-child(10) {{ background-color:{cp['C_PURPLE']}; color:{cp['C_WHITE']}; }}
            QTabBar::tab:nth-child(11) {{ background-color:{cp['C_ORCHID']}; color:{cp['C_WHITE']}; }}
            QTabBar::tab:nth-child(12) {{ background-color:{cp['C_BOLD_CYAN']}; color:{cp['C_BLACK']}; }}
            QTabBar::tab:nth-child(13) {{ background-color:{cp['C_SLATE']}; color:{cp['C_WHITE']}; }}
            QTabBar::tab:nth-child(14) {{ background-color:{cp['C_CYAN']}; color:{cp['C_BLACK']}; }}
            QTabBar::tab:nth-child(15) {{ background-color:{cp['C_POLICE']}; color:{cp['C_WHITE']}; }}
            QTabBar::tab:nth-child(16) {{ background-color:{cp['C_CRIMSON']}; color:{cp['C_WHITE']}; }}
        """)

    def on_tab_changed(self, index: int):
        match (self._switching_tab, index, index in self._built_tabs):
            case (True, _, _):
                return

            case (False, 7, False):
                self._switching_tab = True
                self.tabs.removeTab(7)
                self.tabs.insertTab(7, self.init_visuals_tab(), "Visuals")
                self._built_tabs.add(7)
                self.tabs.setCurrentIndex(7)
                self._switching_tab = False

            case (False, 9, False):
                self._switching_tab = True
                self.tabs.removeTab(9)
                self.tabs.insertTab(9, self.init_loan_tab(), "Loan Engine")
                self._built_tabs.add(9)
                self.tabs.setCurrentIndex(9)
                self._switching_tab = False

            case (False, 10, False):
                self._switching_tab = True
                self.tabs.removeTab(10)
                self.tabs.insertTab(10, self.init_sheet_tab(), "Sheet")
                self._built_tabs.add(10)
                self.tabs.setCurrentIndex(10)
                self._switching_tab = False

            case (False, 13, _):
                self._switching_tab = True
                self.tabs.removeTab(13)
                self.tabs.insertTab(13, self.init_aesthetics_tab(), "Aesthetics")
                self.tabs.setCurrentIndex(13)
                self._switching_tab = False

            case _:
                pass

    def setup_shortcuts(self):
        QShortcut(QKeySequence(f"{shortcut_key}+Q"), self, self.close)
        QShortcut(QKeySequence("Esc"), self, self.clear_active_input)
        QShortcut(QKeySequence("Return"), self, self.handle_primary_action)
        QShortcut(QKeySequence("Enter"), self, self.handle_primary_action)

        for i in range(1, 10):
            QShortcut(QKeySequence(f"{shortcut_key}+{i}"), self,
                      lambda idx=(i - 1): self.tabs.setCurrentIndex(idx))

        QShortcut(QKeySequence(f"{shortcut_key}+M"), self, lambda: self.tabs.setCurrentIndex(8))  # Annuity
        QShortcut(QKeySequence(f"{shortcut_key}+L"), self, lambda: self.tabs.setCurrentIndex(9))  # Loan Engine
        QShortcut(QKeySequence(f"{shortcut_key}+G"), self, lambda: self.tabs.setCurrentIndex(10))  # Sheet (Grid)
        QShortcut(QKeySequence(f"{shortcut_key}+="), self, lambda: self.tabs.setCurrentIndex(11))  # Admin
        QShortcut(QKeySequence(f"{shortcut_key}+S"), self, lambda: self.tabs.setCurrentIndex(12))  # Settings
        QShortcut(QKeySequence(f"{shortcut_key}+A"), self, lambda: self.tabs.setCurrentIndex(13))  # Aesthetics
        QShortcut(QKeySequence(f"{shortcut_key}+F"), self, lambda: self.tabs.setCurrentIndex(14))  # Formulas
        QShortcut(QKeySequence(f"{shortcut_key}+H"), self, lambda: self.tabs.setCurrentIndex(15))  # Help

    def handle_primary_action(self):
        match self.tabs.currentIndex():
            case 0:
                self.handle_calculation()
            case 1:
                self.handle_variable_calculation()
            case 2:
                self.run_conversion_and_save()
            case 3:
                self.handle_mean_rate_calculation()
            case 4:
                self.handle_fv_calculation()
            case 5:
                self.handle_date_arithmetic()
            case 8:
                self.handle_annuity_calculation()
            case 9:
                self.handle_loan_calculation()
            case 10:
                if hasattr(self, "sheet_formula_bar") and self.sheet_formula_bar.hasFocus():
                    self._commit_sheet_formula_bar()
                elif hasattr(self, "sheet_view") and self.sheet_view.state() == QAbstractItemView.State.EditingState:
                    editor = QApplication.focusWidget()
                    if editor is not None:
                        self.sheet_view.commitData(editor)
                        self.sheet_view.closeEditor(
                            editor, QAbstractItemDelegate.EndEditHint.SubmitModelCache
                        )
            case _:
                pass

    def clear_active_input(self):
        match self.tabs.currentIndex():
            case 0: self.calc_input.clear()
            case 2: self.conv_rate_input.clear()
            case _: pass

    # ─────────────────────────────────────────────────────────────────────────
    # THEME / STYLE APPLICATION
    # ─────────────────────────────────────────────────────────────────────────

    def apply_styles(self):
        global cp, fs, ts, bd, cb, el, active_theme, GLOBAL_STYLE
        global C_BLACK, C_NAVY, C_WHITE, C_SLATE, C_POLICE, C_PURPLE, C_CYAN
        global C_CRIMSON, C_EMERALD, C_YELLOW, C_ORCHID, C_ROYAL_BLUE
        global C_BOLD_CYAN, C_DIMMED, C_SOFT_RED, C_DARKER_BG, C_DARKEST_BG

        active_theme = get_active_theme()
        cp = active_theme["pallet"]
        fs = active_theme["fonts"]
        ts = active_theme["text"]
        bd = active_theme["buttons"]
        cb = active_theme["custom_buttons"]
        el = active_theme["elements"]

        C_BLACK    = cp["C_BLACK"];  C_NAVY     = cp["C_NAVY"]
        C_WHITE    = cp["C_WHITE"];  C_SLATE    = cp["C_SLATE"]
        C_POLICE   = cp["C_POLICE"]; C_PURPLE   = cp["C_PURPLE"]
        C_CYAN     = cp["C_CYAN"];   C_CRIMSON  = cp["C_CRIMSON"]
        C_EMERALD  = cp["C_EMERALD"];C_YELLOW   = cp["C_YELLOW"]
        C_ORCHID   = cp["C_ORCHID"]; C_ROYAL_BLUE = cp["C_ROYAL_BLUE"]
        C_BOLD_CYAN= cp["C_BOLD_CYAN"]; C_DIMMED = cp["C_DIMMED"]
        C_SOFT_RED = cp["C_SOFT_RED"]; C_DARKER_BG  = cp["C_DARKER_BG"]
        C_DARKEST_BG = cp["C_DARKEST_BG"]

        GLOBAL_STYLE = _build_global_style()
        self.setStyleSheet(GLOBAL_STYLE)
        self._apply_tab_colours()

        QFontDatabase.addApplicationFont("fonts/Inter-Regular.ttf")
        QFontDatabase.addApplicationFont("fonts/JetBrainsMono-Regular.ttf")
        font = QFont("Inter", 10)
        match font.family() == "Inter":
            case False: font = QFont("Segoe UI", 10)
        self.setFont(font)
        QApplication.setFont(font)

        import json
        _katex_vars = json.dumps({
            "--bg": cp["C_BLACK"], "--card": cp["C_DARKER_BG"],
            "--card-hi": cp["C_BG_1A1A1A"], "--border": cp["C_BORDER_333"],
            "--text": cp["C_WHITE"], "--slate": cp["C_SLATE"],
            "--cyan": cp["C_CYAN"], "--purple": cp["C_PURPLE"],
            "--emerald": cp["C_EMERALD"], "--crimson": cp["C_CRIMSON"],
        })
        for view in (getattr(self, "calc_latex_view", None),
                     getattr(self, "var_display", None)):
            if view is not None:
                view.page().setBackgroundColor(QColor(cp["C_BLACK"]))
                view.page().runJavaScript(
                    f"if (typeof setThemeVars==='function') setThemeVars({_katex_vars});"
                )

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 0 - Quick Calculator
    # ═════════════════════════════════════════════════════════════════════════

    def init_calculator_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(6)

        # Output mode selector
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Output:"))
        self.calc_mode = QComboBox()
        self.calc_mode.addItems(["Standard", "LaTeX"])
        self.calc_mode.setFixedWidth(120)
        self.calc_mode.currentIndexChanged.connect(self._on_calc_mode_changed)
        mode_row.addWidget(self.calc_mode)
        mode_row.addStretch()
        round_widget, self.calc_round = _make_round_row(6)
        mode_row.addWidget(round_widget)
        layout.addLayout(mode_row)

        # Stacked display: 0=standard text, 1=LaTeX web view
        self.calc_stack = QStackedWidget()

        # Page 0 - standard
        self.calc_display = QTextEdit()
        self.calc_display.setReadOnly(True)
        self.calc_display.setFont(QFont("Fira Code", 12))
        self.calc_display.setStyleSheet(
            f"background-color:{cp['C_BLACK']}; border:1px solid {cp['C_BORDER_333']};"
        )
        self.highlighter = ArgentumHighlighter(self.calc_display.document())
        self.calc_stack.addWidget(self.calc_display)

        # Page 1 - LaTeX  [SWAP 1]
        self.calc_latex_view = QWebEngineView()
        self.calc_latex_view.page().setBackgroundColor(QColor(cp["C_BLACK"]))
        self.calc_latex_view.setStyleSheet(
            f"background-color:{cp['C_BLACK']}; border:1px solid {cp['C_BORDER_333']};"
        )
        self.calc_latex_view.setHtml(_build_calc_katex_shell(cp))
        self._calc_tape_count = 0
        self.calc_stack.addWidget(self.calc_latex_view)

        layout.addWidget(self.calc_stack)

        # ── Symbol Palette ─────────────────────────────────────────────────────
        sym_scroll = QScrollArea()
        sym_scroll.setFixedHeight(52)
        sym_scroll.setWidgetResizable(True)
        sym_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        sym_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sym_scroll.setStyleSheet(
            f"QScrollArea{{background:{cp['C_DARKER_BG']};border:none;"
            f"border-bottom:1px solid {cp['C_BORDER_333']};}}"
        )
        sym_container = QWidget()
        sym_row = QHBoxLayout(sym_container)
        sym_row.setContentsMargins(4, 2, 4, 2)
        sym_row.setSpacing(3)
        _SB = (
            f"QPushButton{{background:{cp['C_BG_1A1A1A']};color:{cp['C_WHITE']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:3px;"
            f"padding:1px 5px;font-size:11px;min-width:22px;max-height:22px;}}"
            f"QPushButton:hover{{background:{cp['C_BORDER_333']};color:{cp['C_CYAN']};}}"
        )
        for _grp, _syms in _CALC_SYMBOL_GROUPS:
            _gl = QLabel(_grp)
            _gl.setStyleSheet(f"color:{cp['C_DIMMED']};font-size:9px;padding:0 2px;")
            sym_row.addWidget(_gl)
            # [SWAP 2]
            for _disp, _ins, _back in _syms:
                _b = QPushButton(_disp)
                _b.setStyleSheet(_SB)
                _b.setToolTip(_ins)
                _b.clicked.connect(
                    lambda _c=False, _t=_ins, _bk=_back: self._insert_into_calc(_t, _bk)
                )
                sym_row.addWidget(_b)
            _sep = QLabel()
            _sep.setFixedWidth(1)
            _sep.setStyleSheet(f"background:{cp['C_BORDER_333']};margin:1px 2px;")
            sym_row.addWidget(_sep)
        sym_row.addStretch()
        sym_scroll.setWidget(sym_container)
        layout.addWidget(sym_scroll)

        # Input
        self.calc_input = QLineEdit()
        self.calc_input.setPlaceholderText(
            "Enter expression…  e.g. [3+5][4+7], 2π, 5!, 50%^2, Ans*2"
        )
        self.calc_input.setFont(QFont("Fira Code", 12))
        self.calc_input.returnPressed.connect(self.handle_calculation)
        layout.addWidget(self.calc_input)

        # Controls
        ctrl = QHBoxLayout()
        calc_btn = QPushButton("Calculate")
        calc_btn.clicked.connect(self.handle_calculation)

        copy_btn = QPushButton("❐ Copy Result")
        copy_btn.clicked.connect(self.copy_last_result)

        clear_input_btn = QPushButton("Clear Input")
        clear_input_btn.setObjectName("Destructive")
        clear_input_btn.clicked.connect(lambda: self.calc_input.clear())

        clear_logs_btn = QPushButton("Clear Logs")
        clear_logs_btn.setObjectName("Destructive")
        clear_logs_btn.clicked.connect(self._clear_calc_logs)  # [SWAP 3]

        ctrl.addWidget(calc_btn, 2)
        ctrl.addWidget(copy_btn, 1)
        ctrl.addWidget(clear_input_btn, 1)
        ctrl.addWidget(clear_logs_btn, 1)
        layout.addLayout(ctrl)
        return widget

    def _clear_calc_logs(self):
        self.calc_display.clear()
        self._calc_tape_count = 0
        self.calc_latex_view.page().runJavaScript("clearTape();")

    def _on_calc_mode_changed(self, idx: int):
        self.calc_stack.setCurrentIndex(idx)

    def handle_calculation(self):
        import json
        expr = self.calc_input.text().strip()
        if not expr:
            return

        extra = {}
        if getattr(self, "last_result_raw", ""):
            extra["Ans"] = self.last_result_raw

        try:
            sym_val, raw = self.engine.evaluator.evaluate_symbolic_and_numeric(
                expr, extra_vars=extra
            )
            dp = self.calc_round.value()
            exact_tex, formatted, raw_str = _classify_exact_and_numeric(sym_val, raw, dp)

            self.last_result = formatted
            self.last_result_raw = raw_str
            self._calc_tape_count += 1

            # Render to BOTH Standard log and LaTeX tape so mode-switching stays synchronized
            self._render_calc_standard(expr, formatted)
            self._render_calc_latex(expr, exact_tex, formatted, raw_str)

            self.db.log_calculation("Quick Calc", "Calculator", expr, raw_str)
            self.calc_input.clear()

        except Exception as e:
            self._calc_tape_count += 1
            self.calc_display.insertHtml(
                f"<div style='color:{cp['C_CRIMSON']};margin-top:5px;'>"
                f"<b>[!] Error:</b> {e}</div>" + _section_divider_html()
            )
            err_payload = json.dumps({"idx": self._calc_tape_count, "error": str(e)})
            self.calc_latex_view.page().runJavaScript(f"appendCalcCard({err_payload});")

    def _render_calc_standard(self, expr: str, formatted: str):
        self.calc_display.insertHtml(
            f"<div style='margin-top:8px;'>"
            f"<b style='color:{cp['C_WHITE']};'>Equation:</b>"
            f"<span style='color:{cp['C_YELLOW']};'> {expr}</span></div>")
        self.calc_display.insertHtml(
            f"<b style='color:{cp['C_WHITE']};'>Result:</b> ")
        cursor = self.calc_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.calc_display.setTextCursor(cursor)
        self._animate_result(formatted)

    def _render_calc_latex(self, expr: str, exact_tex: str | None, formatted: str, raw_str: str):
        import json
        try:
            sym_in = self.engine.evaluator.parse_symbolic(expr, evaluate=False, mode="calc")
            in_tex = sp.latex(sym_in)
        except Exception:
            in_tex = expr.replace("\\", "\\\\")

        payload = {
            "idx": self._calc_tape_count,
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
            "raw_expr": expr,
            "in_tex": in_tex,
            "exact_tex": exact_tex,
            "formatted": formatted,
            "raw_val": raw_str,
            "error": None,
        }
        self.calc_latex_view.page().runJavaScript(
            f"appendCalcCard({json.dumps(payload)});"
        )

    def _animate_result(self, text: str):
        self._typing_text = text
        self._typing_idx  = 0
        if hasattr(self, "_typing_timer") and self._typing_timer.isActive():
            self._typing_timer.stop()
        self._typing_timer = QTimer(self)
        self._typing_timer.timeout.connect(self._type_step)
        self._typing_timer.start(25)

    def _type_step(self):
        cursor = self.calc_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        if self._typing_idx > 0:
            cursor.deletePreviousChar()
        match self._typing_idx < len(self._typing_text):
            case True:
                char = self._typing_text[self._typing_idx]
                cursor.insertHtml(
                    f"<span style='color:{cp['C_PURPLE']};font-weight:bold;'>{char}</span>|")
                self._typing_idx += 1
            case False:
                if self._typing_idx > 0:
                    cursor.deletePreviousChar()
                cursor.insertHtml(_section_divider_html())
                self._typing_timer.stop()
                self.calc_display.verticalScrollBar().setValue(
                    self.calc_display.verticalScrollBar().maximum())

    def copy_last_result(self):
        # Prioritize copying the raw, unrounded value if it exists
        match hasattr(self, 'last_result_raw') and bool(self.last_result_raw):
            case True:
                QApplication.clipboard().setText(self.last_result_raw)
            case False:
                match bool(self.last_result):
                    case True:
                        QApplication.clipboard().setText(self.last_result)

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 1 - Variable Calculator (Formula Solver)
    # ═════════════════════════════════════════════════════════════════════════


    def init_variable_calc_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)

        # Persistent zero-reload KaTeX display
        self.var_display = QWebEngineView()
        self.var_display.page().setBackgroundColor(QColor(cp["C_BLACK"]))
        self.var_display.setFixedHeight(210)
        self.var_display.setHtml(_build_var_katex_shell(cp))
        layout.addWidget(self.var_display)

        # Mini bracket & symbol toolbar (wraps highlighted selection)
        tb = QHBoxLayout()
        tb.setSpacing(4)
        _VB = (
            f"QPushButton{{background:{cp['C_BG_1A1A1A']};color:{cp['C_WHITE']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:4px;"
            f"padding:2px 8px;font-size:11px;min-width:30px;max-height:24px;}}"
            f"QPushButton:hover{{background:{cp['C_BORDER_333']};color:{cp['C_CYAN']};}}"
        )
        for lbl, ins, back in [
            ("( )", "()", 1), ("[ ]", "[]", 1), ("{ }", "{}", 1),
            ("=", " = ", 0), ("xⁿ", "^", 0), ("√", "sqrt()", 1),
            ("ln", "ln()", 1), ("eˣ", "exp()", 1), ("π", "π", 0),
        ]:
            b = QPushButton(lbl)
            b.setStyleSheet(_VB)
            b.clicked.connect(
                lambda _c=False, _t=ins, _bk=back: self._insert_into_formula(_t, _bk)
            )
            tb.addWidget(b)
        tb.addStretch()

        self.var_status_pill = QLabel("Ready")
        self.var_status_pill.setStyleSheet(
            f"color:{cp['C_SLATE']};font-size:11px;font-weight:bold;"
            f"padding:2px 8px;border:1px solid {cp['C_BORDER_333']};border-radius:4px;"
        )
        tb.addWidget(self.var_status_pill)
        layout.addLayout(tb)

        # Formula input row
        fm = QHBoxLayout()
        self.formula_input = QLineEdit()
        self.formula_input.setFont(QFont("Fira Code", 11))
        self.formula_input.setPlaceholderText(
            "e.g.  FV = PV * {1 + [i/p]}^[p*n]   or   FV - PV*[1+r]^n"
        )
        save_btn = QPushButton("💾 Save")
        save_btn.setFixedWidth(84)
        save_btn.setStyleSheet(
            cb["emerald"]["shaded"]["normal"] + f" color:{cp['C_BLACK']};"
        )
        save_btn.clicked.connect(self.save_custom_formula)
        fm.addWidget(self.formula_input)
        fm.addWidget(save_btn)
        layout.addLayout(fm)

        # Saved formulas row
        sf = QHBoxLayout()
        self.saved_formulas_list = QComboBox()
        self.refresh_formula_list()
        self.saved_formulas_list.currentIndexChanged.connect(self.load_selected_formula)
        del_f = QPushButton("✖ Delete")
        del_f.setFixedWidth(84)
        del_f.setObjectName("Destructive")
        del_f.clicked.connect(self.delete_custom_formula)
        clear_vals_btn = QPushButton("Clear Values")
        clear_vals_btn.setFixedWidth(105)
        clear_vals_btn.clicked.connect(self._clear_variable_values)
        sf.addWidget(QLabel("Saved Formulas:"))
        sf.addWidget(self.saved_formulas_list, 1)
        sf.addWidget(clear_vals_btn)
        sf.addWidget(del_f)
        layout.addLayout(sf)

        # Dynamic variable input grid
        self.var_inputs_container = QFrame()
        self.var_inputs_container.setStyleSheet(
            f"QFrame{{background:{cp['C_DARKER_BG']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:8px;padding:6px;}}"
        )
        self.var_inputs_layout = QGridLayout(self.var_inputs_container)
        self.var_inputs_layout.setSpacing(8)
        layout.addWidget(self.var_inputs_container)

        # Solve controls
        sc = QHBoxLayout()
        self.solve_target = QComboBox()
        self.solve_target.currentTextChanged.connect(self._highlight_target_var)

        self.var_fmt_mode = QComboBox()
        self.var_fmt_mode.addItems(["Format: Auto", "Decimal", "Percent (%)", "Currency (R)"])
        self.var_fmt_mode.setFixedWidth(135)

        self.precision_mode = QComboBox()
        self.precision_mode.addItems(["Auto Multi-Stage", "Force Numeric Scan"])
        self.precision_mode.setFixedWidth(160)

        solve_btn = QPushButton("⚡ Solve")
        solve_btn.clicked.connect(self.handle_variable_calculation)

        round_widget, self.var_round = _make_round_row(6)
        sc.addWidget(QLabel("Target:"))
        sc.addWidget(self.solve_target)
        sc.addWidget(self.var_fmt_mode)
        sc.addWidget(self.precision_mode)
        sc.addWidget(solve_btn, 1)
        sc.addWidget(round_widget)
        layout.addLayout(sc)
        layout.addStretch()

        self.var_line_edits: dict[str, QLineEdit] = {}
        self.current_vars: list[str] = []

        # 200 ms debounce prevents WebEngine spam & widget thrashing mid-keystroke
        self._var_debounce = QTimer(self)
        self._var_debounce.setSingleShot(True)
        self._var_debounce.setInterval(200)
        self._var_debounce.timeout.connect(self.update_variable_inputs)
        self.formula_input.textChanged.connect(self._on_formula_text_changed)
        return widget

    def _insert_into_formula(self, text: str, backstep: int = 0):
        inp = self.formula_input
        if inp.hasSelectedText() and backstep > 0:
            sel = inp.selectedText()
            start = inp.selectionStart()
            cur = inp.text()
            prefix, suffix = text[:-backstep], text[-backstep:]
            inp.setText(cur[:start] + prefix + sel + suffix + cur[start + len(sel):])
            inp.setCursorPosition(start + len(prefix) + len(sel) + len(suffix))
        else:
            pos = inp.cursorPosition()
            cur = inp.text()
            inp.setText(cur[:pos] + text + cur[pos:])
            inp.setCursorPosition(pos + len(text) - backstep)
        inp.setFocus()

    def _clear_variable_values(self):
        for le in self.var_line_edits.values():
            le.clear()

    def _on_formula_text_changed(self):
        from Main_files.utilities.utils import validate_brackets
        txt = self.formula_input.text().strip()
        if not txt:
            self.var_status_pill.setText("Ready")
            self.var_status_pill.setStyleSheet(
                f"color:{cp['C_SLATE']};font-size:11px;padding:2px 8px;"
                f"border:1px solid {cp['C_BORDER_333']};border-radius:4px;"
            )
            self._var_debounce.stop()
            return
        ok, msg, _ = validate_brackets(txt)
        if not ok:
            self.var_status_pill.setText(f"✖ {msg}")
            self.var_status_pill.setStyleSheet(
                f"color:{cp['C_CRIMSON']};font-size:11px;font-weight:bold;padding:2px 8px;"
                f"border:1px solid {cp['C_CRIMSON']};border-radius:4px;"
            )
            self._var_debounce.stop()
            return
        self._var_debounce.start()

    def _highlight_target_var(self, target: str):
        for var, le in self.var_line_edits.items():
            if var == target:
                le.setPlaceholderText("TARGET (?) — solved")
                le.setStyleSheet(
                    f"background:{cp['C_DARKEST_BG']};border:1px dashed {cp['C_CYAN']};"
                    f"color:{cp['C_CYAN']};border-radius:4px;padding:6px;"
                )
            else:
                le.setPlaceholderText("Value or expr (e.g. 12/100)")
                le.setStyleSheet("")

    def update_variable_inputs(self):
        import json
        formula = self.formula_input.text().strip()
        if not formula:
            return
        try:
            lhs, rhs = self.engine.evaluator.parse_equation_parts(
                formula, evaluate=False, mode="variable"
            )
            combined = sp.Add(lhs, -rhs, evaluate=False) if rhs is not None else lhs
            new_vars = sorted(str(s) for s in combined.free_symbols)

            eq_tex = (
                f"{sp.latex(lhs)} = {sp.latex(rhs)}"
                if rhs is not None
                else f"{sp.latex(lhs)} = 0"
            )
            self.var_display.page().runJavaScript(
                f"renderVarView({json.dumps({'eq_tex': eq_tex, 'subtitle': 'Live Equation Preview', 'roots': []})});"
            )
            self.var_status_pill.setText(f"✓ Valid · {len(new_vars)} vars")
            self.var_status_pill.setStyleSheet(
                f"color:{cp['C_EMERALD']};font-size:11px;font-weight:bold;padding:2px 8px;"
                f"border:1px solid {cp['C_EMERALD']};border-radius:4px;"
            )

            # Snapshot existing typed values & target BEFORE touching the grid
            saved_vals = {k: le.text() for k, le in self.var_line_edits.items()}
            prev_target = self.solve_target.currentText()

            if new_vars != self.current_vars:
                for i in reversed(range(self.var_inputs_layout.count())):
                    w = self.var_inputs_layout.itemAt(i).widget()
                    if w:
                        w.setParent(None)
                        w.deleteLater()

                self.current_vars = new_vars
                self.var_line_edits = {}
                self.solve_target.blockSignals(True)
                self.solve_target.clear()
                for idx, var in enumerate(new_vars):
                    lbl = QLabel(f"{var}:")
                    lbl.setStyleSheet(f"color:{cp['C_CYAN']};font-weight:bold;border:none;")
                    le = QLineEdit()
                    le.setText(saved_vals.get(var, ""))
                    le.returnPressed.connect(self.handle_variable_calculation)
                    self.var_inputs_layout.addWidget(lbl, idx // 3, (idx % 3) * 2)
                    self.var_inputs_layout.addWidget(le, idx // 3, (idx % 3) * 2 + 1)
                    self.var_line_edits[var] = le
                    self.solve_target.addItem(var)

                if prev_target in new_vars:
                    self.solve_target.setCurrentText(prev_target)
                self.solve_target.blockSignals(False)
                self._highlight_target_var(self.solve_target.currentText())

        except Exception as e:
            # Preserve existing variable inputs on transient parse error
            self.var_status_pill.setText(f"✖ {str(e)[:48]}")
            self.var_status_pill.setStyleSheet(
                f"color:{cp['C_CRIMSON']};font-size:11px;font-weight:bold;padding:2px 8px;"
                f"border:1px solid {cp['C_CRIMSON']};border-radius:4px;"
            )

    def handle_variable_calculation(self):
        import json
        formula = self.formula_input.text().strip()
        if not formula or not self.current_vars:
            return

        # Auto-target when exactly one variable box is left blank or marked '?'
        blanks = [
            v for v, le in self.var_line_edits.items()
            if le.text().strip() in ("", "?")
        ]
        if len(blanks) == 1:
            target = blanks[0]
            self.solve_target.setCurrentText(target)
        else:
            target = self.solve_target.currentText()
        if not target:
            return

        try:
            knowns = {}
            for var, le in self.var_line_edits.items():
                if var != target:
                    raw_txt = le.text().strip()
                    if raw_txt in ("", "?"):
                        raise ValueError(
                            f"Multiple unknowns detected ({', '.join(blanks)}). "
                            "Fill all variables except the single target."
                        )
                    knowns[var] = float(self.engine.evaluate(raw_txt))

            prefer_heavy = self.precision_mode.currentIndex() == 1
            out = self.engine.solve_variable_equation(
                formula, target, knowns, prefer_heavy=prefer_heavy
            )

            dp = self.var_round.value()
            fmt_idx = self.var_fmt_mode.currentIndex()
            as_pct = (fmt_idx == 2) or (fmt_idx == 0 and _is_rate_var(target))
            as_curr = (fmt_idx == 3)

            def _fmt_root(val: float) -> str:
                if as_pct:
                    return f"{val * 100:,.{dp}f}%"
                if as_curr:
                    return f"R {val:,.{dp}f}"
                return f"{val:,.{dp}f}"

            lhs_p, rhs_p = self.engine.evaluator.parse_equation_parts(
                formula, evaluate=False, mode="variable"
            )
            eq_tex = (
                f"{sp.latex(lhs_p)} = {sp.latex(rhs_p)}"
                if rhs_p is not None
                else f"{sp.latex(lhs_p)} = 0"
            )
            primary = out["primary"]
            primary_res = out["residuals"][out["roots"].index(primary)]

            payload = {
                "eq_tex": eq_tex,
                "target_tex": sp.latex(sp.Symbol(target)),
                "subtitle": f"Solved via {out['stage']}",
                "badge": f"|f(x*)| = {primary_res:.1e} ✓",
                "roots": [
                    {
                        "display": _fmt_root(r),
                        "raw": str(r),
                        "is_primary": (r == primary),
                    }
                    for r in out["roots"]
                ],
                "error": None,
            }
            self.var_display.page().runJavaScript(
                f"renderVarView({json.dumps(payload)});"
            )
            self.db.log_calculation(
                f"Solve {target}", "Variable Calc", formula, str(primary)
            )

        except Exception as e:
            self.var_display.page().runJavaScript(
                f"renderVarView({json.dumps({'error': str(e)})});"
            )

    def refresh_formula_list(self):
        self.saved_formulas_list.clear()
        self.saved_formulas_list.addItem("--- Select Saved Formula ---")
        for name, formula in self.db.get_formulas():
            self.saved_formulas_list.addItem(name, formula)

    def load_selected_formula(self):
        match self.saved_formulas_list.currentData():
            case None | "":
                pass
            case formula:
                self.formula_input.setText(formula)

    def save_custom_formula(self):
        name, ok = QInputDialog.getText(self, "Save Formula", "Name:")
        match (ok, bool(name.strip())):
            case (True, True):
                self.db.save_formula(name.strip(), self.formula_input.text())
                self.refresh_formula_list()

    def delete_custom_formula(self):
        name = self.saved_formulas_list.currentText()
        match name != "--- Select Saved Formula ---":
            case True:
                self.db.delete_formula(name)
                self.refresh_formula_list()




    # ═════════════════════════════════════════════════════════════════════════
    # TAB 2 - Rate Converter
    # ═════════════════════════════════════════════════════════════════════════

    def init_converter_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        form   = QGridLayout()

        form.addWidget(QLabel("Rate (%):"), 0, 0)
        self.conv_rate_input = QLineEdit()
        self.conv_rate_input.setPlaceholderText("e.g. 10/2 or 5%")
        form.addWidget(self.conv_rate_input, 0, 1, 1, 2)

        # Source
        self.from_comp = QComboBox()
        self.from_comp.addItems(["Simple","Effective","Nominal","Continuous"])
        self.from_freq = QComboBox()
        self.from_freq.addItems([
            "Annual","Semi-annual","Quarterly","Bimonthly","Monthly",
            "Semi-monthly","Biweekly","Weekly","Semi-weekly","Daily","Custom"])
        self.from_freq_val = QLineEdit()
        self.from_freq_val.setFixedWidth(45)
        self.from_freq_val.setStyleSheet(
            f"background-color:{cp['C_DARKEST_BG']};"
            f" border:{el['inputs']['field_border_222']}; color:{cp['C_CYAN']}; padding:2px;")

        form.addWidget(QLabel("Current:"), 1, 0)
        form.addWidget(self.from_comp, 1, 1)
        ff_row = QHBoxLayout()
        ff_row.addWidget(self.from_freq)
        ff_row.addWidget(self.from_freq_val)
        form.addLayout(ff_row, 1, 2)

        # Swap
        swap_btn = QPushButton("⇅ Swap")
        swap_btn.setFixedWidth(80)
        swap_btn.setStyleSheet(
            f"QPushButton{{background:{cp['C_BG_2B2B2B']};color:{cp['C_CYAN']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:4px;font-weight:bold;}}"
            f"QPushButton:hover{{background:{cp['C_BORDER_333']};}}")
        swap_btn.clicked.connect(self.swap_conversion_configs)
        form.addWidget(swap_btn, 2, 1, Qt.AlignmentFlag.AlignCenter)

        # Target
        self.to_comp = QComboBox()
        self.to_comp.addItems(["Simple","Effective","Nominal","Continuous"])
        self.to_comp.setCurrentIndex(1)
        self.to_freq = QComboBox()
        self.to_freq.addItems([
            "Annual","Semi-annual","Quarterly","Bimonthly","Monthly",
            "Semi-monthly","Biweekly","Weekly","Semi-weekly","Daily","Custom"])
        self.to_freq_val = QLineEdit()
        self.to_freq_val.setFixedWidth(45)
        self.to_freq_val.setStyleSheet(
            f"background-color:{cp['C_DARKEST_BG']};"
            f" border:{el['inputs']['field_border_222']}; color:{cp['C_CYAN']}; padding:2px;")

        form.addWidget(QLabel("Intended:"), 3, 0)
        form.addWidget(self.to_comp, 3, 1)
        tf_row = QHBoxLayout()
        tf_row.addWidget(self.to_freq)
        tf_row.addWidget(self.to_freq_val)
        form.addLayout(tf_row, 3, 2)

        # Calendar mode
        self.conv_use_calendar = QComboBox()
        self.conv_use_calendar.addItems(
            ["Use Period Length", "Use Calendar Dates"])
        form.addWidget(QLabel("Timeframe:"), 4, 0)
        form.addWidget(self.conv_use_calendar, 4, 1, 1, 2)

        self.conv_dates_container = QWidget()
        self.conv_dates_container.setVisible(False)
        dl = QHBoxLayout(self.conv_dates_container)
        self.conv_start_date = QDateEdit(); self.conv_start_date.setCalendarPopup(True)
        self.conv_start_date.setDateTime(QDateTime.currentDateTime())
        self.conv_end_date   = QDateEdit(); self.conv_end_date.setCalendarPopup(True)
        self.conv_end_date.setDateTime(
            QDateTime.currentDateTime().addSecs(365 * 86400))
        dl.addWidget(QLabel("Start:")); dl.addWidget(self.conv_start_date)
        dl.addWidget(QLabel("End:"));   dl.addWidget(self.conv_end_date)
        form.addWidget(self.conv_dates_container, 5, 1, 1, 2)
        layout.addLayout(form)

        layout.addWidget(_make_divider())

        # Result
        self.conv_result_label = QLabel("Result: ---")
        self.conv_result_label.setFont(QFont("Fira Code", 16, QFont.Weight.Bold))
        self.conv_result_label.setStyleSheet(
            f"color:{cp['C_CYAN']};margin-top:10px;")
        self.conv_result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.conv_result_label)

        per_row = QHBoxLayout()
        self.periodic_result_label = QLabel("")
        self.periodic_result_label.setFont(QFont("Fira Code", 10))
        self.periodic_result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.copy_periodic_btn = QPushButton("📋")
        self.copy_periodic_btn.setToolTip("Copy Periodic Rate")
        self.copy_periodic_btn.setFixedWidth(30)
        self.copy_periodic_btn.setStyleSheet(
            f"background:{cp['C_SLATE']};color:{cp['C_BLACK']};"
            f"border-radius:4px;padding:2px;")
        self.copy_periodic_btn.setVisible(False)
        self.copy_periodic_btn.clicked.connect(self.copy_periodic_rate)
        per_row.addStretch()
        per_row.addWidget(self.periodic_result_label)
        per_row.addWidget(self.copy_periodic_btn)
        per_row.addStretch()
        layout.addLayout(per_row)

        rr, self.conv_round = _make_round_row(4)
        conv_ctrl = QHBoxLayout()
        convert_btn = QPushButton("Convert && Save")
        convert_btn.clicked.connect(self.run_conversion_and_save)
        conv_ctrl.addWidget(convert_btn)
        conv_ctrl.addWidget(rr)
        layout.addLayout(conv_ctrl)
        layout.addStretch()

        # Connections
        for sig in [self.conv_rate_input.textChanged,
                    self.from_comp.currentIndexChanged,
                    self.from_freq.currentIndexChanged,
                    self.from_freq_val.textChanged,
                    self.to_comp.currentIndexChanged,
                    self.to_freq.currentIndexChanged,
                    self.to_freq_val.textChanged]:
            sig.connect(self.run_conversion)
        for sig in [self.from_comp.currentIndexChanged,
                    self.from_freq.currentIndexChanged,
                    self.to_comp.currentIndexChanged,
                    self.to_freq.currentIndexChanged]:
            sig.connect(self.update_conv_freq_vals)
        self.conv_use_calendar.currentIndexChanged.connect(
            self.toggle_conv_calendar)
        self.conv_start_date.dateChanged.connect(self.run_conversion)
        self.conv_end_date.dateChanged.connect(self.run_conversion)
        self.update_conv_freq_vals()
        return widget

    def _update_freq_widget(self, comp_box: QComboBox,
                            freq_box: QComboBox,
                            val_edit: QLineEdit):
        is_cont = comp_box.currentText() == "Continuous"
        freq_box.setEnabled(not is_cont)
        val_edit.setEnabled(not is_cont)

        match is_cont:
            case True:
                val_edit.setText("1")
                val_edit.setStyleSheet(
                    f"background:{cp['C_DARKER_BG']};"
                    f" border:{el['inputs']['field_border_222']}; color:{cp['C_DIMMED']};")
                return

        text = freq_box.currentText()
        match FREQ_MAPPING.get(text):
            case None:
                val_edit.setReadOnly(False)
                val_edit.setStyleSheet(
                    f"background:{cp['C_DARKEST_BG']};"
                    f" border:{el['inputs']['field_border']}; color:{cp['C_CYAN']};")
                if val_edit.text() in FREQ_MAPPING.values():
                    val_edit.clear()
            case mapped:
                val_edit.setText(mapped)
                val_edit.setReadOnly(True)
                val_edit.setStyleSheet(
                    f"background:{cp['C_DARKER_BG']};"
                    f" border:{el['inputs']['field_border_222']}; color:{cp['C_DIMMED']};")

    def update_conv_freq_vals(self):
        self._update_freq_widget(self.from_comp, self.from_freq, self.from_freq_val)
        self._update_freq_widget(self.to_comp,   self.to_freq,   self.to_freq_val)

    def toggle_conv_calendar(self):
        self.conv_dates_container.setVisible(
            self.conv_use_calendar.currentIndex() == 1)
        self.run_conversion()

    def run_conversion(self):
        raw = self.conv_rate_input.text().strip()
        match bool(raw):
            case False:
                self.conv_result_label.setText("Result: ---")
                self.periodic_result_label.setText("")
                self.copy_periodic_btn.setVisible(False)
                return

        try:
            rate_val = self.engine.evaluate(raw)
            f_comp = self.from_comp.currentText()
            t_comp = self.to_comp.currentText()
            f_freq = self.from_freq.currentText()
            t_freq = self.to_freq.currentText()

            from_custom = to_custom = None
            match f_freq:
                case "Custom":
                    try:   from_custom = self.engine.evaluate(self.from_freq_val.text())
                    except: from_custom = Decimal(1)
            match t_freq:
                case "Custom":
                    try:   to_custom = self.engine.evaluate(self.to_freq_val.text())
                    except: to_custom = Decimal(1)

            start_date = end_date = None
            match self.conv_use_calendar.currentIndex():
                case 1:
                    start_date = self.conv_start_date.date().toPyDate()
                    end_date   = self.conv_end_date.date().toPyDate()

            res = self.engine.convert_rate(
                rate_val, f_comp, t_comp, f_freq, t_freq,
                from_custom, to_custom, start_date, end_date)

            dp   = self.conv_round.value()
            eq   = res['equivalent_rate']
            per  = res['periodic_rate']
            ann  = res['annual_rate']

            self.conv_result_label.setText(
                f"Result: {float(eq):,.{dp}f}%   {t_comp} {t_freq}")
            self.last_equiv_val = str(eq)

            match (self.to_freq.currentIndex() > 0 or t_freq == "Custom"
                   or t_comp == "Continuous"):
                case True:
                    self.last_periodic_val = str(per)
                    match t_comp:
                        case "Nominal":
                            self.periodic_result_label.setText(
                                f"Periodic Rate: {float(per):,.{dp}f}% per period")
                        case "Continuous":
                            self.periodic_result_label.setText(
                                f"Force of Interest (δ): {float(eq):,.{dp}f}% p.a.")
                        case _:
                            self.periodic_result_label.setText(
                                f"Periodic: {float(per):,.{dp}f}%   "
                                f"Annual Equiv: {float(ann):,.{dp}f}%")
                    self.copy_periodic_btn.setVisible(True)
                case False:
                    self.periodic_result_label.setText("")
                    self.copy_periodic_btn.setVisible(False)

        except Exception:
            self.conv_result_label.setText("Result: Error")
            self.periodic_result_label.setText("")
            self.copy_periodic_btn.setVisible(False)

    def copy_periodic_rate(self):
        match bool(self.last_periodic_val):
            case True:
                QApplication.clipboard().setText(self.last_periodic_val)

    def run_conversion_and_save(self):
        self.run_conversion()
        match bool(self.last_equiv_val):
            case True:
                rate   = self.conv_rate_input.text()
                detail = (f"{rate}% {self.from_comp.currentText()} "
                          f"{self.from_freq.currentText()} → "
                          f"{self.to_comp.currentText()} {self.to_freq.currentText()}")
                self.db.log_calculation("Rate Swap", "Converter",
                                        detail, self.last_equiv_val)

    def swap_conversion_configs(self):
        fc, ff = self.from_comp.currentIndex(), self.from_freq.currentIndex()
        self.from_comp.setCurrentIndex(self.to_comp.currentIndex())
        self.from_freq.setCurrentIndex(self.to_freq.currentIndex())
        self.to_comp.setCurrentIndex(fc)
        self.to_freq.setCurrentIndex(ff)

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 3 - Mean Rate  (Geometric Mean)
    # ═════════════════════════════════════════════════════════════════════════

    def init_mean_rate_tab(self) -> QWidget:
        widget     = QWidget()
        main_layout = QVBoxLayout(widget)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"background:{cp['C_BLACK']}; border:1px solid {cp['C_BORDER_333']};")
        self.segments_container = QWidget()
        self.segments_layout    = QVBoxLayout(self.segments_container)
        self.segments_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.segments_container)
        main_layout.addWidget(scroll)

        self.segments: list[MeanRateSegment] = []
        self.add_segment()

        # Buttons row
        btn_row = QHBoxLayout()
        add_btn = QPushButton("+ Add Segment")
        add_btn.clicked.connect(lambda: self.add_segment())

        dup_btn = QPushButton("❐ Duplicate Last")
        dup_btn.setStyleSheet(
            f"QPushButton{{{cb['emerald']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['emerald']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['emerald']['shaded']['pressed']}}}")
        dup_btn.clicked.connect(self.duplicate_segment)

        rem_btn = QPushButton("✖ Remove Selected")
        rem_btn.setObjectName("Destructive")
        rem_btn.clicked.connect(self.remove_selected_segment)

        self.mean_use_calendar = QComboBox()
        self.mean_use_calendar.addItems(["Use Years", "Use Calendar Dates"])
        self.mean_use_calendar.currentIndexChanged.connect(
            self.toggle_mean_calendar)

        btn_row.addWidget(add_btn)
        btn_row.addWidget(dup_btn)
        btn_row.addWidget(rem_btn)
        btn_row.addStretch()
        btn_row.addWidget(QLabel("Mode:"))
        btn_row.addWidget(self.mean_use_calendar)
        main_layout.addLayout(btn_row)

        main_layout.addWidget(_make_divider())

        self.mean_rate_result = QLabel("Effective Mean Rate (Annual): ---")
        self.mean_rate_result.setFont(
            QFont("Fira Code", 16, QFont.Weight.Bold))
        self.mean_rate_result.setStyleSheet(
            f"color:{cp['C_PURPLE']}; margin:10px;")
        self.mean_rate_result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.mean_rate_result)

        ctrl = QHBoxLayout()
        calc_btn = QPushButton("Calculate Effective Mean Rate (Annual)")
        calc_btn.clicked.connect(self.handle_mean_rate_calculation)
        rr, self.mean_round = _make_round_row(6)
        ctrl.addWidget(calc_btn)
        ctrl.addWidget(rr)
        main_layout.addLayout(ctrl)
        return widget

    def add_segment(self, data=None):
        idx = len(self.segments) + 1
        seg = MeanRateSegment(idx)
        seg.remove_requested.connect(self.remove_specific_segment)
        match data:
            case None: pass
            case _:    seg.set_data(*data)
        self.segments_layout.addWidget(seg)
        self.segments.append(seg)

    def remove_specific_segment(self, segment: MeanRateSegment):
        match len(self.segments) > 1:
            case True:
                self.segments.remove(segment)
                segment.setParent(None)
                segment.deleteLater()
                for i, s in enumerate(self.segments):
                    s.lbl_index.setText(f"#{i + 1}")

    def duplicate_segment(self):
        match self.segments:
            case [*_, last]:
                # Full deep copy of all 7 data fields
                data = last.get_data()
                self.add_segment(data)
            case _:
                pass

    def remove_selected_segment(self):
        focused = QApplication.focusWidget()
        target  = None
        curr    = focused
        while curr:
            match isinstance(curr, MeanRateSegment):
                case True:
                    target = curr
                    break
            curr = curr.parent()

        match (target is not None, len(self.segments) > 1):
            case (True, True):
                self.remove_specific_segment(target)
            case _:
                match len(self.segments) > 1:
                    case True:
                        seg = self.segments.pop()
                        seg.setParent(None)
                        seg.deleteLater()

    def toggle_mean_calendar(self):
        use_cal = self.mean_use_calendar.currentIndex() == 1
        for seg in self.segments:
            seg.set_calendar_mode(use_cal)

    def handle_mean_rate_calculation(self):
        try:
            segment_data = []
            use_cal = self.mean_use_calendar.currentIndex() == 1
            for seg in self.segments:
                raw = seg.get_data()
                rate     = self.engine.evaluate(raw[0])
                comp     = raw[1]; freq = raw[2]
                duration = self.engine.evaluate(raw[3] or "0")
                custom_freq = None
                match freq:
                    case "Custom":
                        try:   custom_freq = self.engine.evaluate(raw[4])
                        except: custom_freq = Decimal(1)

                match use_cal:
                    case True:
                        segment_data.append(
                            (rate, comp, freq, duration, custom_freq,
                             raw[5], raw[6]))
                    case False:
                        segment_data.append(
                            (rate, comp, freq, duration, custom_freq))

            result = self.engine.calculate_geometric_mean_rate(
                tuple(tuple(s) for s in segment_data))
            dp = self.mean_round.value()
            self.mean_rate_result.setText(
                f"Effective Mean Rate (Annual): {float(result):,.{dp}f}%")
            self.db.log_calculation("Geometric Mean", "Mean Rate",
                                    f"{len(segment_data)} segments", result)
        except Exception as e:
            self.mean_rate_result.setText(f"Error: {e}")

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 4 - FV / PV
    # ═════════════════════════════════════════════════════════════════════════

    def init_future_present_tab(self) -> QWidget:
        widget = QWidget()
        main   = QVBoxLayout(widget)

        hdr = QHBoxLayout()
        ttl = QLabel("FV / PV ENGINE")
        ttl.setStyleSheet(f"font-size:18px;font-weight:bold;color:{cp['C_CYAN']};")
        hdr.addWidget(ttl); hdr.addStretch()
        hdr.addWidget(QLabel("Mode:"))
        self.fv_mode_select = QComboBox()
        self.fv_mode_select.addItems(["Standard Calculator","Variable Solver"])
        self.fv_mode_select.setFixedWidth(180)
        self.fv_mode_select.currentIndexChanged.connect(
            lambda i: self.fv_stack.setCurrentIndex(i))
        hdr.addWidget(self.fv_mode_select)
        main.addLayout(hdr)

        self.fv_stack = QStackedWidget()

        # --- page 0: standard ---
        pg0 = QWidget(); fl = QVBoxLayout(pg0)
        form = QGridLayout()

        form.addWidget(QLabel("Principal / PV:"), 0, 0)
        self.fv_principal = QLineEdit()
        self.fv_principal.setPlaceholderText("Present Value")
        form.addWidget(self.fv_principal, 0, 1)

        form.addWidget(QLabel("Rate (%):"), 1, 0)
        self.fv_rate = QLineEdit()
        self.fv_rate.setPlaceholderText("e.g. 20 ")
        form.addWidget(self.fv_rate, 1, 1)

        form.addWidget(QLabel("Compounding:"), 2, 0)
        self.fv_comp = QComboBox()
        self.fv_comp.addItems(["Simple","Effective","Nominal","Continuous"])
        self.fv_comp.setCurrentIndex(2)
        form.addWidget(self.fv_comp, 2, 1)

        form.addWidget(QLabel("Frequency:"), 3, 0)
        freq_r = QHBoxLayout()
        self.fv_freq = QComboBox()
        self.fv_freq.addItems([
            "Annual","Semi-annual","Quarterly","Bimonthly","Monthly",
            "Semi-monthly","Biweekly","Weekly","Semi-weekly","Daily","Custom"])
        self.fv_freq.setCurrentIndex(4)
        self.fv_freq_val = QLineEdit()
        self.fv_freq_val.setFixedWidth(45)
        self.fv_freq_val.setStyleSheet(
            f"background:{cp['C_DARKEST_BG']};border:{el['inputs']['field_border_222']};"
            f"color:{cp['C_CYAN']};padding:2px;")
        freq_r.addWidget(self.fv_freq); freq_r.addWidget(self.fv_freq_val)
        form.addLayout(freq_r, 3, 1)

        # Live periodic rate hint
        self.fv_periodic_hint = QLabel("")
        self.fv_periodic_hint.setStyleSheet(
            f"color:{cp['C_YELLOW']};font-size:10px;")
        form.addWidget(self.fv_periodic_hint, 3, 2, 1, 2)  # span 2 cols for readability

        form.addWidget(QLabel("Duration (Years):"), 4, 0)
        self.fv_years = QLineEdit()
        self.fv_years.setPlaceholderText("e.g. 5")
        form.addWidget(self.fv_years, 4, 1)

        form.addWidget(QLabel("Start Date:"), 5, 0)
        self.fv_date = QDateEdit()
        self.fv_date.setCalendarPopup(True)
        self.fv_date.setDateTime(QDateTime.currentDateTime())
        form.addWidget(self.fv_date, 5, 1)

        fl.addLayout(form)

        self.fv_multi_segment = QComboBox()
        self.fv_multi_segment.addItems(
            ["Fixed Interest Rate","Use Mean Rate Calculator Segments"])
        fl.addWidget(self.fv_multi_segment)

        ctrl = QHBoxLayout()
        solve_btn = QPushButton("Calculate FV / PV")
        solve_btn.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['cyan']['shaded']['pressed']}}}")
        swap_btn = QPushButton("⇅ Swap Result")
        swap_btn.setFixedWidth(120)
        swap_btn.setStyleSheet(
            f"QPushButton{{background:{cp['C_BG_2B2B2B']};color:{cp['C_CYAN']};"
            f"border:1px solid {cp['C_BORDER_333']};font-weight:bold;border-radius:4px;padding:5px;}}"
            f"QPushButton:hover{{background:{cp['C_BORDER_333']};}}")
        swap_btn.clicked.connect(self.swap_fv_pv)
        ctrl.addWidget(solve_btn, 3); ctrl.addWidget(swap_btn, 1)
        fl.addLayout(ctrl)

        fl.addWidget(_make_divider())

        self.fv_result = QLabel("Result: ---")
        self.fv_result.setFont(QFont("Fira Code", 14, QFont.Weight.Bold))
        self.fv_result.setStyleSheet(f"color:{cp['C_CYAN']};margin-top:10px;")
        self.fv_result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        fl.addWidget(self.fv_result)

        rr, self.fv_round = _make_round_row(2)
        fl.addWidget(rr)
        fl.addStretch()
        self.fv_stack.addWidget(pg0)

        # --- page 1: variable solver ---
        pg1 = QWidget(); vl = QVBoxLayout(pg1)
        self.fv_var_display = QTextEdit()
        self.fv_var_display.setReadOnly(True)
        self.fv_var_display.setFont(QFont("JetBrains Mono", 12))
        self.fv_var_display.setStyleSheet(
            f"background:{cp['C_BLACK']};border:1px solid {cp['C_BORDER_333']};border-radius:8px;")
        vl.addWidget(self.fv_var_display)

        vf = QGridLayout()
        vf.addWidget(QLabel("Target:"), 0, 0)
        self.fv_var_target = QComboBox()
        self.fv_var_target.addItems([
            "Fv (Future Value)","Pv (Present Value)",
            "interest (Rate)","years (Time)","period (Frequency)"])
        vf.addWidget(self.fv_var_target, 0, 1)

        for row, (lbl, attr) in enumerate([
            ("Future Value (Fv):", "fv_var_fv"),
            ("Present Value (Pv):", "fv_var_pv"),
            ("Rate (%) [nominal if freq>1]:", "fv_var_rate"),
            ("Years:", "fv_var_years"),
        ], start=1):
            vf.addWidget(QLabel(lbl), row, 0)
            le = QLineEdit()
            setattr(self, attr, le)
            vf.addWidget(le, row, 1)

        vf.addWidget(QLabel("Compounding:"), 5, 0)
        self.fv_var_comp = QComboBox()
        self.fv_var_comp.addItems(["Simple","Effective","Nominal","Continuous"])
        vf.addWidget(self.fv_var_comp, 5, 1)

        vf.addWidget(QLabel("Frequency:"), 6, 0)
        self.fv_var_freq = QLineEdit("12")
        vf.addWidget(self.fv_var_freq, 6, 1)

        vl.addLayout(vf)

        sv_btn = QPushButton("Solve Missing Variable")
        sv_btn.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['cyan']['shaded']['pressed']}}}")
        sv_btn.clicked.connect(self.handle_fv_variable_solve)
        vl.addWidget(sv_btn)
        rr2, self.fv_var_round = _make_round_row(4)
        vl.addWidget(rr2)
        vl.addStretch()
        self.fv_stack.addWidget(pg1)

        main.addWidget(self.fv_stack)

        self.fv_freq.currentIndexChanged.connect(self.update_fv_freq_val)
        self.fv_comp.currentIndexChanged.connect(self.update_fv_freq_val)
        self.fv_rate.textChanged.connect(self._update_fv_periodic_hint)
        self.fv_freq_val.textChanged.connect(self._update_fv_periodic_hint)
        solve_btn.clicked.connect(self.handle_fv_calculation)
        self.update_fv_freq_val()
        return widget

    def update_fv_freq_val(self):
        self._update_freq_widget(self.fv_comp, self.fv_freq, self.fv_freq_val)
        self._update_fv_periodic_hint()

    def _update_fv_periodic_hint(self):
        try:
            rate_txt = self.fv_rate.text().strip()
            comp = self.fv_comp.currentText()
            fv_val_txt = self.fv_freq_val.text().strip()
            match (bool(rate_txt), bool(fv_val_txt)):
                case (True, True):
                    rate = float(rate_txt)
                    p    = float(fv_val_txt)
                    match comp:
                        case "Nominal":
                            per = rate / p
                            p_label = int(p) if p == int(p) else p
                            self.fv_periodic_hint.setText(
                                f"→ i⁺({p_label})÷p = {rate}÷{p_label} = {per:.6g}% per period")
                        case "Effective":
                            self.fv_periodic_hint.setText(
                                f"→ Effective {rate}% per period (no conversion needed)")
                        case "Simple":
                            self.fv_periodic_hint.setText(
                                f"→ Simple interest: {rate}% p.a. over duration")
                        case "Continuous":
                            self.fv_periodic_hint.setText(
                                f"→ δ = {rate}% (continuous, frequency ignored)")
                        case _:
                            self.fv_periodic_hint.setText("")
                case _:
                    self.fv_periodic_hint.setText("")
        except Exception:
            self.fv_periodic_hint.setText("")

    def swap_fv_pv(self):
        m = re.search(r"FV:\s*([\d\.,]+)", self.fv_result.text())
        match m:
            case None: pass
            case _:    self.fv_principal.setText(m.group(1).replace(",", ""))

    def handle_fv_calculation(self):
        try:
            principal = self.engine.evaluate(self.fv_principal.text() or "0")
            rate      = self.engine.evaluate(self.fv_rate.text() or "0")
            years     = self.engine.evaluate(self.fv_years.text() or "0")
            freq_val  = self.engine.evaluate(self.fv_freq_val.text() or "1")
            comp_type = self.fv_comp.currentText()
            q_date    = self.fv_date.date()
            dp        = self.fv_round.value()

            match self.fv_multi_segment.currentIndex():
                case 1:
                    segs = []
                    for seg in self.segments:
                        raw = seg.get_data()
                        r = self.engine.evaluate(raw[0])
                        c, f = raw[1], raw[2]
                        d = self.engine.evaluate(raw[3])
                        match f:
                            case "Custom":
                                segs.append((r, c, f, d,
                                             float(self.engine.evaluate(raw[4]))))
                            case _:
                                segs.append((r, c, f, d))
                    fv = self.engine.multi_change_future_value(principal, segs)
                    self.fv_result.setText(f"FV: {float(fv):,.{dp}f}")
                    self.db.log_calculation("Multi-Interest FV", "FV / PV",
                                            f"PV: {principal}", str(fv))
                case _:
                    fv, pv, df = self.engine.future_and_present_value(
                        principal, comp_type, rate, years, freq_val,
                        q_date.day(), q_date.month(), q_date.year())
                    interest = fv - principal
                    self.fv_result.setText(
                        f"  FV: {float(fv):,.{dp}f}"
                        f"   │   PV: {float(pv):,.{dp}f}"
                        f"   │   Interest: {float(interest):,.{dp}f}")
                    self.db.log_calculation("FV/PV", "FV / PV",
                                            f"Rate:{rate}% {comp_type}", str(fv))
        except Exception as e:
            self.fv_result.setText(f"Error: {e}")

    def handle_fv_variable_solve(self):
        try:
            raw_target = self.fv_var_target.currentText()
            target = raw_target.split(" ")[0].lower()
            match target:
                case "fv": target = "Fv"
                case "pv": target = "Pv"

            def _ev(le: QLineEdit):
                t = le.text().strip()
                match t:
                    case "": return None
                    case _:  return float(self.engine.evaluate(t))

            knowns = {
                "future_value":   _ev(self.fv_var_fv)    if target != "Fv"       else None,
                "present_value":  _ev(self.fv_var_pv)    if target != "Pv"       else None,
                "interest":       _ev(self.fv_var_rate)  if target != "interest" else None,
                "years":          _ev(self.fv_var_years) if target != "years"    else None,
                "period":         int(self.engine.evaluate(self.fv_var_freq.text() or "1"))
                                  if target != "period" else None,
                "compounding_type": self.fv_var_comp.currentText(),
            }

            res_set = self.engine.future_present_val_sympy(target=target, **knowns)
            res     = float(list(res_set)[0])
            dp      = self.fv_var_round.value()

            match target:
                case "interest":
                    display = f"{res * 100:,.{dp}f}%"
                case "years":
                    display = f"{res:,.{dp}f} years"
                case _:
                    display = f"R {res:,.{dp}f}"

            self.fv_var_display.append(
                _result_html(f"Solved for {target}", display))
            self.fv_var_display.append(_section_divider_html())
            self.db.log_calculation(f"FV Solver: {target}", "FV / PV",
                                    str(knowns), str(res))
        except Exception as e:
            self.fv_var_display.append(
                f"<span style='color:{cp['C_CRIMSON']};'>Error: {e}</span>")

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 5 - Date / Time
    # ═════════════════════════════════════════════════════════════════════════

    def init_date_time_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        def _group(title, bg=cp['C_BG_1A1A1A']) -> tuple[QFrame, QVBoxLayout]:
            f = QFrame()
            f.setStyleSheet(
                f"QFrame{{background:{bg};border-radius:4px;padding:10px;}}")
            l = QVBoxLayout(f)
            lbl = QLabel(title)
            lbl.setStyleSheet(
                f"font-weight:bold;color:{cp['C_SLATE']};font-size:10px;")
            l.addWidget(lbl)
            return f, l

        # 1. Arithmetic
        g1, l1 = _group("ARITHMETIC DATE")
        r1 = QHBoxLayout()
        self.date_start = QDateEdit(); self.date_start.setCalendarPopup(True)
        self.date_start.setDateTime(QDateTime.currentDateTime())
        self.date_offset = QLineEdit(); self.date_offset.setPlaceholderText("+/- Days")
        self.date_result = QLineEdit(); self.date_result.setReadOnly(True)
        self.date_result.setStyleSheet(f"color:{cp['C_CYAN']};")
        r1.addWidget(QLabel("Start:")); r1.addWidget(self.date_start)
        r1.addWidget(self.date_offset)
        l1.addLayout(r1)
        b1 = QPushButton("Calculate Date")
        b1.clicked.connect(self.handle_date_arithmetic)
        l1.addWidget(b1); l1.addWidget(self.date_result)
        layout.addWidget(g1)

        # 2. Days between
        g2, l2 = _group("DAYS BETWEEN DATES")
        r2 = QHBoxLayout()
        self.date_from  = QDateEdit(); self.date_from.setCalendarPopup(True)
        self.date_to    = QDateEdit(); self.date_to.setCalendarPopup(True)
        self.date_to.setDateTime(QDateTime.currentDateTime())
        r2.addWidget(QLabel("From:")); r2.addWidget(self.date_from)
        r2.addWidget(QLabel("To:"));   r2.addWidget(self.date_to)
        l2.addLayout(r2)
        self.days_between_result = QLineEdit()
        self.days_between_result.setReadOnly(True)
        self.days_between_result.setStyleSheet(f"color:{cp['C_CYAN']};")
        b2 = QPushButton("Calculate Days")
        b2.clicked.connect(self.handle_days_between)
        l2.addWidget(b2); l2.addWidget(self.days_between_result)
        layout.addWidget(g2)

        # 3. Years between
        g3, l3 = _group("YEARS BETWEEN DATES")
        r3 = QHBoxLayout()
        self.date_from2 = QDateEdit(); self.date_from2.setCalendarPopup(True)
        self.date_to2   = QDateEdit(); self.date_to2.setCalendarPopup(True)
        self.date_to2.setDateTime(QDateTime.currentDateTime())
        r3.addWidget(QLabel("From:")); r3.addWidget(self.date_from2)
        r3.addWidget(QLabel("To:"));   r3.addWidget(self.date_to2)
        l3.addLayout(r3)
        self.years_between_result = QLineEdit()
        self.years_between_result.setReadOnly(True)
        self.years_between_result.setStyleSheet(f"color:{cp['C_CYAN']};")
        b3 = QPushButton("Calculate Years")
        b3.clicked.connect(self.handle_years_between)
        l3.addWidget(b3); l3.addWidget(self.years_between_result)
        layout.addWidget(g3)

        layout.addStretch()
        return widget

    def handle_date_arithmetic(self):
        try:
            start  = self.date_start.date().toPyDate()
            offset = int(self.date_offset.text() or "0")
            res    = start + datetime.timedelta(days=offset)
            self.date_result.setText(res.strftime("%A, %d %B %Y"))
        except Exception:
            self.date_result.setText("Invalid offset")

    def handle_days_between(self):
        d1 = self.date_from.date().toPyDate()
        d2 = self.date_to.date().toPyDate()
        self.days_between_result.setText(f"{(d2 - d1).days} days")

    def handle_years_between(self):
        d1   = self.date_from2.date().toPyDate()
        d2   = self.date_to2.date().toPyDate()
        days = (d2 - d1).days
        self.years_between_result.setText(
            f"{Decimal(days) / 365} years")

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 6 - History
    # ═════════════════════════════════════════════════════════════════════════

    def init_history_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setShowGrid(False)
        self.history_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setHorizontalHeaderLabels(
            ["ID", "Timestamp", "Category", "Detail", "Result"])
        hdr = self.history_table.horizontalHeader()
        hdr.setStyleSheet(
            f"QHeaderView::section{{background:{cp['C_BG_1A1A1A']};"
            f"color:{cp['C_WHITE']};border:1px solid {cp['C_BORDER_222']};}}")
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.history_table)

        # Search
        sr = QHBoxLayout()
        sr.addWidget(QLabel("Search:"))
        self.history_search = QLineEdit()
        self.history_search.setPlaceholderText("Filter by name, category, or result…")
        sr.addWidget(self.history_search)
        layout.addLayout(sr)

        # Controls
        ctrl = QHBoxLayout()
        reload_btn = QPushButton("↻ Reload")
        reload_btn.setStyleSheet(
            f"QPushButton{{{cb['emerald']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['emerald']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['emerald']['shaded']['pressed']}}}")
        delete_btn = QPushButton("✖ Delete Selected")
        delete_btn.setObjectName("Destructive")
        clear_btn  = QPushButton("☢ Clear All")
        clear_btn.setObjectName("Destructive")
        export_btn = QPushButton("⎙ Export CSV")
        ctrl.addWidget(reload_btn)
        ctrl.addWidget(delete_btn)
        ctrl.addWidget(clear_btn)
        ctrl.addWidget(export_btn)
        layout.addLayout(ctrl)

        self.history_search.textChanged.connect(self.refresh_history_view)
        reload_btn.clicked.connect(self.refresh_history_view)
        delete_btn.clicked.connect(self.delete_selected_history)
        clear_btn.clicked.connect(self.clear_all_history)
        export_btn.clicked.connect(self.export_history_csv)

        self.refresh_history_view()
        return widget

    def refresh_history_view(self):
        term = self.history_search.text().lower()
        self.history_table.setRowCount(0)
        for row_data in self.db.get_history():
            row_id, ts, name, cat, detail, res = row_data
            match bool(term):
                case True:
                    haystack = " ".join(
                        str(x).lower() for x in [name, cat, detail, res])
                    match term in haystack:
                        case False: continue
            idx = self.history_table.rowCount()
            self.history_table.insertRow(idx)
            for col, text in enumerate([str(row_id), ts, cat, detail, res]):
                item = QTableWidgetItem(str(text))
                match col:
                    case 2 | 3:
                        item.setTextAlignment(
                            Qt.AlignmentFlag.AlignLeft |
                            Qt.AlignmentFlag.AlignVCenter)
                    case _:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.history_table.setItem(idx, col, item)

    def delete_selected_history(self):
        row = self.history_table.currentRow()
        match row >= 0:
            case True:
                entry_id = int(self.history_table.item(row, 0).text())
                self.db.delete_entry(entry_id)
                self.refresh_history_view()

    def clear_all_history(self):
        reply = QMessageBox.question(
            self, "Clear History",
            "Wipe all logs? This also resets the ID counter.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        match reply:
            case QMessageBox.StandardButton.Yes:
                self.db.clear_history()          # resets autoincrement
                self.refresh_history_view()

    def export_history_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save History", "argentum_history.csv", "CSV (*.csv)")
        match bool(path):
            case True:
                with open(path, "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["ID","Timestamp","Name","Category","Detail","Result"])
                    w.writerows(self.db.get_history())

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 7 - Visuals  (HoloViews + Bokeh financial charts)
    # ═════════════════════════════════════════════════════════════════════════

    def init_visuals_tab(self) -> QWidget:
        """
        Premium financial visualization interface.
        No generic guidance, zero automated rendering lag.
        """
        widget = QWidget()
        main_l = QVBoxLayout(widget)
        main_l.setSpacing(6)

        hdr = QLabel("Financial Visualisations  -  Mathematical Vector Models")
        hdr.setStyleSheet(f"font-size:14px;font-weight:bold;color:{cp['C_CYAN']};")
        main_l.addWidget(hdr)
        main_l.addWidget(_make_divider())

        # ── Consolidated Parameters Control Deck ───────────────────────────────
        inp = QFrame()
        inp.setStyleSheet(
            f"background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};"
            f"border-radius:8px;padding:6px;")
        ig = QGridLayout(inp)
        ig.setHorizontalSpacing(14)

        def _vi(label, default, row, col) -> QLineEdit:
            ig.addWidget(QLabel(label), row, col)
            le = QLineEdit(default)
            le.setFixedWidth(110)
            ig.addWidget(le, row + 1, col)
            return le

        # Row 0 & 1 Inputs
        self.vis_pv = _vi("Principal / Base (R)", "10000", 0, 0)
        self.vis_nom_rate = _vi("Nominal Rate (%)", "8", 0, 1)
        self.vis_inflation = _vi("Inflation Rate (%)", "6", 0, 2)
        self.vis_years = _vi("Horizon (Years)", "20", 0, 3)
        self.vis_ann_g = _vi("Annuity Growth (%)", "5", 0, 4)

        # Row 2 & 3 Inputs
        self.vis_loan_pmt = _vi("Loan Payment (R/mo)", "2000", 2, 0)
        self.vis_loan_rate = _vi("Loan Rate (% p.a.)", "12", 2, 1)

        regen = QPushButton("▶  Execute Render")
        regen.setMinimumHeight(45)
        regen.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['cyan']['shaded']['pressed']}}}")
        regen.clicked.connect(self._render_all_visuals)
        ig.addWidget(regen, 2, 3, 2, 2)  # Balanced spanning layout
        main_l.addWidget(inp)

        # Dry commentary replacement for the AI placeholder text
        hint = QLabel("↑ Click Render. The engine will not auto-recalculate just because your mouse wandered off.")
        hint.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;padding:2px 6px;")
        main_l.addWidget(hint)

        # ── Chart Control Stack ───────────────────────────────────────────────
        self.vis_tabs = QTabWidget()
        self.vis_tabs.setStyleSheet(
            f"QTabBar::tab{{background:{cp['C_BG_1A1A1A']};padding:8px 18px;}}"
            f"QTabBar::tab:selected{{background:{cp['C_BG_2B2B2B']};"
            f"border-bottom:3px solid {cp['C_CYAN']};}}")

        self.vis_sunburst_view = QWebEngineView()
        self.vis_fvp_view = QWebEngineView()
        self.vis_annuity_view = QWebEngineView()
        self.vis_opp_view = QWebEngineView()

        for view, title in (
                (self.vis_sunburst_view, "✨  Inflation Decay"),
                (self.vis_fvp_view, "👻  Compounding Corona"),
                (self.vis_annuity_view, "🐍  Annuity Momentum"),
                (self.vis_opp_view, "😪  Opportunity Cost"),
        ):
            view.setHtml(self._vis_idle_html())
            self.vis_tabs.addTab(view, title)

        main_l.addWidget(self.vis_tabs, 1)

        # ── Asymmetric Dark Descriptions Footer ───────────────────────────────
        self.vis_desc = QLabel("")
        self.vis_desc.setWordWrap(True)
        self.vis_desc.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;padding:4px;")
        main_l.addWidget(self.vis_desc)

        _DESCS = [
            ("✨  Inflation Decay",
             "Center core is your money right now. Inner ring is what the bank statement promises you. "
             "Outer ring is the grim reality of what it can actually buy after inflation edits your wealth. "
             "Money is an illusion - wake up."),
            ("👻  Compounding Corona",
             "A geometric breakdown of how single deposits scale. The inner ring is your original capital. "
             "The outer glowing corona is compound interest working while you sleep. "
             "It's like drop-shipping, but realiable."),
            ("🐍  Annuity Ouroboros",
             "An escalating ring tracking cumulative payment streams. Visualises money that grows "
             "systematically over time. The outer ring expands rapidly as installments and "
             "compound growth feed each other - hence Ouroboros."),
            ("😪  Opportunity Cost",
             "A head-to-head tracking array showing your actual debt liquidation versus the phantom 'snack' money "
             "you could have built by investing those installments instead. The shaded void is the 'ghost money' "
             "surrendered to borrowing."),
        ]
        self.vis_tabs.currentChanged.connect(
            lambda i: self.vis_desc.setText(f"<b>{_DESCS[i][0]}</b>  -  {_DESCS[i][1]}"))
        self.vis_desc.setText(f"<b>{_DESCS[0][0]}</b>  -  {_DESCS[0][1]}")
        return widget

    def _render_all_visuals(self):
        try:
            pv = float(self.vis_pv.text() or "10000")
            nom_rate = float(self.vis_nom_rate.text() or "8")
            inflation = float(self.vis_inflation.text() or "6")
            years = int(float(self.vis_years.text() or "20"))
            ann_g = float(self.vis_ann_g.text() or "5") / 100.0
            loan_pmt = float(self.vis_loan_pmt.text() or "2000")
            loan_rate = float(self.vis_loan_rate.text() or "12")
        except ValueError:
            return

        self.vis_sunburst_view.setHtml(self._vis_loading_html())
        self.vis_fvp_view.setHtml(self._vis_loading_html())
        self.vis_annuity_view.setHtml(self._vis_loading_html())
        self.vis_opp_view.setHtml(self._vis_loading_html())

        # Dispatch complete parameters matrix
        self.vis_sunburst_view.setHtml(
            _build_sunburst_html(pv, nom_rate, inflation, years, self.graph_engine))
        self.vis_fvp_view.setHtml(
            _build_fv_pv_split_sunburst_html(pv, nom_rate, years, self.graph_engine))
        self.vis_annuity_view.setHtml(
            _build_annuity_vector_sunburst_html(pv, nom_rate, ann_g, years, self.graph_engine))
        self.vis_opp_view.setHtml(
            _build_opp_cost_html(loan_pmt, loan_rate, nom_rate, years, self.graph_engine))

        # ── Visuals Tab State Layouts ─────────────────────────────────────────────

    def _vis_idle_html(self) -> str:
        """Sleek dark-themed initial state panel."""
        return (
            f"<html><body style='background:{cp['C_BLACK']};color:{cp['C_SLATE']};"
            f"display:flex;flex-direction:column;justify-content:center;"
            f"align-items:center;height:100vh;"
            f"font-family:Inter,sans-serif;gap:14px; margin:0; overflow:hidden;'>"
            f"<span style='font-size:2.5em;'>&#x1F4CA;</span>"
            f"<span>Click <b style='color:{cp['C_CYAN']};'>▶ Execute Render</b> to initialize matrices</span>"
            f"</body></html>")

    def _vis_loading_html(self) -> str:
        """Render delay transition screen."""
        return (
            f"<html><body style='background:{cp['C_BLACK']};color:{cp['C_SLATE']};"
            f"display:flex;justify-content:center;align-items:center;"
            f"height:100vh;font-family:Inter,sans-serif;font-size:14px; margin:0; overflow:hidden;'>"
            f"<span>Calculating vectors & rendering engines…</span></body></html>")


    # ═════════════════════════════════════════════════════════════════════════
    # TAB 9 - Annuity  (Standard + Increasing)
    # ═════════════════════════════════════════════════════════════════════════



    def init_annuity_tab(self) -> QWidget:
        from Main_files.engine import IncreasingAnnuityEngine
        self._inc_ann_engine = IncreasingAnnuityEngine()

        widget = QWidget()
        layout = QVBoxLayout(widget)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Annuity Mode:"))
        self.ann_mode_combo = QComboBox()
        self.ann_mode_combo.addItems(["Standard Annuity", "Increasing Annuity"])
        self.ann_mode_combo.setFixedWidth(200)
        self.ann_mode_combo.currentIndexChanged.connect(
            lambda i: self.ann_stack.setCurrentIndex(i))
        mode_row.addWidget(self.ann_mode_combo)
        mode_row.addStretch()
        layout.addLayout(mode_row)
        layout.addWidget(_make_divider())

        self.ann_stack = QStackedWidget()
        layout.addWidget(self.ann_stack, 1)

        # PAGE 0 : Standard Annuity
        pg0 = QWidget()
        p0l = QVBoxLayout(pg0)

        self.annuity_display = QTextEdit()
        self.annuity_display.setReadOnly(True)
        self.annuity_display.setFont(QFont("Fira Code", 12))
        self.annuity_display.setStyleSheet(
            f"background:{cp['C_BLACK']};border:1px solid {cp['C_BORDER_333']};"
            f"border-radius:8px;")
        p0l.addWidget(self.annuity_display)

        inp0 = QFrame()
        inp0.setStyleSheet(
            f"background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};"
            f"border-radius:10px;")
        form0 = QGridLayout(inp0)

        _cb = (f"QComboBox{{border:2px solid {cp['C_CYAN']};border-radius:6px;"
               f"padding:4px;background:{cp['C_DARKER_BG']};color:{cp['C_WHITE']};"
               f"font-weight:bold;}}")

        self.fv_pv_principal = QComboBox(); self.fv_pv_principal.addItems(["Fv","Pv"])
        self.fv_pv_principal.setStyleSheet(_cb)
        self.annuity_compound_type = QComboBox()
        self.annuity_compound_type.addItems(["Effective","Nominal","Continuous"])
        self.annuity_compound_type.setStyleSheet(_cb)
        self.arrears_advanced = QComboBox(); self.arrears_advanced.addItems(["Arrears","Advanced"])
        self.arrears_advanced.setStyleSheet(_cb)
        self.target = QComboBox()
        self.target.addItems(
            ["Future value","Present value","Periodic payment(x)",
             "Interest(i)","Time (years)","Frequency(p)"])
        self.target.setStyleSheet(_cb)

        for col, (lbl, wgt) in enumerate([
            ("Relationship to:", self.fv_pv_principal),
            ("Compound Type:",   self.annuity_compound_type),
            ("Timing:",          self.arrears_advanced),
            ("Target Variable:", self.target),
        ]):
            form0.addWidget(QLabel(lbl), 0, col)
            form0.addWidget(wgt,         1, col)

        pair_data = [
            ("Future Value:",      "future_val_input",   "FV (if known)",        2, 0),
            ("Present Value:",     "present_val_input",  "PV (if known)",        2, 2),
            ("Periodic Pay (x):",  "periodic_pay_input", "Payment amount",       3, 0),
            ("Interest Rate (%):", "Interest_val_input", "Annual/periodic rate", 3, 2),
            ("Time (n):",          "time_year_input",    "Duration in years",    4, 0),
            ("Frequency (p):",     "frequency_input",    "Payments per year",    4, 2),
        ]
        for lbl, attr, ph, row, col in pair_data:
            form0.addWidget(QLabel(lbl), row, col)
            le = QLineEdit(); le.setPlaceholderText(ph)
            setattr(self, attr, le)
            form0.addWidget(le, row, col + 1)
        p0l.addWidget(inp0)

        ctrl0 = QHBoxLayout()
        find_btn = QPushButton("Find target variable")
        find_btn.clicked.connect(self.handle_annuity_calculation)
        clear_ann_btn = QPushButton("Clear")
        clear_ann_btn.setObjectName("Destructive")
        clear_ann_btn.setFixedWidth(72)
        clear_ann_btn.clicked.connect(lambda: self.annuity_display.clear())
        rr0, self.ann_round = _make_round_row(4)
        ctrl0.addWidget(find_btn)
        ctrl0.addWidget(clear_ann_btn)
        ctrl0.addWidget(rr0)
        p0l.addLayout(ctrl0)
        self.annuity_compound_type.currentIndexChanged.connect(
            self._on_annuity_comp_changed)
        self.ann_stack.addWidget(pg0)

        # PAGE 1 : Increasing Annuity
        pg1 = QWidget()
        p1l = QVBoxLayout(pg1)

        self.inc_ann_display = QTextEdit()
        self.inc_ann_display.setReadOnly(True)
        self.inc_ann_display.setFont(QFont("Fira Code", 11))
        self.inc_ann_display.setStyleSheet(
            f"background:{cp['C_BLACK']};border:1px solid {cp['C_BORDER_333']};border-radius:8px;")
        p1l.addWidget(self.inc_ann_display, 2)

        # Space-saving Header Row: Mode selection and Notation alignment side-by-side
        sub_row = QHBoxLayout()
        sub_row.addWidget(QLabel("Calculation Mode:"))
        self.inc_ann_sub = QComboBox()
        self.inc_ann_sub.addItems([
            "Direct Solve  (single annuity)",
            "Equation of Value  (multi-stream / time-shifted)",
        ])
        self.inc_ann_sub.setFixedWidth(260)
        self.inc_ann_sub.currentIndexChanged.connect(lambda i: self.inc_ann_substack.setCurrentIndex(i))
        sub_row.addWidget(self.inc_ann_sub)

        sub_row.addWidget(QLabel('Notation:'))
        self.eq_notation = QComboBox()
        self.eq_notation.addItems(['Personal  (g, fp, fg, n)', 'University  (j, k, m, n)'])
        self.eq_notation.setFixedWidth(200)
        self.eq_notation.currentIndexChanged.connect(self._refresh_eq_notation)
        sub_row.addWidget(self.eq_notation)
        sub_row.addStretch()
        p1l.addLayout(sub_row)

        self.inc_ann_substack = QStackedWidget()

        # ── SUB-PAGE 0 : Direct Solve Control Deck ────────────────────────────
        sp0 = QWidget();
        sp0l = QVBoxLayout(sp0)
        inp1 = QFrame()
        inp1.setStyleSheet(
            f"background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};border-radius:8px;padding:6px;")
        g1 = QGridLayout(inp1)

        self.inc_target = QComboBox()
        self.inc_target.addItems([
            "pv (Present Value)", "fv (Future Value)", "x (First Payment)",
            "g (Growth Rate)", "i_nominal (Rate)", "n_years (Duration)",
        ])
        self.inc_target.setStyleSheet(_cb)
        g1.addWidget(QLabel("Target:"), 0, 0);
        g1.addWidget(self.inc_target, 0, 1)

        self.inc_timing = QComboBox()
        self.inc_timing.addItems(["Arrears (end)", "Advance (start)", "Continuous (flow)"])
        self.inc_timing.setStyleSheet(_cb)
        g1.addWidget(QLabel("Timing:"), 0, 2);
        g1.addWidget(self.inc_timing, 0, 3)

        self.inc_comp_type = QComboBox()
        self.inc_comp_type.addItems(["Nominal", "Effective", "Continuous"])
        self.inc_comp_type.setStyleSheet(_cb)
        g1.addWidget(QLabel("Compounding:"), 0, 4);
        g1.addWidget(self.inc_comp_type, 0, 5)

        # Named labels to hook our dynamic notation swapper engine onto
        self.lbl_direct_x = QLabel("First Payment (x):")
        self.lbl_direct_i = QLabel("Interest Rate (%):")
        self.lbl_direct_fp = QLabel("Payment Freq (fp):")
        self.lbl_direct_fg = QLabel("Growth Freq (fg):")
        self.lbl_direct_g = QLabel("Growth Rate (g%):")
        self.lbl_direct_n = QLabel("Duration (years):")

        # Layout grids
        g1.addWidget(self.lbl_direct_x, 1, 0);
        self.inc_x = QLineEdit();
        g1.addWidget(self.inc_x, 1, 1)
        g1.addWidget(self.lbl_direct_i, 1, 2);
        self.inc_i = QLineEdit();
        g1.addWidget(self.inc_i, 1, 3)
        g1.addWidget(self.lbl_direct_fp, 2, 0);
        self.inc_fp = QLineEdit("12");
        g1.addWidget(self.inc_fp, 2, 1)
        g1.addWidget(self.lbl_direct_fg, 2, 2);
        self.inc_fg = QLineEdit("1");
        g1.addWidget(self.inc_fg, 2, 3)
        g1.addWidget(self.lbl_direct_g, 3, 0);
        self.inc_g = QLineEdit();
        g1.addWidget(self.inc_g, 3, 1)
        g1.addWidget(self.lbl_direct_n, 3, 2);
        self.inc_n = QLineEdit();
        g1.addWidget(self.inc_n, 3, 3)

        g1.addWidget(QLabel("Known PV (R):"), 4, 0);
        self.inc_pv_known = QLineEdit();
        g1.addWidget(self.inc_pv_known, 4, 1)
        g1.addWidget(QLabel("Known FV (R):"), 4, 2);
        self.inc_fv_known = QLineEdit();
        g1.addWidget(self.inc_fv_known, 4, 3)
        g1.addWidget(QLabel("t-start (period):"), 5, 0);
        self.inc_tstart = QLineEdit("1");
        g1.addWidget(self.inc_tstart, 5, 1)

        sp0l.addWidget(inp1)
        ctrl1 = QHBoxLayout()
        solve1_btn = QPushButton("Solve")
        solve1_btn.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}")
        solve1_btn.clicked.connect(self.handle_inc_ann_direct)
        rr1, self.inc_round = _make_round_row(4)
        clear_inc_btn = QPushButton("Clear")
        clear_inc_btn.setObjectName("Destructive")
        clear_inc_btn.setFixedWidth(72)
        clear_inc_btn.clicked.connect(lambda: self.inc_ann_display.clear())
        ctrl1.addWidget(solve1_btn)
        ctrl1.addWidget(clear_inc_btn)
        ctrl1.addWidget(rr1)
        sp0l.addLayout(ctrl1);
        sp0l.addStretch()
        self.inc_ann_substack.addWidget(sp0)

        # ── SUB-PAGE 1 : Equation of Value (Compressed) ───────────────────────
        sp1 = QWidget();
        sp1l = QVBoxLayout(sp1)

        # Optimized Horizontal Environmental Frame - all options mapped onto a single row
        global_env_frame = QFrame()
        global_env_frame.setStyleSheet(
            f"QFrame{{background:{cp['C_DARKER_BG']}; border:1px solid {cp['C_BORDER_333']}; border-radius:6px; padding:6px;}}")
        gef_layout = QHBoxLayout(global_env_frame)

        gef_layout.addWidget(QLabel("<b>Rate (%):</b>"))
        self.eq_global_i = QLineEdit("12")
        self.eq_global_i.setFixedWidth(55)
        self.eq_global_i.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gef_layout.addWidget(self.eq_global_i)

        gef_layout.addWidget(QLabel("<b>Freq (p):</b>"))
        self.eq_global_p = QLineEdit("12")
        self.eq_global_p.setFixedWidth(45)
        self.eq_global_p.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gef_layout.addWidget(self.eq_global_p)

        gef_layout.addWidget(QLabel("<b>Comp:</b>"))
        self.eq_global_comp = QComboBox()
        self.eq_global_comp.addItems(["Nominal", "Effective", "Continuous", "Simple"])
        self.eq_global_comp.setFixedWidth(95)
        gef_layout.addWidget(self.eq_global_comp)

        gef_layout.addWidget(QLabel("<b>Eval t:</b>"))
        self.eq_global_eval_t = QLineEdit("")
        self.eq_global_eval_t.setPlaceholderText("Optional")
        self.eq_global_eval_t.setFixedWidth(70)
        self.eq_global_eval_t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gef_layout.addWidget(self.eq_global_eval_t)

        gef_layout.addWidget(QLabel("<b>Target:</b>"))
        self.eq_target_var = QComboBox()
        self.eq_target_var.addItems([
            "Global Interest Rate (i)",
            "Global Frequency (p)",
            "Annuity First Payment (x)",
            "Annuity Growth Rate (g)",
            "Annuity Duration (n)",
            "Annuity Start Period (ts)",
            "Annuity Payment Freq (fp)",
            "Annuity Growth Freq (fg)",
            "Lump Sum Amount (R)",
            "Lump Sum Time (t)"
        ])
        self.eq_target_var.setFixedWidth(190)
        gef_layout.addWidget(self.eq_target_var)
        gef_layout.addStretch()
        sp1l.addWidget(global_env_frame)

        self.eq_streams_container = QWidget()
        self.eq_streams_layout = QVBoxLayout(self.eq_streams_container)
        self.eq_streams_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        eq_scroll = QScrollArea()
        eq_scroll.setWidgetResizable(True)
        eq_scroll.setStyleSheet(f"background:{cp['C_BLACK']};border:1px solid {cp['C_BORDER_333']};")
        eq_scroll.setWidget(self.eq_streams_container)
        sp1l.addWidget(eq_scroll, 3)
        self._eq_stream_widgets: list[dict] = []

        eq_btn_row = QHBoxLayout()
        add_ls_btn = QPushButton('+ Lump Sum')
        add_ls_btn.clicked.connect(lambda: self._add_eq_stream('lump_sum'))
        add_ia_btn = QPushButton('+ Increasing Annuity')
        add_ia_btn.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}} QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}")
        add_ia_btn.clicked.connect(lambda: self._add_eq_stream('increasing_annuity'))
        solve_eq_btn = QPushButton('⚡  Solve Equation of Value')
        solve_eq_btn.setStyleSheet(
            f"QPushButton{{{cb['emerald']['shaded']['normal']} color:{cp['C_BLACK']};}} QPushButton:hover{{{cb['emerald']['shaded']['hover']}}}")
        solve_eq_btn.clicked.connect(self.handle_inc_ann_equilibrium)
        rr2, self.eq_round = _make_round_row(4)
        clear_eq_btn = QPushButton("Clear")
        clear_eq_btn.setObjectName("Destructive")
        clear_eq_btn.setFixedWidth(72)
        clear_eq_btn.clicked.connect(lambda: self.inc_ann_display.clear())
        eq_btn_row.addWidget(add_ls_btn)
        eq_btn_row.addWidget(add_ia_btn)
        eq_btn_row.addStretch()
        eq_btn_row.addWidget(clear_eq_btn)
        eq_btn_row.addWidget(solve_eq_btn)
        eq_btn_row.addWidget(rr2)
        sp1l.addLayout(eq_btn_row)
        self.inc_ann_substack.addWidget(sp1)

        p1l.addWidget(self.inc_ann_substack, 3)
        self.inc_ann_substack.setCurrentIndex(0)
        self.ann_stack.addWidget(pg1)

        # Fire initial structural label assignment
        self._refresh_eq_notation()
        return widget

    def _on_annuity_comp_changed(self):
        is_cont = self.annuity_compound_type.currentText() == "Continuous"
        self.frequency_input.setEnabled(not is_cont)
        self.arrears_advanced.setEnabled(not is_cont)
        match is_cont:
            case True:
                self.frequency_input.setPlaceholderText("N/A (continuous)")
                self.frequency_input.clear()
            case False:
                self.frequency_input.setPlaceholderText("Payments per year")

    def handle_annuity_calculation(self):
        try:
            target_map = {
                "Future value":"fv","Present value":"pv",
                "Periodic payment(x)":"pay","Interest(i)":"interest",
                "Time (years)":"years","Frequency(p)":"period",
            }
            ui_target     = self.target.currentText()
            engine_target = target_map[ui_target]

            def _v(le):
                t = le.text().strip()
                match t:
                    case "": return None
                    case _:  return float(self.engine.evaluate(t))

            fv=_v(self.future_val_input); pv=_v(self.present_val_input)
            pay=_v(self.periodic_pay_input); i=_v(self.Interest_val_input)
            years=_v(self.time_year_input); period=_v(self.frequency_input)
            comp=self.annuity_compound_type.currentText()
            mode=self.fv_pv_principal.currentText()
            timing=self.arrears_advanced.currentText()
            dp=self.ann_round.value()

            res = self.engine.annuity_sympy(
                target=engine_target, future_value=fv, present_value=pv,
                pay=pay, interest=i, years=years,
                period=int(period) if period is not None else None,
                compounding_type=comp, fv_pv=mode, beginning_end=timing)

            match engine_target:
                case "interest":   result_str = f"{float(res)*100:,.{dp}f}%"
                case "fv"|"pv"|"pay": result_str = f"R {float(res):,.{dp}f}"
                case _:            result_str = f"{float(res):,.{dp}f}"

            self.annuity_display.append(_result_html("Solved", result_str, cp["C_CYAN"]))
            self.annuity_display.append(_section_divider_html())
            self.db.log_calculation(f"Annuity: {ui_target}", "Annuity",
                                    f"{mode},{comp},{timing}", str(res))
        except Exception as e:
            self.annuity_display.append(
                f"<span style='color:{cp['C_CRIMSON']};'>Error: {e}</span>")
            self.annuity_display.append(_section_divider_html())

    def handle_inc_ann_direct(self):
        try:
            eng = self._inc_ann_engine

            def _f(attr, div=1.0):
                t = getattr(self, attr).text().strip()
                match t:
                    case "":
                        return None
                    case _:
                        return float(self.engine.evaluate(t)) / div

            raw_target = self.inc_target.currentText().split(" ")[0]
            x = _f("inc_x")
            raw_i = _f("inc_i")
            fp = int(_f("inc_fp") or 12)
            fg = int(_f("inc_fg") or 1)
            g = _f("inc_g", 100.0)
            n = _f("inc_n")
            pv_k = _f("inc_pv_known")
            fv_k = _f("inc_fv_known")
            t_st = float(self.inc_tstart.text().strip() or "1")
            dp = self.inc_round.value()

            if raw_i is not None:
                comp_mode = self.inc_comp_type.currentText()
                if comp_mode == "Effective":
                    converted = self.engine.convert_rate(Decimal(str(raw_i)), "Effective", "Nominal", "Annual",
                                                         "Custom", to_custom=Decimal(str(fp)))
                    i_n = float(converted['equivalent_rate']) / 100.0
                elif comp_mode == "Continuous":
                    converted = self.engine.convert_rate(Decimal(str(raw_i)), "Continuous", "Nominal", "Annual",
                                                         "Custom", to_custom=Decimal(str(fp)))
                    i_n = float(converted['equivalent_rate']) / 100.0
                else:
                    i_n = raw_i / 100.0
            else:
                i_n = None

            timing_map = {0: "arrears", 1: "advance", 2: "continuous"}
            active_timing = timing_map.get(self.inc_timing.currentIndex(), "arrears")

            # Fire execution call - backend now manages structural timing entirely
            result = eng.solve(
                target=raw_target, x=x, i_nominal=i_n,
                freq_payment=fp, freq_growth=fg,
                g=g, n_years=n, pv_val=pv_k, fv_val=fv_k,
                t_start=t_st, timing=active_timing
            )

            labs = self._notation_labels()
            match raw_target:
                case "pv" | "fv":
                    label = "PV" if raw_target == "pv" else "FV"; display = f"R {result:,.{dp}f}"
                case "x":
                    label = f"First Payment ({labs['x']})"; display = f"R {result:,.{dp}f}"
                case "g":
                    label = f"Growth Rate ({labs['g']})"; display = f"{result * 100:,.{dp}f}% per period"
                case "i_nominal":
                    label = "Nominal Rate (i)"; display = f"{result * 100:,.{dp}f}% p.a."
                case "n_years":
                    label = f"Duration ({labs['n']})"; display = f"{result:,.{dp}f} years"
                case _:
                    label = raw_target; display = str(result)

            self.inc_ann_display.append(_result_html("Increasing Annuity Matrix Outturn", "", cp["C_EMERALD"]))
            self.inc_ann_display.append(_result_html(label, display, cp["C_CYAN"]))
            self.inc_ann_display.append(_result_html(f"{labs['fp']} / {labs['fg']}", f"{fp} / {fg}", cp["C_SLATE"]))
            self.inc_ann_display.append(_result_html("Timing Vector", active_timing.upper(), cp["C_SLATE"]))
            self.inc_ann_display.append(_section_divider_html())
            self.db.log_calculation(f"Inc.Ann:{raw_target}", "Annuity", f"i={i_n * 100 if i_n else 0:.2f}%",
                                    str(result))

        except Exception as e:
            self.inc_ann_display.append(f"<span style='color:{cp['C_CRIMSON']};'>Error: {e}</span>")
            self.inc_ann_display.append(_section_divider_html())

    def _notation_labels(self):
        match self.eq_notation.currentIndex():
            case 1:  # University Notation
                return {'x': 'X', 'g': 'j', 'fp': 'k', 'fg': 'm', 'n': 'n'}
            case _:  # Personal Notation
                return {'x': 'x', 'g': 'g', 'fp': 'fp', 'fg': 'fg', 'n': 'n'}

    def _refresh_eq_notation(self):
        labs = self._notation_labels()

        # 1. Dynamically update Direct Solve UI labels
        if hasattr(self, "lbl_direct_x"):
            self.lbl_direct_x.setText(f"First Payment ({labs['x']}):")
            self.lbl_direct_g.setText(f"Growth Rate ({labs['g']}%):")
            self.lbl_direct_fp.setText(f"Payment Freq ({labs['fp']}):")
            self.lbl_direct_fg.setText(f"Growth Freq ({labs['fg']}):")
            self.lbl_direct_n.setText(f"Duration ({labs['n']} yrs):")

        # 2. Dynamically update Equation of Value stream cards
        for sw in self._eq_stream_widgets:
            for store_key, lab_key in [('g_lbl', 'g'), ('fp_lbl', 'fp'), ('fg_lbl', 'fg'), ('n_lbl', 'n')]:
                lbl_w = sw.get(store_key)
                match lbl_w:
                    case None:
                        pass
                    case w:
                        sub = sw.get('sub_idx', '')
                        w.setText(f"{labs[lab_key]}{sub} =")

    def _add_eq_stream(self, kind: str):
        idx  = len(self._eq_stream_widgets) + 1
        labs = self._notation_labels()
        # subscript chars 0-9
        SUB = str.maketrans('0123456789', '\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089')
        sub = str(idx).translate(SUB)

        frame = QFrame()
        frame.setStyleSheet(
            f"QFrame{{background:{cp['C_BG_1A1A1A']};border:1px solid "
            f"{cp['C_BORDER_333']};border-radius:6px;margin:3px;padding:6px;}}")

        grid = QGridLayout(frame)
        grid.setSpacing(4)
        grid.setContentsMargins(4, 4, 4, 4)

        # Row 0: header
        idx_lbl = QLabel(f"#{idx}")
        idx_lbl.setFixedWidth(28)
        idx_lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-weight:bold;font-size:13px;")
        grid.addWidget(idx_lbl, 0, 0)

        kind_col = cp['C_YELLOW'] if kind == 'lump_sum' else cp['C_CYAN']
        kind_lbl = QLabel('Lump Sum' if kind == 'lump_sum' else 'Inc. Annuity')
        kind_lbl.setStyleSheet(f"color:{kind_col};font-weight:bold;")
        grid.addWidget(kind_lbl, 0, 1)

        dir_lbl = QLabel('Direction:')
        dir_lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;")
        grid.addWidget(dir_lbl, 0, 2)
        dir_cb = QComboBox(); dir_cb.addItems(['in', 'out']); dir_cb.setFixedWidth(60)
        grid.addWidget(dir_cb, 0, 3)

        widgets: dict = {'kind': kind, 'dir_cb': dir_cb, 'sub_idx': sub}

        rem = QPushButton('\u2716')
        rem.setFixedWidth(28); rem.setObjectName('Destructive')
        rem.clicked.connect(lambda: self._remove_eq_stream(frame, widgets))
        grid.addWidget(rem, 0, 12, 1, 1)

        # Row 1: parameters
        match kind:
            case 'lump_sum':
                params = [
                    ('R =',   'amount', 'Amount  (e.g. 15000)',    180),
                    ('t =',   't',      'Period from t=0  (0=now)', 120),
                ]
                for col, (lbl_txt, key, ph, w) in enumerate(params):
                    lbl = QLabel(lbl_txt)
                    lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;")
                    grid.addWidget(lbl, 1, col * 2)
                    le = QLineEdit(); le.setPlaceholderText(ph); le.setMinimumWidth(w)
                    grid.addWidget(le, 1, col * 2 + 1)
                    widgets[key] = le

            case 'increasing_annuity':
                # Direct card layout containing dropdown pickers for timing states and payment frequencies
                grid.addWidget(QLabel("Timing:"), 0, 4)
                timing_cb = QComboBox()
                timing_cb.addItems(["Arrears", "Advance", "Continuous"])
                timing_cb.setFixedWidth(100)
                grid.addWidget(timing_cb, 0, 5)
                widgets["timing_cb"] = timing_cb

                params = [
                    ('Payment x =', 'x', 'Amount (blank if unknown)', None, 140),
                    (f"{labs['fp']}{sub} =", 'fp', 'Pmts/Yr (e.g. 12)', 'fp_lbl', 80),
                    (f"{labs['fg']}{sub} =", 'fg', 'Growth/Yr (e.g. 1)', 'fg_lbl', 80),
                    (f"{labs['g']}{sub} % =", 'g', 'Growth % per period', 'g_lbl', 90),
                    (f"{labs['n']} =", 'n', 'Duration (Years)', 'n_lbl', 80),
                    ('t-start =', 'ts', 'First payment timeline period', None, 110),
                ]
                for col, (lbl_txt, key, ph, store_key, w) in enumerate(params):
                    lbl = QLabel(lbl_txt)
                    lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;")
                    grid.addWidget(lbl, 1, col * 2)
                    le = QLineEdit();
                    le.setPlaceholderText(ph);
                    le.setMinimumWidth(w)
                    grid.addWidget(le, 1, col * 2 + 1)
                    widgets[key] = le
                    if store_key:
                        widgets[store_key] = lbl

        self.eq_streams_layout.addWidget(frame)
        self._eq_stream_widgets.append(widgets)

    def _remove_eq_stream(self, frame: QFrame, widgets: dict):
        self._eq_stream_widgets = [w for w in self._eq_stream_widgets if w is not widgets]
        frame.setParent(None); frame.deleteLater()
        # No renumbering needed - stream IDs are cosmetic only

    def handle_inc_ann_equilibrium(self):
        from Main_files.engine import IncAnnuityStream
        try:
            # ── 1. Map the Dropdown Target to a Unified Engine Key via Match-Case ──
            ui_target = self.eq_target_var.currentText()
            match ui_target:
                case "Global Interest Rate (i)":
                    target_var = "global_i"
                case "Global Frequency (p)":
                    target_var = "global_p"
                case "Annuity First Payment (x)":
                    target_var = "annuity_x"
                case "Annuity Growth Rate (g)":
                    target_var = "annuity_g"
                case "Annuity Duration (n)":
                    target_var = "annuity_n"
                case "Annuity Start Period (ts)":
                    target_var = "annuity_ts"
                case "Annuity Payment Freq (fp)":
                    target_var = "annuity_fp"
                case "Annuity Growth Freq (fg)":
                    target_var = "annuity_fg"
                case "Lump Sum Amount (R)":
                    target_var = "lump_amount"
                case "Lump Sum Time (t)":
                    target_var = "lump_t"
                case _:
                    raise ValueError("Unknown target variable variant selection.")

            # ── 2. Extract and Parse Environment Inputs ──
            g_i_txt = self.eq_global_i.text().strip()
            g_p_txt = self.eq_global_p.text().strip()

            global_i = (float(self.engine.evaluate(g_i_txt)) / 100.0) if target_var != "global_i" else None
            global_p = int(self.engine.evaluate(g_p_txt)) if target_var != "global_p" else None
            global_comp = self.eq_global_comp.currentText()

            eval_t_raw = self.eq_global_eval_t.text().strip()
            eval_t = float(self.engine.evaluate(eval_t_raw)) if (eval_t_raw and eval_t_raw != "?") else None

            # ... inside handle_inc_ann_equilibrium ...
            streams = []
            for sw in self._eq_stream_widgets:
                kind = sw["kind"]
                direction = sw["dir_cb"].currentText()

                def _parse(key, divisor=1.0, _sw=sw):
                    widget = _sw.get(key)
                    if not widget: return None
                    txt = widget.text().strip()
                    if txt in ["", "?"]: return None
                    return float(self.engine.evaluate(txt)) / divisor

                match kind:
                    case "lump_sum":
                        streams.append(IncAnnuityStream(
                            kind="lump_sum", direction=direction,
                            # FORCE None if this is the target
                            amount=None if target_var == "lump_amount" else _parse("amount"),
                            t=None if target_var == "lump_t" else _parse("t")
                        ))
                    case "increasing_annuity":
                        streams.append(IncAnnuityStream(
                            kind="increasing_annuity", direction=direction,
                            x=_parse("x"),  # Preserves Stream 2's input while letting Stream 1 stay None
                            i_nominal=None,
                            freq_payment=_parse("fp"),
                            freq_growth=_parse("fg"),
                            g=_parse("g", 100.0),
                            n_years=_parse("n"),
                            t_start=_parse("ts"),
                            timing=sw["timing_cb"].currentText().lower()
                        ))

            # Fire absolute precision symbolic solver
            res = self._inc_ann_engine.equilibrium_solve(
                streams=streams, global_i_nominal=global_i,
                global_freq=global_p, global_comp=global_comp,
                target_var=target_var, eval_time=eval_t
            )

            dp = self.eq_round.value()

            self.inc_ann_display.append(_result_html("Equation of Value - Solved", "", cp["C_EMERALD"]))

            match target_var:
                case "global_i" | "annuity_g":
                    display_string = f"{res['solved_val'] * 100:,.{dp}f}%"
                case "global_p" | "annuity_fp" | "annuity_fg":
                    display_string = f"{int(res['solved_val'])} cycles/frequency steps"
                case "lump_t" | "annuity_n" | "annuity_ts":
                    display_string = f"{res['solved_val']:,.{dp}f} timeline units"
                case _:
                    display_string = f"R {res['solved_val']:,.{dp}f}"

            self.inc_ann_display.append(
                _result_html(f"Solved Parameter [{target_var.upper()}]", display_string, cp["C_CYAN"]))
            self.inc_ann_display.append(
                _result_html("Aggregate Inflows PV", f"R {res['pv_in_total']:,.{dp}f}", cp["C_EMERALD"]))
            self.inc_ann_display.append(
                _result_html("Aggregate Outflows PV", f"R {res['pv_out_total']:,.{dp}f}", cp["C_CRIMSON"]))

            match res.get("net_eval_value"):
                case None:
                    pass
                case val:
                    self.inc_ann_display.append(
                        _result_html(f"Accumulated Net Value (t={eval_t_raw})", f"R {val:,.{dp}f}",
                                     cp["C_PURPLE"]))

            self.inc_ann_display.append(_section_divider_html())

            # Log absolute unrounded machine precision straight to database
            self.db.log_calculation(
                name=f"EqValue Solver ({target_var})",
                category="Annuity",
                detail=f"Total active entries: {len(streams)} running under {global_comp} setups.",
                result=str(res['solved_val'])
            )

        except Exception as e:
            self.inc_ann_display.append(f"<span style='color:{cp['C_CRIMSON']};'><b>Error:</b> {e}</span>")
            self.inc_ann_display.append(_section_divider_html())

    # TAB 10 - Loan Engine  (lazy-built)
    # ═════════════════════════════════════════════════════════════════════════

    def init_loan_tab(self) -> QWidget:

        widget    = QWidget()
        main_vl   = QVBoxLayout(widget)

        # Header
        hdr = QHBoxLayout()
        ttl = QLabel("LOAN ENGINE")
        ttl.setStyleSheet(
            f"font-size:20px;font-weight:bold;color:{cp['C_CYAN']};")
        hdr.addWidget(ttl); hdr.addStretch()
        self.loan_mode_select = QComboBox()
        self.loan_mode_select.addItems(["Schedule Mode","Variable Mode"])
        self.loan_mode_select.setFixedWidth(200)
        self.loan_mode_select.currentIndexChanged.connect(self.switch_loan_mode)
        hdr.addWidget(QLabel("Operation Mode:"))
        hdr.addWidget(self.loan_mode_select)
        main_vl.addLayout(hdr)

        content = QHBoxLayout()

        # Left panel
        left  = QFrame()
        left.setFixedWidth(300)
        left.setStyleSheet(
            f"background:{cp['C_DARKER_BG']}; border-right:1px solid {cp['C_BORDER_333']};")
        ll = QVBoxLayout(left)

        def _inp(label, ph):
            ll.addWidget(QLabel(label))
            le = QLineEdit(); le.setPlaceholderText(ph)
            ll.addWidget(le)
            return le

        self.loan_amount_in   = _inp("Principal Amount (L):", "e.g. 100000")
        self.loan_payment_in  = _inp("Periodic Payment (X):", "e.g. 2000")
        self.loan_rate_in     = _inp("Periodic Interest (%):", "e.g. 0.75")
        self.loan_nper_in     = _inp("Number of Periods (n):", "e.g. 60")
        self.loan_freq_in     = _inp("Frequency (per year):", "12 for Monthly")
        self.loan_freq_in.setText("12")

        ll.addWidget(QLabel("Compounding Type:"))
        self.loan_comp_type = QComboBox()
        self.loan_comp_type.addItems(["Effective","Nominal","Continuous"])
        ll.addWidget(self.loan_comp_type)

        ll.addWidget(QLabel("Payment Timing:"))
        self.loan_mode = QComboBox()
        self.loan_mode.addItems(["Arrears","Advance"])
        ll.addWidget(self.loan_mode)

        # Solve-for (Variable Mode only)
        self.loan_target_row = QWidget()
        trl = QVBoxLayout(self.loan_target_row)
        trl.setContentsMargins(0, 5, 0, 5)
        trl.addWidget(QLabel("Solve For:"))
        self.loan_target_var = QComboBox()
        self.loan_target_var.addItems([
            "L (Principal)","X (Payment)",
            "i (Interest Rate)","n (Total Periods)",
            "B_k (Balance at k)","I_k (Interest at k)",
            "C_k (Capital at k)","I_total (Total Interest)",
        ])
        self.loan_target_var.currentIndexChanged.connect(
            self.toggle_loan_period_input)
        trl.addWidget(self.loan_target_var)

        self.loan_period_k_row = QWidget()
        kl = QHBoxLayout(self.loan_period_k_row)
        kl.setContentsMargins(0, 0, 0, 0)
        kl.addWidget(QLabel("Period (k):"))
        self.loan_period_k_in = QSpinBox()
        self.loan_period_k_in.setRange(1, 9999)
        self.loan_period_k_in.setValue(1)
        kl.addWidget(self.loan_period_k_in)
        trl.addWidget(self.loan_period_k_row)
        self.loan_period_k_row.setVisible(False)
        ll.addWidget(self.loan_target_row)
        self.loan_target_row.setVisible(False)

        ll.addWidget(QLabel("Table Display:"))
        self.loan_display_mode = QComboBox()
        self.loan_display_mode.addItems(["Dates","Periods"])
        self.loan_display_mode.currentIndexChanged.connect(
            lambda i: self.loan_table_model.set_show_dates(i == 0))
        ll.addWidget(self.loan_display_mode)

        self.loan_start_date_in = _inp("Start Date (YYYY-MM-DD):",
                                       datetime.date.today().isoformat())

        rr, self.loan_round = _make_round_row(2)
        ll.addWidget(rr)
        ll.addSpacing(10)

        self.loan_calc_btn = QPushButton("GENERATE AMORTISATION SCHEDULE")
        self.loan_calc_btn.setStyleSheet(
            f"QPushButton{{{cb['cyan']['shaded']['normal']} color:{cp['C_BLACK']};}}"
            f"QPushButton:hover{{{cb['cyan']['shaded']['hover']}}}"
            f"QPushButton:pressed{{{cb['cyan']['shaded']['pressed']}}}")
        self.loan_calc_btn.clicked.connect(self.handle_loan_calculation)
        ll.addWidget(self.loan_calc_btn)
        ll.addStretch()
        content.addWidget(left)

        # Right stack
        self.loan_stack = QStackedWidget()

        # Page 0: Schedule
        sch = QWidget(); sl = QVBoxLayout(sch)
        vs_row = QHBoxLayout()

        summary_box = QGroupBox("Key Metrics")
        summary_box.setStyleSheet(
            f"QGroupBox{{font-weight:bold;border:1px solid {cp['C_BORDER_333']};"
            f"margin-top:10px;color:{cp['C_CYAN']};}} "
            f"QGroupBox::title{{subcontrol-origin:margin;left:10px;}}")
        sum_l = QGridLayout(summary_box)
        sum_l.setContentsMargins(10, 20, 10, 10)

        def _sum_item(label, attr, row):
            lbl = QLabel(label)
            lbl.setStyleSheet(f"font-size:11px;color:{cp['C_SLATE']};border:none;")
            val_lbl = QLabel("R 0.00")
            val_lbl.setStyleSheet(
                f"font-size:14px;color:{cp['C_CYAN']};font-weight:bold;border:none;")
            setattr(self, attr, val_lbl)
            sum_l.addWidget(lbl, row, 0)
            sum_l.addWidget(val_lbl, row, 1, Qt.AlignmentFlag.AlignRight)

        _sum_item("Total Interest:", "lbl_total_interest", 0)
        _sum_item("Total Paid:",     "lbl_total_paid",     1)
        _sum_item("Payoff Date:",    "lbl_payoff_date",    2)
        self.lbl_payoff_date.setText("N/A")
        vs_row.addWidget(summary_box, 1)

        self.loan_plot_container = pg.GraphicsLayoutWidget()
        self.loan_plot_container.setBackground(cp["C_BLACK"])
        vs_row.addWidget(self.loan_plot_container, 3)

        self.balance_plot = self.loan_plot_container.addPlot(
            title=f"<span style='color:{cp['C_CYAN']};font-weight:bold;'>Remaining Balance</span>",
            axisItems={"left": CurrencyAxis(orientation="left")})
        self.balance_plot.showGrid(x=True, y=True, alpha=0.3)
        self.balance_plot.setLabel("bottom", "Period")
        self.balance_curve = self.balance_plot.plot(
            pen=pg.mkPen(cp["C_CYAN"], width=2))

        self.loan_plot_container.nextRow()
        self.payment_plot = self.loan_plot_container.addPlot(
            title=f"<span style='color:{cp['C_CYAN']};font-weight:bold;'>Payment Composition</span>",
            axisItems={"left": CurrencyAxis(orientation="left")})
        self.payment_plot.showGrid(x=True, y=True, alpha=0.3)
        self.payment_plot.setLabel("bottom", "Period")
        self.payment_plot.addLegend(offset=(30, 10))

        sl.addLayout(vs_row, 1)
        sl.addWidget(_make_divider())

        ledger_lbl = QLabel("PERIOD-BY-PERIOD LEDGER")
        ledger_lbl.setStyleSheet(
            f"font-weight:bold;color:{cp['C_SLATE']};margin-top:5px;")
        sl.addWidget(ledger_lbl)

        self.loan_table_view = QTableView()
        self.loan_table_view.setAlternatingRowColors(True)
        self.loan_table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.loan_table_view.setStyleSheet(
            f"QTableView{{background:{cp['C_DARKEST_BG']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:4px;}}"
            f"QHeaderView::section{{background:{cp['C_DARKER_BG']};color:{cp['C_CYAN']};"
            f"padding:4px;border:1px solid {cp['C_BORDER_333']};font-weight:bold;}}")
        self.loan_table_model = LoanTableModel()
        self.loan_table_view.setModel(self.loan_table_model)
        sl.addWidget(self.loan_table_view, 2)
        self.loan_stack.addWidget(sch)

        # Page 1: Solver results
        calc_pg = QWidget(); cpl = QVBoxLayout(calc_pg)
        self.loan_solver_display = QTextEdit()
        self.loan_solver_display.setReadOnly(True)
        self.loan_solver_display.setFont(QFont("JetBrains Mono", 14))
        self.loan_solver_display.setStyleSheet(
            f"background:{cp['C_BLACK']};border:1px solid {cp['C_BORDER_333']};"
            f"border-radius:8px;padding:20px;")
        cpl.addWidget(QLabel("SOLVER RESULTS"))
        cpl.addWidget(self.loan_solver_display)
        self.loan_stack.addWidget(calc_pg)

        content.addWidget(self.loan_stack, 1)
        main_vl.addLayout(content)
        return widget

    def switch_loan_mode(self, index: int):
        text = self.loan_mode_select.currentText()
        match text:
            case "Schedule Mode":
                self.loan_stack.setCurrentIndex(0)
                self.loan_calc_btn.setText("GENERATE AMORTISATION SCHEDULE")
                self.loan_target_row.setVisible(False)
            case "Variable Mode":
                self.loan_stack.setCurrentIndex(1)
                self.loan_calc_btn.setText("SOLVE MISSING VARIABLE")
                self.loan_target_row.setVisible(True)

    def toggle_loan_period_input(self):
        target = self.loan_target_var.currentText()
        match any(x in target for x in ["B_k", "I_k", "C_k"]):
            case True:  self.loan_period_k_row.setVisible(True)
            case False: self.loan_period_k_row.setVisible(False)

    def handle_loan_calculation(self):
        from Main_files.specialised_maths_tools.Loan import LoanEngine
        try:
            def _g(edit, default="0"):
                val = edit.text().strip()
                try:    return float(self.engine.evaluate(val or default))
                except: return 0.0

            L = _g(self.loan_amount_in)
            X = _g(self.loan_payment_in)
            i_in = _g(self.loan_rate_in)
            n_in = _g(self.loan_nper_in)
            p    = _g(self.loan_freq_in, "12")
            i_periodic = i_in / 100.0
            timing = self.loan_mode.currentText().lower()
            engine = LoanEngine(mode=timing)
            dp = self.loan_round.value()

            match self.loan_mode_select.currentText():
                case "Variable Mode":
                    target_full = self.loan_target_var.currentText()
                    solve_args  = {
                        "L": L if L > 0 else None,
                        "X": X if X > 0 else None,
                        "i": i_periodic if i_periodic > 0 else None,
                        "n": int(n_in) if n_in > 0 else None,
                    }
                    match self.loan_period_k_row.isVisible():
                        case True: solve_args["k"] = self.loan_period_k_in.value()

                    match target_full:
                        case t if "L (" in t:
                            solve_args["L"] = None
                        case t if "X (" in t:
                            solve_args["X"] = None
                        case t if "i (" in t:
                            solve_args["i"] = None
                        case t if "n (" in t:
                            solve_args["n"] = None
                        case _: pass

                    res = engine.solve(**solve_args)
                    self.loan_solver_display.clear()
                    self.loan_solver_display.append(
                        f"<h2 style='color:{cp['C_CYAN']};'>SOLUTION FOUND</h2>")
                    self.loan_solver_display.append(_section_divider_html())

                    friendly = {
                        "L": "Principal (L)", "X": "Payment (X)",
                        "i": "Periodic Interest (i)", "n": "Periods (n)",
                        "B_k": f"Balance at Period {solve_args.get('k','?')}",
                        "I_k": f"Interest at Period {solve_args.get('k','?')}",
                        "C_k": f"Capital at Period {solve_args.get('k','?')}",
                        "I_total": "Total Interest Paid",
                    }
                    for key, val in res.items():
                        match key in friendly:
                            case False: continue
                        match key:
                            case "i":
                                dv = (f"{val*100:,.{dp+2}f}% (Periodic)  │  "
                                      f"{val*100*p:,.{dp+2}f}% (Annual)")
                            case "n":
                                dv = f"{int(val)} periods"
                            case _:
                                dv = f"R {val:,.{dp}f}"
                        self.loan_solver_display.append(
                            _result_html(friendly[key], dv))

                case "Schedule Mode":
                    solve_args = {"L": L, "X": X, "i": i_periodic, "n": n_in}
                    missing    = [k for k, v in solve_args.items() if v <= 0]
                    match len(missing):
                        case 1:
                            solve_args[missing[0]] = None
                            solved = engine.solve(**solve_args)
                            L = solved["L"]; X = solved["X"]
                            i_periodic = solved["i"]; n = int(solved["n"])
                        case 0:
                            n = int(n_in)
                        case _:
                            raise ValueError(f"Too many unknowns: {missing}")

                    data = engine.amortization_table(L, X, i_periodic, n)
                    self.loan_table_model.update_data(data)

                    tot_interest = sum(r["Interest"] for r in data)
                    tot_paid     = sum(r["Payment"]  for r in data)
                    self.lbl_total_interest.setText(f"R {tot_interest:,.{dp}f}")
                    self.lbl_total_paid.setText(f"R {tot_paid:,.{dp}f}")

                    try:
                        sd_str = self.loan_start_date_in.text().strip()
                        match bool(sd_str):
                            case True:
                                y, mo, d = map(int, sd_str.split("-"))
                                dt = datetime.date(y, mo, d)
                                payoff = dt + datetime.timedelta(
                                    days=int(n * (365.25 / p)))
                                self.lbl_payoff_date.setText(
                                    payoff.strftime("%Y-%m-%d"))
                    except Exception:
                        self.lbl_payoff_date.setText("N/A")

                    periods   = [r.get("Period", i) for i, r in enumerate(data, 1)]
                    balances  = [r["Closing_Balance"] for r in data]
                    capitals  = [r["Capital"]  for r in data]
                    interests = [r["Interest"] for r in data]

                    self.balance_curve.setData(periods, balances)

                    self.payment_plot.clear()
                    step = max(1, len(periods) // 100)
                    ps = periods[::step]; cs = capitals[::step]; ist = interests[::step]
                    self.payment_plot.addItem(
                        pg.BarGraphItem(x=ps, height=cs, width=0.6 * step,
                                        brush=pg.mkBrush(cp["C_EMERALD"]),
                                        name="Principal"))
                    self.payment_plot.addItem(
                        pg.BarGraphItem(x=ps, height=ist, y0=cs, width=0.6 * step,
                                        brush=pg.mkBrush(cp["C_CRIMSON"]),
                                        name="Interest"))

        except Exception as e:
            QMessageBox.critical(self, "Loan Engine Error",
                                 f"Calculation failed: {e}")
            traceback.print_exc()

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 10 - Stochastic Sheet Engine (lazy-built)
    # ═════════════════════════════════════════════════════════════════════════

    def init_sheet_tab(self) -> QWidget:
        from Main_files.utilities.sheet_engine import SheetGraph

        self.sheet_graph = SheetGraph()
        self.sheet_model = SheetTableModel(self.sheet_graph, rows=100, cols=26)
        self._sheet_hud_prev: dict[str, str] = {}

        widget = QWidget()
        outer = QVBoxLayout(widget)
        outer.setSpacing(6)

        # ── Row 1: Formula Bar + Dual Rounding Controls ───────────────────────
        fbar = QHBoxLayout()
        fbar.setSpacing(6)

        self.sheet_addr_lbl = QLabel("A1")
        self.sheet_addr_lbl.setFixedWidth(48)
        self.sheet_addr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sheet_addr_lbl.setStyleSheet(
            f"background:{cp['C_BG_2B2B2B']};color:{cp['C_CYAN']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:4px;"
            f"font-family:{fs['monospace']};font-weight:bold;padding:4px;"
        )
        fbar.addWidget(self.sheet_addr_lbl)

        self.sheet_formula_bar = QLineEdit()
        self.sheet_formula_bar.setFont(QFont("Fira Code", 11))
        self.sheet_formula_bar.setPlaceholderText(
            "Value, =Formula (e.g. =A1*[1+B1]^C1, =TVAR(D1,0.95)), or ~Dist (e.g. ~Poi(4), ~N(100,15), ~GMM(...))"
        )
        self.sheet_formula_bar.returnPressed.connect(self._commit_sheet_formula_bar)
        fbar.addWidget(self.sheet_formula_bar, 1)

        fbar.addWidget(QLabel("Vis d.p.:"))
        self.sheet_vis_dp = QSpinBox()
        self.sheet_vis_dp.setRange(-1, 12)
        self.sheet_vis_dp.setSpecialValueText("Full")
        self.sheet_vis_dp.setValue(4)
        self.sheet_vis_dp.setFixedWidth(68)
        self.sheet_vis_dp.valueChanged.connect(self._on_sheet_rounding_changed)
        fbar.addWidget(self.sheet_vis_dp)

        fbar.addWidget(QLabel("Core d.p.:"))
        self.sheet_core_dp = QSpinBox()
        self.sheet_core_dp.setRange(-1, 12)
        self.sheet_core_dp.setSpecialValueText("Off")
        self.sheet_core_dp.setValue(-1)
        self.sheet_core_dp.setFixedWidth(68)
        self.sheet_core_dp.valueChanged.connect(self._on_sheet_rounding_changed)
        fbar.addWidget(self.sheet_core_dp)

        outer.addLayout(fbar)

        # ── Row 2: Mode Toggles (DAG, Heatmap, Phantom Shock, Dead Wood, HUD) ─
        modes = QHBoxLayout()
        modes.setSpacing(6)

        _TGL = (
            f"QPushButton{{background:{cp['C_BG_1A1A1A']};color:{cp['C_WHITE']};"
            f"border:1px solid {cp['C_BORDER_333']};border-radius:5px;"
            f"padding:5px 10px;font-size:11px;text-transform:none;}}"
            f"QPushButton:checked{{background:{cp['C_BG_2B2B2B']};color:{cp['C_CYAN']};"
            f"border:1px solid {cp['C_CYAN']};}}"
        )

        def _toggle_btn(label: str, slot) -> QPushButton:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setStyleSheet(_TGL)
            b.toggled.connect(slot)
            modes.addWidget(b)
            return b

        self.btn_sheet_dag = _toggle_btn("☍ DAG X-Ray", self._toggle_sheet_dag)
        self.btn_sheet_heat = _toggle_btn("🌡 Sensitivity Heatmap", self._toggle_sheet_heatmap)
        self.btn_sheet_shock = _toggle_btn("⚡ Phantom Shock", self._toggle_sheet_shock)
        self.btn_sheet_dead = _toggle_btn("🪵 Dead Wood", self._toggle_sheet_dead_wood)

        self.btn_sheet_reset_shock = QPushButton("Reset Shock")
        self.btn_sheet_reset_shock.setObjectName("Destructive")
        self.btn_sheet_reset_shock.setVisible(False)
        self.btn_sheet_reset_shock.setFixedHeight(28)
        self.btn_sheet_reset_shock.clicked.connect(self._reset_sheet_shock)
        modes.addWidget(self.btn_sheet_reset_shock)

        modes.addStretch()

        pin_btn = QPushButton("📌 Pin / Unpin HUD")
        pin_btn.setStyleSheet(_TGL)
        pin_btn.clicked.connect(self._toggle_pin_selected_hud)
        modes.addWidget(pin_btn)

        outer.addLayout(modes)

        # ── Row 3: Grid + Right HUD/Inspector Drawer ──────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.sheet_view = SheetTableView()
        self.sheet_view.setModel(self.sheet_model)
        self.sheet_view.setAlternatingRowColors(True)
        self.sheet_view.horizontalHeader().setDefaultSectionSize(115)
        self.sheet_view.verticalHeader().setDefaultSectionSize(26)
        self.sheet_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.sheet_view.customContextMenuRequested.connect(self._show_sheet_context_menu)
        self.sheet_view.selectionModel().currentChanged.connect(self._on_sheet_cell_selected)
        self.sheet_model.sheet_changed.connect(self._refresh_sheet_sidebar)
        splitter.addWidget(self.sheet_view)

        # Right sidebar: Selected Cell Inspector + Floating HUD Watch Cards
        side = QFrame()
        side.setMinimumWidth(230)
        side.setMaximumWidth(300)
        side.setStyleSheet(
            f"QFrame{{background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};"
            f"border-radius:6px;padding:6px;}}"
        )
        sl = QVBoxLayout(side)
        sl.setSpacing(6)

        insp_hdr = QLabel("CELL INSPECTOR")
        insp_hdr.setStyleSheet(
            f"color:{cp['C_CYAN']};font-weight:bold;font-size:11px;border:none;"
        )
        sl.addWidget(insp_hdr)

        self.sheet_inspector = QTextEdit()
        self.sheet_inspector.setReadOnly(True)
        self.sheet_inspector.setMaximumHeight(180)
        self.sheet_inspector.setFont(QFont("JetBrains Mono", 9))
        sl.addWidget(self.sheet_inspector)

        sl.addWidget(_make_divider())

        hud_hdr = QLabel("HUD WATCH CARDS")
        hud_hdr.setStyleSheet(
            f"color:{cp['C_EMERALD']};font-weight:bold;font-size:11px;border:none;"
        )
        sl.addWidget(hud_hdr)

        hud_scroll = QScrollArea()
        hud_scroll.setWidgetResizable(True)
        hud_scroll.setStyleSheet("border:none;background:transparent;")
        self.sheet_hud_container = QWidget()
        self.sheet_hud_layout = QVBoxLayout(self.sheet_hud_container)
        self.sheet_hud_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.sheet_hud_layout.setContentsMargins(0, 0, 0, 0)
        self.sheet_hud_layout.setSpacing(6)
        hud_scroll.setWidget(self.sheet_hud_container)
        sl.addWidget(hud_scroll, 1)

        splitter.addWidget(side)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([820, 250])
        outer.addWidget(splitter, 1)

        # Select A1 initially
        self.sheet_view.setCurrentIndex(self.sheet_model.index(0, 0))
        self._refresh_sheet_sidebar()
        return widget

    def _current_sheet_addr(self) -> str:
        idx = self.sheet_view.currentIndex()
        if not idx.isValid():
            return "A1"
        return self.sheet_model.addr_from_rc(idx.row(), idx.column())

    def _on_sheet_cell_selected(self, current, previous=None):
        if not current.isValid():
            return
        addr = self.sheet_model.addr_from_rc(current.row(), current.column())
        self.sheet_addr_lbl.setText(addr)

        node = self.sheet_graph.cells.get(addr)
        if self.sheet_model.shock_active and addr in self.sheet_model.shock_map:
            self.sheet_formula_bar.setText(str(self.sheet_model.shock_map[addr]))
        else:
            self.sheet_formula_bar.setText(node.raw_input if node else "")

        # Sync rounding spinboxes without triggering re-eval
        self.sheet_vis_dp.blockSignals(True)
        self.sheet_core_dp.blockSignals(True)
        vis = 4 if node is None else (-1 if node.visual_dp is None else node.visual_dp)
        core = -1 if (node is None or node.core_dp is None) else node.core_dp
        self.sheet_vis_dp.setValue(vis)
        self.sheet_core_dp.setValue(core)
        self.sheet_vis_dp.blockSignals(False)
        self.sheet_core_dp.blockSignals(False)

        self.sheet_view.set_dag_state(self.btn_sheet_dag.isChecked(), addr)
        if self.sheet_model.heatmap_active:
            self.sheet_model.update_heatmap_for(addr)
        self._refresh_sheet_sidebar()

    def _commit_sheet_formula_bar(self):
        idx = self.sheet_view.currentIndex()
        if not idx.isValid():
            idx = self.sheet_model.index(0, 0)
        self.sheet_model.setData(idx, self.sheet_formula_bar.text(), Qt.ItemDataRole.EditRole)
        self.sheet_view.viewport().update()

    def _on_sheet_rounding_changed(self):
        addr = self._current_sheet_addr()
        node = self.sheet_graph.get_or_create(addr)
        v_dp = self.sheet_vis_dp.value()
        c_dp = self.sheet_core_dp.value()
        node.visual_dp = None if v_dp < 0 else v_dp
        node.core_dp = None if c_dp < 0 else c_dp
        self.sheet_graph._propagate_downstream(addr)
        self.sheet_model.refresh_all()

    def _toggle_sheet_dag(self, checked: bool):
        self.sheet_view.set_dag_state(checked, self._current_sheet_addr())

    def _toggle_sheet_heatmap(self, checked: bool):
        self.sheet_model.heatmap_active = checked
        self.sheet_model.update_heatmap_for(self._current_sheet_addr() if checked else None)

    def _toggle_sheet_shock(self, checked: bool):
        self.sheet_model.shock_active = checked
        self.btn_sheet_reset_shock.setVisible(checked)
        if not checked:
            self.sheet_model.shock_map.clear()
            self.sheet_model.shock_deltas.clear()
        self.sheet_model.refresh_all()

    def _reset_sheet_shock(self):
        self.sheet_model.shock_map.clear()
        self.sheet_model.shock_deltas.clear()
        self.sheet_model.refresh_all()

    def _toggle_sheet_dead_wood(self, checked: bool):
        self.sheet_model.dead_wood_active = checked
        self.sheet_model.dead_wood_set = (
            set(self.sheet_graph.find_dead_wood()) if checked else set()
        )
        self.sheet_model.refresh_all()

    def _toggle_pin_selected_hud(self):
        addr = self._current_sheet_addr()
        node = self.sheet_graph.get_or_create(addr)
        node.pinned_hud = not node.pinned_hud
        if self.sheet_model.dead_wood_active:
            self.sheet_model.dead_wood_set = set(self.sheet_graph.find_dead_wood())
        self.sheet_model.refresh_all()

    def _show_sheet_context_menu(self, pos):
        idx = self.sheet_view.indexAt(pos)
        if not idx.isValid():
            return
        self.sheet_view.setCurrentIndex(idx)
        menu = QMenu(self)
        act_pin = menu.addAction("📌 Toggle Pin to HUD")
        act_clr = menu.addAction("✖ Clear Cell")
        chosen = menu.exec(self.sheet_view.viewport().mapToGlobal(pos))
        match chosen:
            case a if a == act_pin:
                self._toggle_pin_selected_hud()
            case a if a == act_clr:
                self.sheet_model.setData(idx, "", Qt.ItemDataRole.EditRole)
            case _:
                pass

    def _refresh_sheet_sidebar(self):
        from Main_files.utilities.sheet_engine import StochasticDist

        # 1. Refresh Selected Cell Inspector
        addr = self._current_sheet_addr()
        node = self.sheet_graph.cells.get(addr)
        if node is None or not node.raw_input:
            self.sheet_inspector.setHtml(
                f"<span style='color:{cp['C_SLATE']};'>Cell <b>{addr}</b> is empty.</span>"
            )
        else:
            parts = [
                f"<b style='color:{cp['C_CYAN']};'>{addr}</b> &nbsp; "
                f"<span style='color:{cp['C_YELLOW']};'>{node.raw_input}</span><br>"
                f"<span style='color:{cp['C_SLATE']};'>Val:</span> "
                f"<b>{node.display_text()}</b><br>"
                f"<span style='color:{cp['C_SLATE']};'>Up:</span> "
                f"{', '.join(sorted(node.upstream)) or '—'}<br>"
                f"<span style='color:{cp['C_SLATE']};'>Down:</span> "
                f"{', '.join(sorted(node.downstream)) or '—'}"
            ]
            if isinstance(node.cached_value, StochasticDist):
                d = node.cached_value
                parts.append(
                    f"<br><span style='color:{cp['C_EMERALD']};'>"
                    f"E[X]={d.mean:,.4f} | SD={d.std:,.4f}</span>"
                )
                try:
                    parts.append(
                        f"<br><span style='color:{cp['C_SLATE']};'>"
                        f"VaR95={d.quantile(0.95):,.4f} | TVaR95={d.tvar(0.95):,.4f}</span>"
                    )
                except Exception:
                    pass
            self.sheet_inspector.setHtml("".join(parts))

        # 2. Rebuild HUD Watch Cards
        while self.sheet_hud_layout.count():
            item = self.sheet_hud_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        pinned = sorted(
            (a, n) for a, n in self.sheet_graph.cells.items() if n.pinned_hud
        )
        if not pinned:
            lbl = QLabel("Right-click any cell or click 'Pin / Unpin HUD' to track it here.")
            lbl.setWordWrap(True)
            lbl.setStyleSheet(f"color:{cp['C_SLATE']};font-size:10px;border:none;")
            self.sheet_hud_layout.addWidget(lbl)
            return

        for p_addr, p_node in pinned:
            cur_disp = p_node.display_text() or "—"
            prev_disp = self._sheet_hud_prev.get(p_addr)
            changed_tag = (
                f"  <span style='color:{cp['C_YELLOW']};'>(prev: {prev_disp})</span>"
                if (prev_disp is not None and prev_disp != cur_disp)
                else ""
            )
            self._sheet_hud_prev[p_addr] = cur_disp

            card = QFrame()
            card.setStyleSheet(
                f"QFrame{{background:{cp['C_BG_1A1A1A']};border:1px solid {cp['C_BORDER_333']};"
                f"border-left:3px solid {cp['C_EMERALD']};border-radius:5px;padding:6px;}}"
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(4, 2, 4, 2)
            cl.setSpacing(2)
            hdr = QLabel(
                f"<b style='color:{cp['C_CYAN']};'>{p_addr}</b> "
                f"<span style='color:{cp['C_SLATE']};font-size:9px;'>{p_node.raw_input[:24]}</span>"
            )
            hdr.setStyleSheet("border:none;")
            val = QLabel(
                f"<b style='color:{cp['C_WHITE']};font-size:13px;'>{cur_disp}</b>{changed_tag}"
            )
            val.setStyleSheet("border:none;")
            cl.addWidget(hdr)
            cl.addWidget(val)
            self.sheet_hud_layout.addWidget(card)

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 11 - Admin
    # ═════════════════════════════════════════════════════════════════════════

    def init_admin_tab(self) -> QWidget:
        widget = QWidget()
        self.admin_layout = QVBoxLayout(widget)

        self.admin_login_container = QWidget()
        ll = QVBoxLayout(self.admin_login_container)
        ll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ll.addWidget(QLabel("ADMIN ACCESS REQUIRED"))
        self.admin_pass = QLineEdit()
        self.admin_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.admin_pass.setPlaceholderText("Password")
        self.admin_pass.returnPressed.connect(self.check_admin_pass)
        ll.addWidget(self.admin_pass)
        btn = QPushButton("Login"); btn.clicked.connect(self.check_admin_pass)
        ll.addWidget(btn)
        self.admin_layout.addWidget(self.admin_login_container)

        self.admin_panel = QWidget()
        self.admin_panel.setVisible(False)
        pl = QHBoxLayout(self.admin_panel)

        fs_side = QVBoxLayout()
        fs_side.addWidget(QLabel("Internal Files:"))
        self.file_list = QListWidget()
        self.file_list.addItems(
            [f for f in os.listdir() if f.endswith(".py")])
        self.file_list.itemClicked.connect(self.view_internal_file)
        fs_side.addWidget(self.file_list)
        pl.addLayout(fs_side, 1)

        cs_side = QVBoxLayout()
        self.admin_viewer = QTextEdit()
        self.admin_viewer.setReadOnly(True)
        self.admin_viewer.setFont(QFont("Consolas", 10))
        cs_side.addWidget(self.admin_viewer, 3)
        self.admin_terminal_input = QLineEdit()
        self.admin_terminal_input.setPlaceholderText(
            "Terminal command / Python exec…")
        self.admin_terminal_input.returnPressed.connect(
            self.run_admin_command)
        cs_side.addWidget(self.admin_terminal_input, 1)
        pl.addLayout(cs_side, 3)

        self.admin_layout.addWidget(self.admin_panel)
        return widget

    def check_admin_pass(self):
        match self.admin_pass.text():
            case "idk":
                self.admin_login_container.setVisible(False)
                self.admin_panel.setVisible(True)
            case _:
                self.admin_pass.clear()

    def view_internal_file(self, item):
        try:
            with open(item.text(), "r") as f:
                self.admin_viewer.setText(f.read())
        except Exception as e:
            self.admin_viewer.setText(f"Error: {e}")

    def run_admin_command(self):
        cmd = self.admin_terminal_input.text()
        self.admin_terminal_input.clear()
        self.admin_viewer.append(f">>> {cmd}")
        locs = {"engine": self.engine, "db": self.db, "self": self}
        try:
            exec(f"res = {cmd}", globals(), locs)
            match "res" in locs:
                case True: self.admin_viewer.append(str(locs["res"]))
        except Exception:
            try:
                import subprocess
                res = subprocess.check_output(
                    cmd, shell=True, stderr=subprocess.STDOUT)
                self.admin_viewer.append(res.decode())
            except Exception as e2:
                self.admin_viewer.append(f"Error: {e2}")

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 12 - Settings
    # ═════════════════════════════════════════════════════════════════════════

    def init_settings_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        def _group(obj_name, bg=cp["C_BG_1A1A1A"]) -> tuple[QFrame, QVBoxLayout]:
            f = QFrame(); f.setObjectName(obj_name)
            f.setStyleSheet(
                f"QFrame#{obj_name}{{background:{bg};border-radius:4px;padding:10px;}}")
            l = QVBoxLayout(f)
            return f, l

        # Quote group
        qg, ql = _group("QuoteGroup")
        ql.addWidget(QLabel("QUOTE"))
        self.quote_startup_toggle = QComboBox()
        self.quote_startup_toggle.addItems(
            ["Show Quote on Startup: True","Show Quote on Startup: False"])
        state = self.db.get_setting("show_quote","True")
        self.quote_startup_toggle.setCurrentIndex(
            0 if state == "True" else 1)
        self.quote_startup_toggle.currentIndexChanged.connect(self.save_settings)
        ql.addWidget(self.quote_startup_toggle)

        ql.addWidget(QLabel("Permission Level:"))
        self.quote_level = QComboBox()
        self.quote_level.addItems(["Default","Allow All","Custom"])
        self.quote_level.setCurrentText(
            self.db.get_setting("quote_level","Default"))
        self.quote_level.currentIndexChanged.connect(self.save_settings)
        self.quote_level.currentIndexChanged.connect(self.refresh_quote_list)
        ql.addWidget(self.quote_level)

        ql.addWidget(QLabel("Manage Quotes:"))
        self.quote_list = QListWidget()
        self.quote_list.setStyleSheet(
            f"background:{cp['C_DARKER_BG']};border:1px solid {cp['C_BORDER_333']};")
        self.quote_list.setFixedHeight(120)
        ql.addWidget(self.quote_list)

        qh = QHBoxLayout()
        self.new_quote_input = QLineEdit()
        self.new_quote_input.setPlaceholderText("Enter custom quote…")
        add_q = QPushButton("Add"); add_q.setFixedWidth(60)
        add_q.setStyleSheet(
            cb["yellow"]["shaded"]["normal"] + f" color:{cp['C_BLACK']};")
        add_q.clicked.connect(self.add_custom_quote)
        rem_q = QPushButton("Remove Selected")
        rem_q.setObjectName("Destructive")
        rem_q.clicked.connect(self.remove_selected_quote)
        qh.addWidget(self.new_quote_input)
        qh.addWidget(add_q); qh.addWidget(rem_q)
        ql.addLayout(qh)
        layout.addWidget(qg)

        # Appearance group
        ag, al = _group("AppearanceGroup")
        al.addWidget(QLabel("✨ APPEARANCE"))
        self.theme_toggle = QComboBox()
        for key, data in themes.items():
            self.theme_toggle.addItem(data["name"], key)
        active_key = self.db.get_setting("active_theme","Argentum_Terminal_Dark")
        idx = self.theme_toggle.findData(active_key)
        match idx >= 0:
            case True: self.theme_toggle.setCurrentIndex(idx)
        self.theme_toggle.currentIndexChanged.connect(self.save_settings)
        al.addWidget(self.theme_toggle)

        save_layout_btn = QPushButton("Save Current Tab as Default")
        save_layout_btn.clicked.connect(self.save_default_layout)
        al.addWidget(save_layout_btn)
        layout.addWidget(ag)

        layout.addStretch()
        self.refresh_quote_list()
        return widget

    def refresh_quote_list(self):
        self.quote_list.clear()
        for q in self.db.get_quotes():
            self.quote_list.addItem(q)

    def remove_selected_quote(self):
        item = self.quote_list.currentItem()
        match item:
            case None: pass
            case _:
                self.db.delete_quote(item.text())
                self.refresh_quote_list()

    def add_custom_quote(self):
        text = self.new_quote_input.text().strip()
        match bool(text):
            case True:
                self.db.add_quote(text)
                self.new_quote_input.clear()
                self.refresh_quote_list()

    def save_settings(self):
        show_q = "True" if self.quote_startup_toggle.currentIndex() == 0 else "False"
        self.db.set_setting("show_quote", show_q)
        self.db.set_setting("quote_level", self.quote_level.currentText())
        theme_key = self.theme_toggle.currentData()
        match theme_key:
            case None: pass
            case _:
                self.db.set_setting("active_theme", theme_key)
                self.apply_styles()

    def save_default_layout(self):
        idx = self.tabs.currentIndex()
        self.db.set_setting("default_tab_index", str(idx))
        QMessageBox.information(
            self, "Settings Saved",
            f"Default tab set to: {self.tabs.tabText(idx)}")

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 13 - Aesthetics  (always rebuilt on visit)
    # ═════════════════════════════════════════════════════════════════════════

    def init_aesthetics_tab(self) -> QWidget:
        widget = QWidget()
        ml     = QVBoxLayout(widget)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none;background:transparent;")
        cont   = QWidget()
        cl     = QVBoxLayout(cont)
        cl.setSpacing(20); cl.setContentsMargins(10, 10, 10, 10)

        def _grp(title, colour) -> tuple[QGroupBox, QGridLayout | QVBoxLayout, bool]:
            g = QGroupBox(title)
            g.setStyleSheet(
                f"QGroupBox{{color:{colour};font-weight:bold;"
                f"border:1px solid {cp['C_BORDER_333']};margin-top:15px;padding-top:10px;}}"
                f"QGroupBox::title{{subcontrol-origin:margin;left:10px;padding:0 3px;}}")
            return g

        # 1. Colour swatches
        pg = _grp("Core Colour Palette", cp["C_CYAN"])
        pl = QGridLayout(pg)
        pl.setContentsMargins(10, 25, 10, 10); pl.setSpacing(10)
        for (r, c), (name, hex_val) in zip(
                ((i // 4, i % 4) for i in range(len(cp))), cp.items()):
            sw = QHBoxLayout()
            box = QFrame(); box.setFixedSize(30, 30)
            box.setStyleSheet(
                f"background:{hex_val};border:1px solid {cp['C_BORDER_333']};"
                f"border-radius:4px;")
            lbl = QLabel(f"<b>{name}</b><br>{hex_val}")
            lbl.setStyleSheet("font-size:10px;color:white;")
            sw.addWidget(box); sw.addWidget(lbl)
            pl.addLayout(sw, r, c)
        cl.addWidget(pg)

        # 2. Button gallery
        bg = _grp("Button Style Gallery", cp["C_YELLOW"])
        bl = QGridLayout(bg)
        bl.setContentsMargins(10, 25, 10, 10); bl.setSpacing(15)
        bl.addWidget(QLabel("<b>Standard:</b>"), 0, 0)
        std_btn = QPushButton("Standard Action")
        std_btn.setMinimumHeight(40)
        bl.addWidget(std_btn, 0, 1)
        for row, (name, design) in enumerate(cb.items(), 1):
            bl.addWidget(QLabel(f"<b>{name.capitalize()}:</b>"), row, 0)
            tb = QPushButton(f"{name.capitalize()} Style")
            tb.setMinimumHeight(40)
            tc = cp["C_BLACK"] if name in ["yellow","cyan","emerald"] else cp["C_WHITE"]
            tb.setStyleSheet(
                f"QPushButton{{{design['shaded']['normal']} color:{tc};border-radius:8px;}}"
                f"QPushButton:hover{{{design['shaded']['hover']}}}"
                f"QPushButton:pressed{{{design['shaded']['pressed']}}}")
            bl.addWidget(tb, row, 1)
        cl.addWidget(bg)

        # 3. Typography
        tg = _grp("Typography", cp["C_PURPLE"])
        tl = QVBoxLayout(tg)
        tl.setContentsMargins(15, 25, 15, 15); tl.setSpacing(10)
        for name, font_str in fs.items():
            hdr = QLabel(name.upper())
            hdr.setStyleSheet(
                f"color:{cp['C_SLATE']};font-size:10px;font-weight:bold;margin-top:5px;")
            sample = QLabel("The quick brown fox jumps over the lazy dog.")
            sample.setStyleSheet(f"font-family:{font_str};font-size:16px;")
            tl.addWidget(hdr); tl.addWidget(sample)
        cl.addWidget(tg)

        cl.addStretch()
        scroll.setWidget(cont)
        ml.addWidget(scroll)
        return widget

    # ═════════════════════════════════════════════════════════════════════════
    # ═════════════════════════════════════════════════════════════════════════
    # TAB 13 - Formulas
    # ═════════════════════════════════════════════════════════════════════════

    def init_formulas_tab(self) -> QWidget:
        from PyQt6.QtWidgets import QSplitter
        widget = QWidget()
        outer  = QVBoxLayout(widget)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        top = QHBoxLayout()
        top.setContentsMargins(10, 6, 10, 6)
        hdr_lbl = QLabel("📖  Financial Formulas Reference")
        hdr_lbl.setStyleSheet(f"font-size:13px;font-weight:bold;color:{cp['C_CYAN']};")
        top.addWidget(hdr_lbl)
        top.addStretch()
        top.addWidget(QLabel("Notation:"))
        self.formula_notation = QComboBox()
        self.formula_notation.addItems([
            "Layman  (FV, PV, g, fₚ, fᵍ)",
            "Actuarial  (A(t), a̅₏, d, δ)",
        ])
        self.formula_notation.setFixedWidth(240)
        self.formula_notation.currentIndexChanged.connect(self._on_formula_notation_changed)
        top.addWidget(self.formula_notation)
        outer.addLayout(top)
        outer.addWidget(_make_divider())
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.formula_list = QListWidget()
        self.formula_list.setMaximumWidth(240)
        self.formula_list.setMinimumWidth(180)
        self.formula_list.setStyleSheet(
            f"QListWidget{{background:{cp['C_DARKER_BG']};border:none;"
            f"border-right:1px solid {cp['C_BORDER_333']};outline:none;}}"
            f"QListWidget::item{{padding:6px 14px;color:{cp['C_WHITE']};border:none;}}"
            f"QListWidget::item:selected{{background:{cp['C_BORDER_333']};color:{cp['C_CYAN']};}}"
            f"QListWidget::item:hover:!selected{{background:{cp['C_BG_1A1A1A']};}}"
        )
        self._formula_data_map: dict = {}
        for _cat in _FORMULA_CATALOG:
            _hi = QListWidgetItem(f"  {_cat['icon']}  {_cat['category'].upper()}")
            _hi.setFlags(Qt.ItemFlag.NoItemFlags)
            _hi.setForeground(QColor(cp['C_SLATE']))
            _hf = QFont(); _hf.setPointSize(8); _hf.setBold(True)
            _hi.setFont(_hf)
            _hi.setBackground(QColor(cp['C_BG_1A1A1A']))
            self.formula_list.addItem(_hi)
            for _fi in _cat['items']:
                _li = QListWidgetItem(f"    {_fi['name']}")
                _li.setData(Qt.ItemDataRole.UserRole, _fi['id'])
                self.formula_list.addItem(_li)
                self._formula_data_map[_fi['id']] = _fi
        self.formula_list.currentItemChanged.connect(self._on_formula_selected)
        splitter.addWidget(self.formula_list)
        self.formula_view = QWebEngineView()
        self.formula_view.setHtml(_formula_welcome_html(cp))
        splitter.addWidget(self.formula_view)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([215, 785])
        outer.addWidget(splitter, 1)
        return widget

    def _on_formula_selected(self, current, previous=None):
        if current is None:
            return
        fid = current.data(Qt.ItemDataRole.UserRole)
        if not fid:
            return
        item = self._formula_data_map.get(fid)
        if not item:
            return
        notation = 'layman' if self.formula_notation.currentIndex() == 0 else 'actuarial'
        self.formula_view.setHtml(_build_formula_html(item, notation, cp))

    def _on_formula_notation_changed(self):
        current = self.formula_list.currentItem()
        if current:
            self._on_formula_selected(current)

    def _insert_into_calc(self, text: str, backstep: int = 0):
        """Insert operator/template at cursor—or wrap selected text cleanly."""
        inp = self.calc_input
        if inp.hasSelectedText() and backstep > 0:
            sel = inp.selectedText()
            start = inp.selectionStart()
            cur = inp.text()
            prefix = text[:-backstep]
            suffix = text[-backstep:]
            new_txt = cur[:start] + prefix + sel + suffix + cur[start + len(sel):]
            inp.setText(new_txt)
            inp.setCursorPosition(start + len(prefix) + len(sel) + len(suffix))
        else:
            pos = inp.cursorPosition()
            cur = inp.text()
            inp.setText(cur[:pos] + text + cur[pos:])
            inp.setCursorPosition(pos + len(text) - backstep)
        inp.setFocus()

    # ═════════════════════════════════════════════════════════════════════════
    # TAB 15 - Help
    # ═════════════════════════════════════════════════════════════════════════

    def init_help_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        text = QTextEdit()
        text.setReadOnly(True)
        text.setFont(QFont('Inter', 11))
        text.setStyleSheet(f"background:{cp['C_BLACK']};border:none;")
        text.setHtml(f"""
        <h2 style='color:{cp['C_CRIMSON']};'>Argentum - What This Software Actually Does</h2>
        <p style='color:{cp['C_SLATE']};'>
        Welcome to Argentum - a native calculation environment that assumes you know how algebra works. 
        It is built to be clean, dark, and highly uncompromised (me thinks). If you input a monthly installment 
        that's in the imaginary plane (like me), the engine will solve it without an error message (sometimes), 
        but the dev did it 1st :)
        </p>

        <h3 style='color:{cp['C_POLICE']};'>Workspace Controls & Shortcuts</h3>
        <ul>
          <li><b>[Enter]</b> - Executes the primary solver on your active view. No clicks required.</li>
          <li><b>[Esc]</b> - Wipes the input field cleanly. You're welcome Te-hee.</li>
          <li><b>[{shortcut_key}+Q]</b> - Immediate termination. Not for your life though ❤️.</li>
          <li><b>[{shortcut_key}+1–9]</b> - Hardware switches straight to your primary computation panels (Tab switch).</li>
          <li><b>[{shortcut_key}+L/F/H/A/S]</b> - Tab switch for other tabs past annuity tab.</li>
          <li><b>Scroll Wheel over Tab Bar</b> - Scroll over tabs, dropdown's, etc - yea I suck at descriptions.</li>
        </ul>

        <h3 style='color:{cp['C_POLICE']};'>The Quick Calc Engine</h3>
        <p>The input line is a symbolic sandbox powered by SymPy, RIP Quantlib (I don't miss it):</p>
        <ul>
          <li><b>Constants:</b> Full handling for <code>π</code> (Me when I lie, pi kinda works), <code>∞</code>, and <code>√</code> operations.</li>
          <li>Toggle output metrics between <b>Standard Decimal</b> representation and formal <b>LaTeX rendering</b> on demand.</li>
        </ul>

        <h3 style='color:{cp['C_POLICE']};'>FV / PV - Rate Rules</h3>
        <p>
        Input the raw <b>rate</b>, no percentage. The engine automatically handles the big stuff 
        based on your compounding picker.
        </p>

        <h3 style='color:{cp['C_POLICE']};'>Multi-Stream Equations of Value</h3>
        <p>
        This is where you stop using spreadsheets (That was a jab to Excel). Stack as many cashflow vectors as your valuation scenario requires. 
        Isolate an unknown parameter by leaving its entry line completely blank on exactly one component card. 
        The solver runs a continuous root-search (it's not actually roots - well...) to isolate equilibrium at t = 0 (or t = n).
        </p>
        <p>
        The <b>t-start</b> variable defines your timeline position. Setting it to 481 means your first entry connects 
        exactly at Month 481, allowing you to model complex accumulation and decumulation structures without splitting formulas.
        </p>

        <h3 style='color:{cp['C_POLICE']};'>Visualizations Deck</h3>
        <p>
        Provide your core parameter values, then click <b>▶ Execute Render</b>. The system intentionally avoids 
        auto-calculating graphs while you type, ensuring your layout doesn't stutter because of rendering processes.
        </p>

        <h3 style='color:{cp['C_POLICE']};'>Hardware Notice</h3>
        <p>This workspace is mapped to use <b>JetBrains Mono</b> or <b>Inter</b> font assets. 
        If your operating system lacks them, standard system font fallbacks will work, which looks considerably worse. 
        They cost nothing; install them (Te-hee).</p>
        """)
        layout.addWidget(text)
        return widget


# ─────────────────────────────────────────────────────────────────────────────
# Entry point  (with SplashScreen)
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # ══════════════════════════════════════════════════════════════════════════
    # STEP 1 - QApplication Setup (No Database Touched Yet)
    # ══════════════════════════════════════════════════════════════════════════
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("../Aesthetics/Argentum_app_icon.ico"))

    # ── Draw splash with hardcoded pure strings to avoid initialization leaks ──
    _W, _H = 480, 240
    splash_pix = QPixmap(_W, _H)
    splash_pix.fill(QColor("#000000"))  # Pure black background fallback
    _p = QPainter(splash_pix)

    # High-precision borders
    _p.setPen(QColor("#333333"))
    _p.drawRect(0, 0, _W - 1, _H - 1)

    # Core Terminal Header Accent
    _p.setPen(QColor("#00f0ff"))  # Cyan accent
    _p.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
    _p.drawText(splash_pix.rect().adjusted(0, -40, 0, 0),
                Qt.AlignmentFlag.AlignCenter, "Argentum")

    # Layout Subtext Descriptor
    _p.setPen(QColor("#708090"))  # Slate grey subtext
    _p.setFont(QFont("Segoe UI", 10))
    _p.drawText(splash_pix.rect().adjusted(0, 60, 0, 0),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                "It doesn't forgive, and it never forgets a decimal.")

    # Status Monitor
    _p.setPen(QColor("#555555"))  # Dimmed status
    _p.setFont(QFont("Segoe UI", 9))
    _p.drawText(splash_pix.rect().adjusted(0, 90, 0, 0),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                "Initialising…")
    _p.end()

    splash = QSplashScreen(splash_pix, Qt.WindowType.WindowStaysOnTopHint)
    splash.show()
    app.processEvents()  # Forces screen redraw instantly

    # ══════════════════════════════════════════════════════════════════════════
    # STEP 2 - Single-Instance Verification Guard
    # ══════════════════════════════════════════════════════════════════════════
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket

    _LOCK = "ArgentumSingleInstance_v1"
    _probe = QLocalSocket()
    _probe.connectToServer(_LOCK)
    if _probe.waitForConnected(300):
        _probe.disconnectFromServer()
        splash.close()
        sys.exit(0)

    _server = QLocalServer()
    _server.setSocketOptions(QLocalServer.SocketOption.WorldAccessOption)
    QLocalServer.removeServer(_LOCK)
    _server.listen(_LOCK)


    # ══════════════════════════════════════════════════════════════════════════
    # STEP 3 - Safe Database Boot & Core Object Generation Pipeline
    # ══════════════════════════════════════════════════════════════════════════
    def _splash_msg(msg: str):
        # Graceful color safety pattern fallbacks
        try:
            msg_color = QColor(cp["C_SLATE"])
        except NameError:
            msg_color = QColor("#708090")

        splash.showMessage(
            msg,
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            msg_color)
        app.processEvents()


    _splash_msg("Loading fonts…")
    QFontDatabase.addApplicationFont("fonts/Inter-Regular.ttf")
    QFontDatabase.addApplicationFont("fonts/JetBrainsMono-Regular.ttf")

    _splash_msg("Starting engine…")
    window = ArgentumGUI()

    _splash_msg("Ready.")
    window.show()
    splash.finish(window)

    app.aboutToQuit.connect(_server.close)
    sys.exit(app.exec())