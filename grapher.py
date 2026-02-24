"""
Professional Lab Graph Tool (GrapherV1.0)

Author: Muraleetharan Kugaram
Year: 2026

License: MIT License
Copyright (c) 2026 Muraleetharan Kugaram
"""
import sys
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QGraphicsScene, QGraphicsView,
    QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QLabel,
    QTableWidget, QTableWidgetItem, QFileDialog, QDockWidget,
    QComboBox, QColorDialog, QSpinBox, QCheckBox, QSlider,
    QTextEdit, QDialog, QDialogButtonBox, QMessageBox, QGroupBox
)
from PyQt5.QtGui import QPen, QColor, QPainter, QBrush, QImage, QFont, QLinearGradient
from PyQt5.QtCore import Qt
from PyQt5.QtPrintSupport import QPrinter
from scipy.interpolate import CubicSpline
from scipy import stats

# ---------- Graph Sheet Settings ----------
MM_TO_PX = 3.78
A4_WIDTH_MM = 180
A4_HEIGHT_MM = 250
WIDTH_PX = int(A4_WIDTH_MM * MM_TO_PX)
HEIGHT_PX = int(A4_HEIGHT_MM * MM_TO_PX)
SMALL_BOX_MM = 1
SMALL_BOX_PX = SMALL_BOX_MM * MM_TO_PX
BIG_BOX_COUNT = 10  # 1 cm boxes
UNIT_PER_CM = 1     # 1 data unit = 1 cm on graph

# Predefined colors for multiple graphs
GRAPH_COLORS = [
    QColor(255, 0, 0),      # Red
    QColor(0, 255, 0),      # Green
    QColor(0, 0, 255),      # Blue
    QColor(255, 165, 0),    # Orange
    QColor(128, 0, 128),    # Purple
    QColor(255, 192, 203),  # Pink
    QColor(165, 42, 42),    # Brown
    QColor(0, 128, 128),    # Teal
    QColor(128, 128, 0),    # Olive
]

class GraphData:
    """Store per-graph data."""
    def __init__(self, name="", color_idx=0):
        self.name = name
        self.points = []
        self.line_color = GRAPH_COLORS[color_idx % len(GRAPH_COLORS)]
        self.line_thickness = 2
        self.line_type = Qt.SolidLine
        self.line_fit_type = "Spline"  # Spline, Linear, Polynomial
        self.show_curve = True
        self.point_color = self.line_color  # Match point color to line color
        self.point_size = 6
        self.point_shape = "Circle"
        self.extend_line = 0  # Percentage to extend line (0 = no extension, 20 = 20% extension)
        self.show_equation = False  # Whether to show equation on graph

class DataExtractorDialog(QDialog):
    """Dialog for extracting multiple graphs from formatted text"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Extract Multiple Graphs")
        self.setModal(True)
        self.setMinimumSize(600, 400)
        
        layout = QVBoxLayout()
        
        # Instructions
        instructions = QLabel(
            "Paste your data in the format shown below.\n"
            "Each graph should start with a label like 'IF = 0.4A:' followed by data points.\n"
            "Points can be separated by commas or spaces."
        )
        instructions.setWordWrap(True)
        instructions.setStyleSheet("font-weight: bold; color: #2c3e50;")
        layout.addWidget(instructions)
        
        # Example
        example = QLabel(
            "Example:\n"
            "IF = 0.4A:\n"
            "5.5, 4.332\n"
            "8.1, 12.808\n"
            "\n"
            "IF = 0.5A:\n"
            "5.7, 3.764\n"
            "8.2, 12.508"
        )
        example.setStyleSheet("color: #7f8c8d; font-family: monospace; background-color: #f8f9fa; padding: 10px;")
        layout.addWidget(example)
        
        # Text edit for data
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Paste your multi-graph data here...")
        self.text_edit.setFont(QFont("Courier New", 10))
        layout.addWidget(self.text_edit)
        
        # Options
        options_group = QGroupBox("Import Options")
        options_layout = QVBoxLayout()
        
        self.auto_color_cb = QCheckBox("Auto-assign different colors to each graph")
        self.auto_color_cb.setChecked(True)
        options_layout.addWidget(self.auto_color_cb)
        
        self.clear_existing_cb = QCheckBox("Clear existing graphs before importing")
        self.clear_existing_cb.setChecked(True)
        options_layout.addWidget(self.clear_existing_cb)
        
        # Fit type options
        fit_layout = QHBoxLayout()
        fit_layout.addWidget(QLabel("Default fit type:"))
        self.fit_type_combo = QComboBox()
        self.fit_type_combo.addItems(["Spline", "Linear", "Polynomial (2nd degree)"])
        fit_layout.addWidget(self.fit_type_combo)
        options_layout.addLayout(fit_layout)
        
        options_group.setLayout(options_layout)
        layout.addWidget(options_group)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def extract_graphs(self):
        """Extract multiple graphs from the text"""
        text = self.text_edit.toPlainText()
        graphs_data = []
        
        lines = text.split('\n')
        current_graph = None
        current_points = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this is a graph header (contains '=' and ':')
            if '=' in line and ':' in line:
                # Save previous graph if exists
                if current_graph and current_points:
                    graphs_data.append({
                        'name': current_graph,
                        'points': current_points.copy()
                    })
                
                # Start new graph
                current_graph = line.replace(':', '').strip()
                current_points = []
            
            # Check if this is a data point
            elif current_graph is not None:
                # Replace commas with spaces and split
                line = line.replace(',', ' ')
                parts = line.split()
                
                if len(parts) >= 2:
                    try:
                        x = float(parts[0])
                        y = float(parts[1])
                        current_points.append((x, y))
                    except ValueError:
                        pass
        
        # Add the last graph
        if current_graph and current_points:
            graphs_data.append({
                'name': current_graph,
                'points': current_points.copy()
            })
        
        return graphs_data

class LabGraphApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Professional Lab Graph Tool - Multi-Graph Support")
        self.setGeometry(50, 50, WIDTH_PX + 480, HEIGHT_PX + 120)

        # All graphs
        self.graphs = []
        self.current_graph_index = 0

        # Axis-range (for scaling/labels)
        self.x_min, self.x_max = 0, 20
        self.y_min, self.y_max = 0, 30

        # Grid
        self.grid_small_color = QColor(220, 220, 220)
        self.grid_big_color = QColor(180, 180, 180)
        self.grid_thickness = 1
        self.show_grid = True

        # Margins (mm) for PDF export
        self.margin_top = 17
        self.margin_bottom = 30
        self.margin_left = 15
        self.margin_right = 15

        self.init_ui()
        self.add_new_graph()  # start with first graph

    # -------------------- UI --------------------
    def init_ui(self):
        # Scene & view
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(0, 0, WIDTH_PX, HEIGHT_PX)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.view.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.view.wheelEvent = self.zoom_event

        # Dock (controls)
        dock = QDockWidget("Controls", self)
        dock_widget = QWidget()
        dock.setWidget(dock_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)

        layout = QVBoxLayout()

        # Axis inputs
        axis_layout = QHBoxLayout()
        self.x_min_input = QLineEdit(str(self.x_min)); self.x_min_input.setFixedWidth(60)
        self.x_max_input = QLineEdit(str(self.x_max)); self.x_max_input.setFixedWidth(60)
        self.y_min_input = QLineEdit(str(self.y_min)); self.y_min_input.setFixedWidth(60)
        self.y_max_input = QLineEdit(str(self.y_max)); self.y_max_input.setFixedWidth(60)
        btn_axes = QPushButton("Update Axes")
        btn_axes.clicked.connect(self.update_axes)
        axis_layout.addWidget(QLabel("X min:")); axis_layout.addWidget(self.x_min_input)
        axis_layout.addWidget(QLabel("X max:")); axis_layout.addWidget(self.x_max_input)
        axis_layout.addWidget(QLabel("Y min:")); axis_layout.addWidget(self.y_min_input)
        axis_layout.addWidget(QLabel("Y max:")); axis_layout.addWidget(self.y_max_input)
        axis_layout.addWidget(btn_axes)
        layout.addLayout(axis_layout)

        # Grid toggle
        self.grid_checkbox = QCheckBox("Show Grid"); self.grid_checkbox.setChecked(True)
        self.grid_checkbox.stateChanged.connect(self.toggle_grid)
        layout.addWidget(self.grid_checkbox)

        # Multi-graph extraction
        multi_layout = QHBoxLayout()
        btn_extract = QPushButton("Extract Multiple Graphs"); btn_extract.clicked.connect(self.extract_multiple_graphs)
        btn_extract.setStyleSheet("background-color: #3498db; color: white; font-weight: bold;")
        multi_layout.addWidget(btn_extract)
        layout.addLayout(multi_layout)

        # Graph selector & new graph
        graph_layout = QHBoxLayout()
        self.graph_combo = QComboBox()
        self.graph_combo.currentIndexChanged.connect(self.switch_graph)
        btn_new_graph = QPushButton("New Graph"); btn_new_graph.clicked.connect(self.add_new_graph)
        graph_layout.addWidget(QLabel("Graph:")); graph_layout.addWidget(self.graph_combo)
        graph_layout.addWidget(btn_new_graph)
        layout.addLayout(graph_layout)

        # Add point inputs
        add_layout = QHBoxLayout()
        self.plot_x_input = QLineEdit(); self.plot_x_input.setFixedWidth(60)
        self.plot_y_input = QLineEdit(); self.plot_y_input.setFixedWidth(60)
        btn_add = QPushButton("Add Point"); btn_add.clicked.connect(self.add_point)
        add_layout.addWidget(QLabel("X:")); add_layout.addWidget(self.plot_x_input)
        add_layout.addWidget(QLabel("Y:")); add_layout.addWidget(self.plot_y_input)
        add_layout.addWidget(btn_add)
        layout.addLayout(add_layout)

        # Bulk data entry
        bulk_layout = QHBoxLayout()
        btn_bulk = QPushButton("Bulk Data Entry"); btn_bulk.clicked.connect(self.bulk_data_entry)
        btn_paste = QPushButton("Paste from Clipboard"); btn_paste.clicked.connect(self.paste_from_clipboard)
        bulk_layout.addWidget(btn_bulk)
        bulk_layout.addWidget(btn_paste)
        layout.addLayout(bulk_layout)

        # Remove point section
        remove_layout = QHBoxLayout()
        self.remove_row_input = QSpinBox()
        self.remove_row_input.setRange(1, 100)
        self.remove_row_input.setPrefix("Row ")
        btn_remove = QPushButton("Remove Point"); btn_remove.clicked.connect(self.remove_point)
        btn_remove_last = QPushButton("Remove Last"); btn_remove_last.clicked.connect(self.remove_last_point)
        btn_clear_all = QPushButton("Clear All"); btn_clear_all.clicked.connect(self.clear_all_points)
        remove_layout.addWidget(QLabel("Remove:"))
        remove_layout.addWidget(self.remove_row_input)
        remove_layout.addWidget(btn_remove)
        remove_layout.addWidget(btn_remove_last)
        remove_layout.addWidget(btn_clear_all)
        layout.addLayout(remove_layout)
        
        # Keyboard shortcut hint
        layout.addWidget(QLabel("Tip: Select row in table and press Delete key"))

        # Point customization
        point_custom = QHBoxLayout()
        self.point_color_btn = QPushButton("Point Color"); self.point_color_btn.clicked.connect(self.change_point_color)
        self.point_size_spin = QSpinBox(); self.point_size_spin.setRange(2, 40)
        self.point_size_spin.valueChanged.connect(self.change_point_size)
        self.point_shape_combo = QComboBox()
        self.point_shape_combo.addItems(["Circle", "Square", "Triangle", "Star", "X", 
                                         "Diamond", "Plus", "Cross", "Pentagon", "Hexagon"])
        self.point_shape_combo.currentTextChanged.connect(self.change_point_shape)
        point_custom.addWidget(self.point_color_btn)
        point_custom.addWidget(QLabel("Size:")); point_custom.addWidget(self.point_size_spin)
        point_custom.addWidget(QLabel("Shape:")); point_custom.addWidget(self.point_shape_combo)
        layout.addLayout(point_custom)

        # Line customization
        line_custom = QHBoxLayout()
        self.line_color_btn = QPushButton("Line Color"); self.line_color_btn.clicked.connect(self.change_line_color)
        self.line_thickness_spin = QSpinBox(); self.line_thickness_spin.setRange(0, 5)
        self.line_thickness_spin.valueChanged.connect(self.change_line_thickness)
        
        # Line fit type combo
        self.line_fit_combo = QComboBox()
        self.line_fit_combo.addItems(["Spline", "Linear Best Fit", "Polynomial (2nd degree)"])
        self.line_fit_combo.currentTextChanged.connect(self.change_line_fit_type)
        
        self.curve_check = QCheckBox("Show Curve"); self.curve_check.stateChanged.connect(self.toggle_curve)
        self.line_dark_slider = QSlider(Qt.Horizontal); self.line_dark_slider.setRange(0, 255)
        self.line_dark_slider.setValue(255); self.line_dark_slider.valueChanged.connect(self.change_line_darkness)
        
        line_custom.addWidget(self.line_color_btn)
        line_custom.addWidget(QLabel("Thickness:")); line_custom.addWidget(self.line_thickness_spin)
        line_custom.addWidget(QLabel("Fit:")); line_custom.addWidget(self.line_fit_combo)
        line_custom.addWidget(self.curve_check)
        line_custom.addWidget(QLabel("Darkness")); line_custom.addWidget(self.line_dark_slider)
        layout.addLayout(line_custom)

        # Line extension and equation options
        extend_layout = QHBoxLayout()
        extend_layout.addWidget(QLabel("Extend Line:"))
        self.extend_spin = QSpinBox()
        self.extend_spin.setRange(0, 100)
        self.extend_spin.setSuffix("%")
        self.extend_spin.setValue(0)
        self.extend_spin.valueChanged.connect(self.change_line_extension)
        extend_layout.addWidget(self.extend_spin)
        
        self.show_equation_cb = QCheckBox("Show Equation")
        self.show_equation_cb.stateChanged.connect(self.toggle_equation)
        extend_layout.addWidget(self.show_equation_cb)
        layout.addLayout(extend_layout)

        # Grid customization
        grid_custom = QHBoxLayout()
        self.grid_small_btn = QPushButton("Small Grid Color"); self.grid_small_btn.clicked.connect(self.change_small_grid)
        self.grid_big_btn = QPushButton("Big Grid Color"); self.grid_big_btn.clicked.connect(self.change_big_grid)
        grid_custom.addWidget(self.grid_small_btn); grid_custom.addWidget(self.grid_big_btn)
        layout.addLayout(grid_custom)

        # Table
        self.table = QTableWidget(); self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["X", "Y"])
        self.table.cellChanged.connect(self.table_cell_changed)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        layout.addWidget(self.table)

        # Table manipulation buttons
        table_buttons = QHBoxLayout()
        btn_add_row = QPushButton("Add Empty Row"); btn_add_row.clicked.connect(self.add_empty_row)
        btn_copy_table = QPushButton("Copy Table"); btn_copy_table.clicked.connect(self.copy_table)
        btn_paste_table = QPushButton("Paste Table"); btn_paste_table.clicked.connect(self.paste_table)
        table_buttons.addWidget(btn_add_row)
        table_buttons.addWidget(btn_copy_table)
        table_buttons.addWidget(btn_paste_table)
        layout.addLayout(table_buttons)

        # Connect key press event for Delete key
        self.table.keyPressEvent = self.table_key_press

        # Export
        export_layout = QHBoxLayout()
        btn_png = QPushButton("Export PNG"); btn_png.clicked.connect(self.export_png)
        btn_pdf = QPushButton("Export PDF"); btn_pdf.clicked.connect(self.export_pdf)
        export_layout.addWidget(btn_png); export_layout.addWidget(btn_pdf)
        layout.addLayout(export_layout)

        dock_widget.setLayout(layout)

        # central widget
        central = QWidget()
        main_layout = QHBoxLayout()
        main_layout.addWidget(self.view)
        central.setLayout(main_layout)
        self.setCentralWidget(central)

    # -------------------- Multi-Graph Extraction --------------------
    def extract_multiple_graphs(self):
        """Extract multiple graphs from formatted text"""
        dialog = DataExtractorDialog(self)
        
        # Pre-fill with the example data
        example_data = """IF = 0.4A:
5.5, 4.332
8.1, 12.808
12.3, 18.96
16.0, 20.2

IF = 0.5A:
5.7, 3.764
8.2, 12.508
12.2, 19.208
15.3, 22.2

IF = 0.6A:
5.5, 4.332
7.9, 13.44
11.6, 20.808
15.0, 22.868"""
        dialog.text_edit.setText(example_data)
        
        if dialog.exec_() == QDialog.Accepted:
            graphs_data = dialog.extract_graphs()
            
            if not graphs_data:
                QMessageBox.warning(self, "No Data", "No valid graph data found in the text.")
                return
            
            # Clear existing graphs if option selected
            if dialog.clear_existing_cb.isChecked():
                self.graphs.clear()
                self.graph_combo.clear()
            
            # Add new graphs
            for i, graph_info in enumerate(graphs_data):
                color_idx = len(self.graphs) if dialog.auto_color_cb.isChecked() else 0
                g = GraphData(name=graph_info['name'], color_idx=color_idx)
                g.points = graph_info['points']
                
                # Set fit type based on selection
                fit_text = dialog.fit_type_combo.currentText()
                if fit_text == "Linear":
                    g.line_fit_type = "Linear"
                elif fit_text == "Polynomial (2nd degree)":
                    g.line_fit_type = "Polynomial"
                else:
                    g.line_fit_type = "Spline"
                
                self.graphs.append(g)
                self.graph_combo.addItem(f"{g.name}")
            
            # Switch to first new graph
            if self.graphs:
                self.current_graph_index = 0
                self.graph_combo.setCurrentIndex(0)
                self.update_controls()
                self.update_remove_spinbox_range()
                self.draw_grid()
                
                QMessageBox.information(self, "Success", 
                                      f"Successfully extracted {len(graphs_data)} graphs!")

    # -------------------- Line Extension and Equation Toggle --------------------
    def change_line_extension(self, value):
        """Change line extension percentage for current graph"""
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.extend_line = value
        self.draw_grid()

    def toggle_equation(self, state):
        """Toggle equation display for current graph"""
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.show_equation = (state == Qt.Checked)
        self.draw_grid()

    # -------------------- Line Fit Type --------------------
    def change_line_fit_type(self, text):
        """Change the line fit type for current graph"""
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        
        if text == "Linear Best Fit":
            g.line_fit_type = "Linear"
        elif text == "Polynomial (2nd degree)":
            g.line_fit_type = "Polynomial"
        else:
            g.line_fit_type = "Spline"
        
        self.draw_grid()

    # -------------------- Drawing with Best Fit and Extension --------------------
    def draw_curve(self, g, scale_x, scale_y):
        """Draw curve with selected fit type and line extension"""
        if not g.show_curve or len(g.points) < 2:
            return
        
        pts = sorted(g.points, key=lambda p: p[0])
        x = np.array([p[0] for p in pts])
        y = np.array([p[1] for p in pts])
        
        pen = QPen(g.line_color)
        pen.setWidth(g.line_thickness)
        pen.setStyle(Qt.SolidLine)
        
        # Calculate extension if needed
        extend_factor = 1 + (g.extend_line / 100.0)
        x_range = x.max() - x.min()
        x_min_ext = x.min() - x_range * (g.extend_line / 200.0)
        x_max_ext = x.max() + x_range * (g.extend_line / 200.0)
        
        try:
            if g.line_fit_type == "Linear" and len(pts) >= 2:
                # Linear best fit
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                
                # Draw extended line
                if g.extend_line > 0:
                    x_fit = np.array([x_min_ext, x_max_ext])
                else:
                    x_fit = np.array([x.min(), x.max()])
                y_fit = slope * x_fit + intercept
                
                for i in range(len(x_fit)-1):
                    x1 = self.zero_x + x_fit[i] * scale_x
                    y1 = self.zero_y - y_fit[i] * scale_y
                    x2 = self.zero_x + x_fit[i+1] * scale_x
                    y2 = self.zero_y - y_fit[i+1] * scale_y
                    self.scene.addLine(x1, y1, x2, y2, pen)
                
                # Add equation text if enabled
                if g.show_equation:
                    equation = f"y = {slope:.3f}x + {intercept:.3f}"
                    text_item = self.scene.addText(equation, QFont("Arial", 8))
                    text_item.setDefaultTextColor(g.line_color)
                    text_item.setPos(self.zero_x + x.min() * scale_x, 
                                    self.zero_y - y.max() * scale_y - 20)
                    
            elif g.line_fit_type == "Polynomial" and len(pts) >= 3:
                # Polynomial fit (2nd degree)
                z = np.polyfit(x, y, 2)
                p = np.poly1d(z)
                
                if g.extend_line > 0:
                    x_fit = np.linspace(x_min_ext, x_max_ext, 100)
                else:
                    x_fit = np.linspace(x.min(), x.max(), 100)
                y_fit = p(x_fit)
                
                for i in range(len(x_fit)-1):
                    x1 = self.zero_x + x_fit[i] * scale_x
                    y1 = self.zero_y - y_fit[i] * scale_y
                    x2 = self.zero_x + x_fit[i+1] * scale_x
                    y2 = self.zero_y - y_fit[i+1] * scale_y
                    self.scene.addLine(x1, y1, x2, y2, pen)
                
                # Add equation text if enabled
                if g.show_equation:
                    equation = f"y = {z[0]:.3f}x² + {z[1]:.3f}x + {z[2]:.3f}"
                    text_item = self.scene.addText(equation, QFont("Arial", 8))
                    text_item.setDefaultTextColor(g.line_color)
                    text_item.setPos(self.zero_x + x.min() * scale_x, 
                                    self.zero_y - y.max() * scale_y - 20)
                    
            elif g.line_fit_type == "Spline" and len(pts) >= 3:
                # Cubic spline (no extension for spline)
                cs = CubicSpline(x, y)
                x_spline = np.linspace(x[0], x[-1], 300)
                
                for i in range(len(x_spline)-1):
                    x1 = self.zero_x + x_spline[i] * scale_x
                    y1 = self.zero_y - cs(x_spline[i]) * scale_y
                    x2 = self.zero_x + x_spline[i+1] * scale_x
                    y2 = self.zero_y - cs(x_spline[i+1]) * scale_y
                    self.scene.addLine(x1, y1, x2, y2, pen)
            else:
                # Fallback to straight lines between points
                for i in range(len(pts)-1):
                    x1 = self.zero_x + pts[i][0] * scale_x
                    y1 = self.zero_y - pts[i][1] * scale_y
                    x2 = self.zero_x + pts[i+1][0] * scale_x
                    y2 = self.zero_y - pts[i+1][1] * scale_y
                    self.scene.addLine(x1, y1, x2, y2, pen)
                    
        except Exception as e:
            # If fitting fails, just draw straight lines
            for i in range(len(pts)-1):
                x1 = self.zero_x + pts[i][0] * scale_x
                y1 = self.zero_y - pts[i][1] * scale_y
                x2 = self.zero_x + pts[i+1][0] * scale_x
                y2 = self.zero_y - pts[i+1][1] * scale_y
                self.scene.addLine(x1, y1, x2, y2, pen)

    # -------------------- Event Handlers --------------------
    def zoom_event(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1/1.2
        self.view.scale(factor, factor)

    def toggle_grid(self, state):
        self.show_grid = (state == Qt.Checked)
        self.draw_grid()

    def switch_graph(self, idx):
        if idx >= 0 and idx < len(self.graphs):
            self.current_graph_index = idx
            self.update_controls()
            self.update_remove_spinbox_range()
            self.draw_grid()

    def add_new_graph(self):
        g = GraphData(name=f"Graph {len(self.graphs)+1}", color_idx=len(self.graphs))
        self.graphs.append(g)
        self.current_graph_index = len(self.graphs) - 1
        self.graph_combo.addItem(g.name)
        self.graph_combo.setCurrentIndex(self.current_graph_index)
        self.update_controls()
        self.update_remove_spinbox_range()
        self.draw_grid()

    def update_controls(self):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        self.point_color_btn.setStyleSheet(f"background-color: {g.point_color.name()}")
        self.point_size_spin.setValue(g.point_size)
        self.point_shape_combo.setCurrentText(g.point_shape)
        self.line_color_btn.setStyleSheet(f"background-color: {g.line_color.name()}")
        self.line_thickness_spin.setValue(g.line_thickness)
        self.extend_spin.setValue(g.extend_line)
        self.show_equation_cb.setChecked(g.show_equation)
        
        # Set fit type combo
        if g.line_fit_type == "Linear":
            self.line_fit_combo.setCurrentText("Linear Best Fit")
        elif g.line_fit_type == "Polynomial":
            self.line_fit_combo.setCurrentText("Polynomial (2nd degree)")
        else:
            self.line_fit_combo.setCurrentText("Spline")
            
        self.curve_check.setChecked(g.show_curve)
        self.line_dark_slider.setValue(g.line_color.alpha())
        
        # populate table
        self.table.blockSignals(True)
        self.table.setRowCount(len(g.points))
        for i, (x,y) in enumerate(g.points):
            self.table.setItem(i,0,QTableWidgetItem(str(x)))
            self.table.setItem(i,1,QTableWidgetItem(str(y)))
        self.table.blockSignals(False)

    def add_point(self):
        try:
            x = float(self.plot_x_input.text())
            y = float(self.plot_y_input.text())
        except: 
            return
        
        if not self.graphs:
            return
            
        g = self.graphs[self.current_graph_index]
        g.points.append((x,y))
        self.table.insertRow(len(g.points)-1)
        self.table.setItem(len(g.points)-1,0,QTableWidgetItem(str(x)))
        self.table.setItem(len(g.points)-1,1,QTableWidgetItem(str(y)))
        
        self.update_remove_spinbox_range()
        self.draw_grid()

    def remove_point(self):
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        row = self.remove_row_input.value() - 1
        
        if 0 <= row < len(g.points):
            del g.points[row]
            self.table.blockSignals(True)
            self.table.removeRow(row)
            self.table.blockSignals(False)
            self.update_remove_spinbox_range()
            self.draw_grid()

    def remove_last_point(self):
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        if g.points:
            g.points.pop()
            self.table.blockSignals(True)
            self.table.removeRow(self.table.rowCount() - 1)
            self.table.blockSignals(False)
            self.update_remove_spinbox_range()
            self.draw_grid()

    def clear_all_points(self):
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        if g.points:
            g.points.clear()
            self.table.blockSignals(True)
            self.table.setRowCount(0)
            self.table.blockSignals(False)
            self.update_remove_spinbox_range()
            self.draw_grid()

    def update_remove_spinbox_range(self):
        if not self.graphs:
            self.remove_row_input.setRange(1, 1)
            return
        
        g = self.graphs[self.current_graph_index]
        if g.points:
            self.remove_row_input.setRange(1, len(g.points))
        else:
            self.remove_row_input.setRange(1, 1)

    def table_key_press(self, event):
        if event.key() == Qt.Key_Delete:
            current_row = self.table.currentRow()
            if current_row >= 0 and self.graphs:
                g = self.graphs[self.current_graph_index]
                if 0 <= current_row < len(g.points):
                    del g.points[current_row]
                    self.table.blockSignals(True)
                    self.table.removeRow(current_row)
                    self.table.blockSignals(False)
                    self.update_remove_spinbox_range()
                    self.draw_grid()
        else:
            QTableWidget.keyPressEvent(self.table, event)

    def table_cell_changed(self, row, col):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        try:
            x = float(self.table.item(row,0).text())
            y = float(self.table.item(row,1).text())
            if 0 <= row < len(g.points):
                g.points[row] = (x,y)
                self.draw_grid()
        except: 
            pass

    def change_point_color(self):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        c = QColorDialog.getColor(g.point_color,self)
        if c.isValid(): 
            g.point_color=c
            self.point_color_btn.setStyleSheet(f"background-color: {c.name()}")
            self.draw_grid()

    def change_point_size(self,val):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.point_size=val
        self.draw_grid()

    def change_point_shape(self,text):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.point_shape=text
        self.draw_grid()

    def change_line_color(self):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        c = QColorDialog.getColor(g.line_color,self)
        if c.isValid(): 
            g.line_color=c
            self.line_color_btn.setStyleSheet(f"background-color: {c.name()}")
            self.draw_grid()

    def change_line_thickness(self,val):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.line_thickness=val
        self.draw_grid()

    def toggle_curve(self,state):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        g.show_curve=(state==Qt.Checked)
        self.draw_grid()

    def change_line_darkness(self,val):
        if not self.graphs:
            return
        g = self.graphs[self.current_graph_index]
        c = g.line_color
        g.line_color = QColor(c.red(),c.green(),c.blue(),val)
        self.draw_grid()

    def change_small_grid(self):
        c = QColorDialog.getColor(self.grid_small_color,self)
        if c.isValid(): 
            self.grid_small_color=c
            self.draw_grid()

    def change_big_grid(self):
        c = QColorDialog.getColor(self.grid_big_color,self)
        if c.isValid(): 
            self.grid_big_color=c
            self.draw_grid()

    def draw_grid(self):
        self.scene.clear()

        # axis
        try:
            self.x_min=float(self.x_min_input.text())
            self.x_max=float(self.x_max_input.text())
            self.y_min=float(self.y_min_input.text())
            self.y_max=float(self.y_max_input.text())
        except: 
            self.x_min,self.x_max,self.y_min,self.y_max=0,20,0,30

        big_box_px = SMALL_BOX_PX * BIG_BOX_COUNT
        scale_x = big_box_px / UNIT_PER_CM
        scale_y = big_box_px / UNIT_PER_CM

        if self.show_grid:
            for i in range(int(WIDTH_PX//SMALL_BOX_PX)+1):
                x=i*SMALL_BOX_PX
                pen=QPen(self.grid_big_color if i%BIG_BOX_COUNT==0 else self.grid_small_color)
                pen.setWidth(self.grid_thickness)
                self.scene.addLine(x,0,x,HEIGHT_PX,pen)
            for j in range(int(HEIGHT_PX//SMALL_BOX_PX)+1):
                y=j*SMALL_BOX_PX
                pen=QPen(self.grid_big_color if j%BIG_BOX_COUNT==0 else self.grid_small_color)
                pen.setWidth(self.grid_thickness)
                self.scene.addLine(0,y,WIDTH_PX,y,pen)

        # zero
        zero_x = int(round((0-self.x_min)*scale_x/big_box_px)*big_box_px)
        zero_y = int(round((HEIGHT_PX-(0-self.y_min)*scale_y)/big_box_px)*big_box_px)
        zero_x=max(0,min(WIDTH_PX,zero_x))
        zero_y=max(0,min(HEIGHT_PX,zero_y))
        self.zero_x=zero_x
        self.zero_y=zero_y

        # axes
        axis_pen=QPen(Qt.black); axis_pen.setWidthF(0.8)
        self.scene.addLine(self.zero_x,0,self.zero_x,HEIGHT_PX,axis_pen)
        self.scene.addLine(0,self.zero_y,WIDTH_PX,self.zero_y,axis_pen)

        # Add axis labels
        font = QFont("Arial", 8)
        self.scene.addText("X", font).setPos(WIDTH_PX-20, self.zero_y-20)
        self.scene.addText("Y", font).setPos(self.zero_x+10, 10)

        # draw all graphs
        for i, g in enumerate(self.graphs):
            # Draw points for each graph
            for pt in g.points:
                self.draw_point(pt[0], pt[1], g)
            
            # Draw curve/fit for each graph
            self.draw_curve(g, scale_x, scale_y)

    def draw_point(self, x, y, g):
        px = self.zero_x + x * SMALL_BOX_PX * BIG_BOX_COUNT / UNIT_PER_CM
        py = self.zero_y - y * SMALL_BOX_PX * BIG_BOX_COUNT / UNIT_PER_CM
        s = g.point_size
        brush = QBrush(g.point_color)
        pen = QPen(g.point_color)
        pen.setWidth(2)
        shape = g.point_shape
        
        from PyQt5.QtGui import QPolygonF
        from PyQt5.QtCore import QPointF
        import math
        
        if shape == "Circle": 
            self.scene.addEllipse(px-s/2, py-s/2, s, s, pen, brush)
            
        elif shape == "Square": 
            self.scene.addRect(px-s/2, py-s/2, s, s, pen, brush)
            
        elif shape == "Triangle":
            triangle = QPolygonF([
                QPointF(px, py-s/2),
                QPointF(px-s/2, py+s/2),
                QPointF(px+s/2, py+s/2)
            ])
            self.scene.addPolygon(triangle, pen, brush)
            
        elif shape == "Star":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
            self.scene.addLine(px, py-s/2, px, py+s/2, pen)
            self.scene.addLine(px-s/2, py, px+s/2, py, pen)
            
        elif shape == "X":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
        
        elif shape == "Diamond":
            diamond = QPolygonF([
                QPointF(px, py-s/2),
                QPointF(px+s/2, py),
                QPointF(px, py+s/2),
                QPointF(px-s/2, py)
            ])
            self.scene.addPolygon(diamond, pen, brush)
            
        elif shape == "Plus":
            pen.setWidth(2)
            self.scene.addLine(px, py-s/2, px, py+s/2, pen)
            self.scene.addLine(px-s/2, py, px+s/2, py, pen)
            
        elif shape == "Cross":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
            
        elif shape == "Pentagon":
            pentagon = QPolygonF()
            for i in range(5):
                angle = math.radians(90 - i * 72)
                pentagon.append(QPointF(px + s/2 * math.cos(angle), 
                                       py - s/2 * math.sin(angle)))
            self.scene.addPolygon(pentagon, pen, brush)
            
        elif shape == "Hexagon":
            hexagon = QPolygonF()
            for i in range(6):
                angle = math.radians(60 * i)
                hexagon.append(QPointF(px + s/2 * math.cos(angle), 
                                      py - s/2 * math.sin(angle)))
            self.scene.addPolygon(hexagon, pen, brush)

    # -------------------- Bulk Data Entry Methods --------------------
    def bulk_data_entry(self):
        """Open dialog for bulk data entry"""
        dialog = BulkDataDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if data:
                self.add_bulk_points(data)
            else:
                QMessageBox.information(self, "No Data", "No valid data points found.")

    def paste_from_clipboard(self):
        """Paste data directly from clipboard"""
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        
        if not text:
            QMessageBox.information(self, "Empty Clipboard", "Clipboard is empty.")
            return
        
        data = []
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            line = line.replace(',', ' ')
            parts = line.split()
            
            if len(parts) >= 2:
                try:
                    x = float(parts[0])
                    y = float(parts[1])
                    data.append((x, y))
                except ValueError:
                    continue
        
        if data:
            reply = QMessageBox.question(self, "Confirm Paste", 
                                       f"Found {len(data)} data points. Add them to graph?",
                                       QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.add_bulk_points(data)
        else:
            QMessageBox.information(self, "No Valid Data", "No valid numeric data found in clipboard.")

    def add_bulk_points(self, data):
        """Add multiple points at once"""
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        
        for x, y in data:
            g.points.append((x, y))
        
        self.table.blockSignals(True)
        self.table.setRowCount(len(g.points))
        for i, (x, y) in enumerate(g.points):
            self.table.setItem(i, 0, QTableWidgetItem(str(x)))
            self.table.setItem(i, 1, QTableWidgetItem(str(y)))
        self.table.blockSignals(False)
        
        self.update_remove_spinbox_range()
        self.draw_grid()
        
        QMessageBox.information(self, "Success", f"Added {len(data)} points to graph.")

    # -------------------- Table Manipulation Methods --------------------
    def add_empty_row(self):
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        g.points.append((0, 0))
        
        self.table.blockSignals(True)
        row = len(g.points) - 1
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem("0"))
        self.table.setItem(row, 1, QTableWidgetItem("0"))
        self.table.blockSignals(False)
        
        self.update_remove_spinbox_range()
        self.draw_grid()

    def copy_table(self):
        if not self.graphs:
            return
        
        g = self.graphs[self.current_graph_index]
        
        if not g.points:
            QMessageBox.information(self, "No Data", "No data to copy.")
            return
        
        text = "X\tY\n"
        for x, y in g.points:
            text += f"{x}\t{y}\n"
        
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        
        QMessageBox.information(self, "Copied", "Table data copied to clipboard.")

    def paste_table(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        
        if not text:
            QMessageBox.information(self, "Empty Clipboard", "Clipboard is empty.")
            return
        
        reply = QMessageBox.question(self, "Paste Options", 
                                   "Do you want to replace existing data?\n(Click 'No' to append)",
                                   QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        
        if reply == QMessageBox.Cancel:
            return
        
        data = []
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('X') or line.startswith('x'):
                continue
            
            line = line.replace(',', ' ')
            parts = line.split()
            
            if len(parts) >= 2:
                try:
                    x = float(parts[0])
                    y = float(parts[1])
                    data.append((x, y))
                except ValueError:
                    continue
        
        if not data:
            QMessageBox.information(self, "No Valid Data", "No valid numeric data found in clipboard.")
            return
        
        g = self.graphs[self.current_graph_index]
        
        if reply == QMessageBox.Yes:
            g.points = data
        else:
            g.points.extend(data)
        
        self.table.blockSignals(True)
        self.table.setRowCount(len(g.points))
        for i, (x, y) in enumerate(g.points):
            self.table.setItem(i, 0, QTableWidgetItem(str(x)))
            self.table.setItem(i, 1, QTableWidgetItem(str(y)))
        self.table.blockSignals(False)
        
        self.update_remove_spinbox_range()
        self.draw_grid()
        
        QMessageBox.information(self, "Success", f"Added {len(data)} points to graph.")

    # -------------------- Export --------------------
    def scene_to_image(self):
        image = QImage(WIDTH_PX, HEIGHT_PX, QImage.Format_ARGB32)
        image.fill(Qt.white)
        painter = QPainter(image)
        self.scene.render(painter)
        painter.end()
        return image

    def export_png(self):
        filename,_=QFileDialog.getSaveFileName(self,"Save PNG","","PNG Files (*.png)")
        if filename: 
            self.scene_to_image().save(filename,"PNG")

    def export_pdf(self):
        filename,_ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not filename: 
            return
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(filename)
        printer.setPageMargins(self.margin_left,
                            self.margin_top,
                            self.margin_right,
                            self.margin_bottom,
                            QPrinter.Millimeter)
        painter = QPainter(printer)
        self.scene.render(painter)
        painter.end()

    # -------------------- Axis --------------------
    def update_axes(self): 
        """Update axes when values change"""
        try:
            self.x_min = float(self.x_min_input.text())
            self.x_max = float(self.x_max_input.text())
            self.y_min = float(self.y_min_input.text())
            self.y_max = float(self.y_max_input.text())
        except:
            # Keep existing values if conversion fails
            pass
        self.draw_grid()

class BulkDataDialog(QDialog):
    """Dialog for bulk data entry"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bulk Data Entry")
        self.setModal(True)
        self.setMinimumSize(400, 300)
        
        layout = QVBoxLayout()
        
        instructions = QLabel("Enter data points (one per line, X and Y separated by space or comma):")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        example = QLabel("Example:\n1 2\n3.5, 4.2\n-2 5")
        example.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(example)
        
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Paste your data here...")
        layout.addWidget(self.text_edit)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def get_data(self):
        data = []
        text = self.text_edit.toPlainText().strip()
        
        if not text:
            return data
        
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            line = line.replace(',', ' ')
            parts = line.split()
            
            if len(parts) >= 2:
                try:
                    x = float(parts[0])
                    y = float(parts[1])
                    data.append((x, y))
                except ValueError:
                    continue
        
        return data

# -------------------- Main --------------------
if __name__=="__main__":
    app=QApplication(sys.argv)
    win=LabGraphApp()
    win.show()
    sys.exit(app.exec_())