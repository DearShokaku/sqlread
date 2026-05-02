import sys
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTreeWidget, QTreeWidgetItem,
    QTableView, QTextEdit, QVBoxLayout, QHBoxLayout, QWidget,
    QMenuBar, QMenu, QAction, QFileDialog, QStatusBar, QMessageBox,
    QToolBar, QSpinBox, QLabel, QPushButton, QHeaderView, QSplitterHandle
)
from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex, QVariant
from PyQt5.QtGui import QFont, QColor, QPalette


class DarkTheme:
    @staticmethod
    def apply(app):
        dark_palette = QPalette()
        
        dark_palette.setColor(QPalette.Window, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.WindowText, Qt.white)
        dark_palette.setColor(QPalette.Base, QColor(35, 35, 35))
        dark_palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ToolTipBase, Qt.white)
        dark_palette.setColor(QPalette.ToolTipText, Qt.white)
        dark_palette.setColor(QPalette.Text, Qt.white)
        dark_palette.setColor(QPalette.Button, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ButtonText, Qt.white)
        dark_palette.setColor(QPalette.BrightText, Qt.red)
        dark_palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.HighlightedText, Qt.black)
        
        app.setPalette(dark_palette)
        app.setStyle("Fusion")
        
        app.setStyleSheet("""
            QTreeWidget, QTableView, QTextEdit {
                background-color: #232323;
                color: white;
                border: 1px solid #3a3a3a;
            }
            QHeaderView::section {
                background-color: #353535;
                color: white;
                padding: 5px;
                border: 1px solid #3a3a3a;
            }
            QTreeWidget::item:selected, QTableView::item:selected {
                background-color: #2a82da;
                color: black;
            }
            QMenuBar {
                background-color: #353535;
                color: white;
            }
            QMenuBar::item:selected {
                background-color: #2a82da;
            }
            QMenu {
                background-color: #353535;
                color: white;
            }
            QMenu::item:selected {
                background-color: #2a82da;
            }
            QToolBar {
                background-color: #353535;
                border: 1px solid #3a3a3a;
            }
            QPushButton {
                background-color: #353535;
                color: white;
                border: 1px solid #3a3a3a;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #2a82da;
            }
            QSpinBox {
                background-color: #232323;
                color: white;
                border: 1px solid #3a3a3a;
            }
            QStatusBar {
                background-color: #353535;
                color: white;
            }
        """)


class DataTableModel(QAbstractTableModel):
    def __init__(self, data=None, headers=None):
        super().__init__()
        self._data = data or []
        self._headers = headers or []
    
    def rowCount(self, parent=QModelIndex()):
        return len(self._data)
    
    def columnCount(self, parent=QModelIndex()):
        return len(self._headers) if self._headers else len(self._data[0]) if self._data else 0
    
    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return QVariant()
        
        if role == Qt.DisplayRole:
            value = self._data[index.row()][index.column()]
            return str(value) if value is not None else "NULL"
        
        return QVariant()
    
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if section < len(self._headers):
                return self._headers[section]
        return QVariant()
    
    def setData(self, data, headers):
        self.beginResetModel()
        self._data = data
        self._headers = headers
        self.endResetModel()


class SQLiteViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.db_connection = None
        self.current_table = None
        self.current_page = 1
        self.page_size = 50
        self.total_records = 0
        
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("SQLite 数据库查看器")
        self.setGeometry(100, 100, 1200, 800)
        
        self.create_menu_bar()
        self.create_tool_bar()
        self.create_central_widget()
        self.create_status_bar()
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("文件(&F)")
        
        open_action = QAction("打开数据库(&O)", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_database)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        help_menu = menubar.addMenu("帮助(&H)")
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_tool_bar(self):
        toolbar = self.addToolBar("主工具栏")
        toolbar.setMovable(False)
        
        open_btn = QPushButton("打开数据库")
        open_btn.clicked.connect(self.open_database)
        toolbar.addWidget(open_btn)
        
        toolbar.addSeparator()
        
        page_label = QLabel("每页显示:")
        toolbar.addWidget(page_label)
        
        self.page_size_spin = QSpinBox()
        self.page_size_spin.setRange(10, 1000)
        self.page_size_spin.setValue(50)
        self.page_size_spin.setSingleStep(10)
        self.page_size_spin.valueChanged.connect(self.on_page_size_changed)
        toolbar.addWidget(self.page_size_spin)
        
        toolbar.addSeparator()
        
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self.prev_page)
        self.prev_btn.setEnabled(False)
        toolbar.addWidget(self.prev_btn)
        
        self.page_info_label = QLabel("第 0 页 / 共 0 页")
        toolbar.addWidget(self.page_info_label)
        
        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self.next_page)
        self.next_btn.setEnabled(False)
        toolbar.addWidget(self.next_btn)
    
    def create_central_widget(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        main_splitter = QSplitter(Qt.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        tree_label = QLabel("数据库结构:")
        left_layout.addWidget(tree_label)
        
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabel("表")
        self.tree_widget.itemClicked.connect(self.on_tree_item_clicked)
        left_layout.addWidget(self.tree_widget)
        
        main_splitter.addWidget(left_widget)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        sql_label = QLabel("SQL 查询:")
        right_layout.addWidget(sql_label)
        
        self.sql_input = QTextEdit()
        self.sql_input.setPlaceholderText("输入 SQL 查询语句，按 Ctrl+Enter 执行...")
        self.sql_input.setMaximumHeight(100)
        right_layout.addWidget(self.sql_input)
        
        sql_btn_layout = QHBoxLayout()
        execute_btn = QPushButton("执行查询 (Ctrl+Enter)")
        execute_btn.clicked.connect(self.execute_custom_query)
        sql_btn_layout.addWidget(execute_btn)
        sql_btn_layout.addStretch()
        right_layout.addLayout(sql_btn_layout)
        
        data_label = QLabel("查询结果:")
        right_layout.addWidget(data_label)
        
        self.table_view = QTableView()
        self.table_model = DataTableModel()
        self.table_view.setModel(self.table_model)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(self.table_view)
        
        main_splitter.addWidget(right_widget)
        
        main_splitter.setSizes([300, 900])
        main_layout.addWidget(main_splitter)
    
    def create_status_bar(self):
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("就绪 - 请打开一个 SQLite 数据库文件")
    
    def open_database(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开 SQLite 数据库",
            "",
            "SQLite 数据库 (*.db *.sqlite *.db3 *.sqlite3);;所有文件 (*.*)"
        )
        
        if file_path:
            self.connect_to_database(file_path)
    
    def connect_to_database(self, file_path):
        try:
            if self.db_connection:
                self.db_connection.close()
            
            self.db_connection = sqlite3.connect(file_path)
            self.db_connection.row_factory = sqlite3.Row
            
            self.load_database_structure()
            self.status_bar.showMessage(f"已连接到数据库: {file_path}")
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "错误", f"无法连接到数据库: {str(e)}")
            self.status_bar.showMessage("连接失败")
    
    def load_database_structure(self):
        if not self.db_connection:
            return
        
        self.tree_widget.clear()
        
        try:
            cursor = self.db_connection.cursor()
            
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            
            tables = cursor.fetchall()
            
            for table in tables:
                table_name = table[0]
                table_item = QTreeWidgetItem(self.tree_widget)
                table_item.setText(0, table_name)
                table_item.setData(0, Qt.UserRole, ("table", table_name))
                
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                
                for col in columns:
                    col_item = QTreeWidgetItem(table_item)
                    col_name = col[1]
                    col_type = col[2] if col[2] else "ANY"
                    col_item.setText(0, f"{col_name} ({col_type})")
                    col_item.setData(0, Qt.UserRole, ("column", col_name, table_name))
                
                table_item.setExpanded(False)
            
            self.tree_widget.sortItems(0, Qt.AscendingOrder)
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "错误", f"加载数据库结构失败: {str(e)}")
    
    def on_tree_item_clicked(self, item, column):
        data = item.data(0, Qt.UserRole)
        if data and data[0] == "table":
            self.current_table = data[1]
            self.current_page = 1
            self.load_table_data()
    
    def load_table_data(self):
        if not self.db_connection or not self.current_table:
            return
        
        try:
            cursor = self.db_connection.cursor()
            
            cursor.execute(f"SELECT COUNT(*) FROM {self.current_table}")
            self.total_records = cursor.fetchone()[0]
            
            cursor.execute(f"PRAGMA table_info({self.current_table})")
            columns = cursor.fetchall()
            headers = [col[1] for col in columns]
            
            offset = (self.current_page - 1) * self.page_size
            cursor.execute(f"""
                SELECT * FROM {self.current_table} 
                LIMIT {self.page_size} OFFSET {offset}
            """)
            data = cursor.fetchall()
            
            data_list = [list(row) for row in data]
            self.table_model.setData(data_list, headers)
            
            total_pages = (self.total_records + self.page_size - 1) // self.page_size if self.total_records > 0 else 0
            self.page_info_label.setText(f"第 {self.current_page} 页 / 共 {total_pages} 页 (总计 {self.total_records} 条记录)")
            
            self.prev_btn.setEnabled(self.current_page > 1)
            self.next_btn.setEnabled(self.current_page < total_pages)
            
            self.status_bar.showMessage(f"已加载表 {self.current_table} 的数据")
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "错误", f"加载表数据失败: {str(e)}")
    
    def on_page_size_changed(self, value):
        self.page_size = value
        self.current_page = 1
        if self.current_table:
            self.load_table_data()
    
    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load_table_data()
    
    def next_page(self):
        total_pages = (self.total_records + self.page_size - 1) // self.page_size if self.total_records > 0 else 0
        if self.current_page < total_pages:
            self.current_page += 1
            self.load_table_data()
    
    def execute_custom_query(self):
        if not self.db_connection:
            QMessageBox.warning(self, "警告", "请先打开一个数据库")
            return
        
        sql = self.sql_input.toPlainText().strip()
        if not sql:
            QMessageBox.warning(self, "警告", "请输入 SQL 查询语句")
            return
        
        try:
            cursor = self.db_connection.cursor()
            cursor.execute(sql)
            
            if sql.upper().startswith("SELECT"):
                data = cursor.fetchall()
                if cursor.description:
                    headers = [desc[0] for desc in cursor.description]
                    data_list = [list(row) for row in data]
                    self.table_model.setData(data_list, headers)
                    
                    self.status_bar.showMessage(f"查询成功，返回 {len(data)} 条记录")
                    
                    self.current_table = None
                    self.page_info_label.setText(f"自定义查询结果 (共 {len(data)} 条记录)")
                    self.prev_btn.setEnabled(False)
                    self.next_btn.setEnabled(False)
                else:
                    self.table_model.setData([], [])
                    self.status_bar.showMessage("查询执行成功，但无结果返回")
            else:
                self.db_connection.commit()
                
                if sql.upper().startswith(("CREATE", "DROP", "ALTER")):
                    self.load_database_structure()
                    self.status_bar.showMessage("DDL 语句执行成功，已刷新数据库结构")
                else:
                    self.status_bar.showMessage(f"DML 语句执行成功，影响 {cursor.rowcount} 行")
                    
                    if self.current_table:
                        self.load_table_data()
                
        except sqlite3.Error as e:
            QMessageBox.critical(self, "错误", f"SQL 执行错误: {str(e)}")
            self.status_bar.showMessage("SQL 执行失败")
    
    def show_about(self):
        QMessageBox.about(
            self,
            "关于",
            "SQLite 数据库查看器\n\n"
            "版本: 1.0\n"
            "基于 Python 3 和 PyQt5 开发\n\n"
            "功能:\n"
            "- 打开和查看 SQLite 数据库\n"
            "- 左侧树状图显示表结构和字段类型\n"
            "- 右侧分页显示表数据\n"
            "- 支持自定义 SQL 查询\n"
            "- 暗黑模式界面"
        )
    
    def closeEvent(self, event):
        if self.db_connection:
            self.db_connection.close()
        event.accept()
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return and event.modifiers() == Qt.ControlModifier:
            self.execute_custom_query()
        else:
            super().keyPressEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SQLite 数据库查看器")
    
    DarkTheme.apply(app)
    
    viewer = SQLiteViewer()
    viewer.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
