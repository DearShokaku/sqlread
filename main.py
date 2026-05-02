import sys
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTreeWidget, QTreeWidgetItem,
    QTableView, QTextEdit, QVBoxLayout, QHBoxLayout, QWidget,
    QMenuBar, QMenu, QAction, QFileDialog, QStatusBar, QMessageBox,
    QToolBar, QSpinBox, QLabel, QPushButton, QHeaderView
)
from PyQt5.QtCore import (
    Qt, QAbstractTableModel, QModelIndex, QVariant,
    QThread, QObject, pyqtSignal, QMutex, QMetaObject
)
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
            QPushButton:disabled {
                background-color: #2a2a2a;
                color: #666666;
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


class DatabaseWorker(QObject):
    connection_established = pyqtSignal(str)
    connection_failed = pyqtSignal(str)
    structure_loaded = pyqtSignal(list)
    structure_load_failed = pyqtSignal(str)
    table_data_loaded = pyqtSignal(dict)
    table_data_load_failed = pyqtSignal(str)
    query_executed = pyqtSignal(dict)
    query_execution_failed = pyqtSignal(str)
    finished = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self._db_connection = None
        self._mutex = QMutex()
        self._is_cancelled = False
    
    def cancel(self):
        self._mutex.lock()
        self._is_cancelled = True
        self._mutex.unlock()
    
    def _is_cancelled_check(self):
        self._mutex.lock()
        cancelled = self._is_cancelled
        self._mutex.unlock()
        return cancelled
    
    @staticmethod
    def escape_identifier(identifier):
        return '"' + identifier.replace('"', '""') + '"'
    
    def connect_to_database(self, file_path):
        try:
            if self._db_connection:
                self._db_connection.close()
            
            self._db_connection = sqlite3.connect(file_path)
            self._db_connection.row_factory = sqlite3.Row
            
            self.connection_established.emit(file_path)
        except sqlite3.Error as e:
            self.connection_failed.emit(str(e))
    
    def load_database_structure(self):
        if not self._db_connection:
            self.structure_load_failed.emit("未连接到数据库")
            return
        
        try:
            cursor = self._db_connection.cursor()
            
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            
            tables = cursor.fetchall()
            structure = []
            
            for table in tables:
                if self._is_cancelled_check():
                    return
                
                table_name = table[0]
                escaped_table_name = self.escape_identifier(table_name)
                
                cursor.execute(f"PRAGMA table_info({escaped_table_name})")
                columns = cursor.fetchall()
                
                table_info = {
                    'name': table_name,
                    'columns': []
                }
                
                for col in columns:
                    col_info = {
                        'name': col[1],
                        'type': col[2] if col[2] else "ANY"
                    }
                    table_info['columns'].append(col_info)
                
                structure.append(table_info)
            
            self.structure_loaded.emit(structure)
            
        except sqlite3.Error as e:
            self.structure_load_failed.emit(str(e))
    
    def load_table_data(self, table_name, page_size, page):
        if not self._db_connection:
            self.table_data_load_failed.emit("未连接到数据库")
            return
        
        try:
            cursor = self._db_connection.cursor()
            escaped_table_name = self.escape_identifier(table_name)
            
            cursor.execute(f"SELECT COUNT(*) FROM {escaped_table_name}")
            total_records = cursor.fetchone()[0]
            
            cursor.execute(f"PRAGMA table_info({escaped_table_name})")
            columns = cursor.fetchall()
            headers = [col[1] for col in columns]
            
            offset = (page - 1) * page_size
            cursor.execute(f"""
                SELECT * FROM {escaped_table_name} 
                LIMIT ? OFFSET ?
            """, (page_size, offset))
            
            data = cursor.fetchall()
            data_list = [list(row) for row in data]
            
            result = {
                'table_name': table_name,
                'data': data_list,
                'headers': headers,
                'total_records': total_records,
                'current_page': page,
                'page_size': page_size
            }
            
            self.table_data_loaded.emit(result)
            
        except sqlite3.Error as e:
            self.table_data_load_failed.emit(str(e))
    
    def execute_query(self, sql, refresh_structure=False):
        if not self._db_connection:
            self.query_execution_failed.emit("未连接到数据库")
            return
        
        try:
            cursor = self._db_connection.cursor()
            cursor.execute(sql)
            
            result = {
                'sql': sql,
                'is_select': False,
                'data': [],
                'headers': [],
                'rowcount': cursor.rowcount,
                'refresh_structure': False
            }
            
            if sql.strip().upper().startswith("SELECT"):
                result['is_select'] = True
                data = cursor.fetchall()
                if cursor.description:
                    result['headers'] = [desc[0] for desc in cursor.description]
                    result['data'] = [list(row) for row in data]
            else:
                self._db_connection.commit()
                
                if sql.strip().upper().startswith(("CREATE", "DROP", "ALTER")):
                    result['refresh_structure'] = True
            
            self.query_executed.emit(result)
            
        except sqlite3.Error as e:
            self.query_execution_failed.emit(str(e))
    
    def close_connection(self):
        if self._db_connection:
            self._db_connection.close()
            self._db_connection = None
        self.finished.emit()


class SQLiteViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self._db_file_path = None
        self.current_table = None
        self.current_page = 1
        self.page_size = 50
        self.total_records = 0
        
        self._worker_thread = None
        self._db_worker = None
        self._is_loading = False
        
        self.init_ui()
        self.init_worker_thread()
    
    def init_ui(self):
        self.setWindowTitle("SQLite 数据库查看器")
        self.setGeometry(100, 100, 1200, 800)
        
        self.create_menu_bar()
        self.create_tool_bar()
        self.create_central_widget()
        self.create_status_bar()
    
    def init_worker_thread(self):
        self._worker_thread = QThread()
        self._db_worker = DatabaseWorker()
        self._db_worker.moveToThread(self._worker_thread)
        
        self._db_worker.connection_established.connect(self.on_connection_established)
        self._db_worker.connection_failed.connect(self.on_connection_failed)
        self._db_worker.structure_loaded.connect(self.on_structure_loaded)
        self._db_worker.structure_load_failed.connect(self.on_structure_load_failed)
        self._db_worker.table_data_loaded.connect(self.on_table_data_loaded)
        self._db_worker.table_data_load_failed.connect(self.on_table_data_load_failed)
        self._db_worker.query_executed.connect(self.on_query_executed)
        self._db_worker.query_execution_failed.connect(self.on_query_execution_failed)
        
        self._worker_thread.start()
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("文件(&F)")
        
        self.open_action = QAction("打开数据库(&O)", self)
        self.open_action.setShortcut("Ctrl+O")
        self.open_action.triggered.connect(self.open_database)
        file_menu.addAction(self.open_action)
        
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
        
        self.open_btn = QPushButton("打开数据库")
        self.open_btn.clicked.connect(self.open_database)
        toolbar.addWidget(self.open_btn)
        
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
        
        toolbar.addSeparator()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.cancel_operation)
        self.cancel_btn.setEnabled(False)
        toolbar.addWidget(self.cancel_btn)
    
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
        self.execute_btn = QPushButton("执行查询 (Ctrl+Enter)")
        self.execute_btn.clicked.connect(self.execute_custom_query)
        sql_btn_layout.addWidget(self.execute_btn)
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
    
    def set_loading(self, loading, message=""):
        self._is_loading = loading
        
        self.open_btn.setEnabled(not loading)
        self.open_action.setEnabled(not loading)
        self.execute_btn.setEnabled(not loading)
        self.cancel_btn.setEnabled(loading)
        
        if loading:
            if message:
                self.status_bar.showMessage(f"正在执行: {message}...")
            else:
                self.status_bar.showMessage("正在执行操作...")
    
    def cancel_operation(self):
        if self._db_worker:
            self._db_worker.cancel()
        self.set_loading(False)
        self.status_bar.showMessage("操作已取消")
    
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
        self._db_file_path = file_path
        self.set_loading(True, "连接数据库")
        
        QMetaObject.invokeMethod(
            self._db_worker,
            'connect_to_database',
            Qt.QueuedConnection,
            str(file_path)
        )
    
    def on_connection_established(self, file_path):
        self.set_loading(False)
        self.status_bar.showMessage(f"已连接到数据库: {file_path}")
        self.load_database_structure()
    
    def on_connection_failed(self, error_message):
        self.set_loading(False)
        QMessageBox.critical(self, "错误", f"无法连接到数据库: {error_message}")
        self.status_bar.showMessage("连接失败")
    
    def load_database_structure(self):
        self.set_loading(True, "加载数据库结构")
        
        QMetaObject.invokeMethod(
            self._db_worker,
            'load_database_structure',
            Qt.QueuedConnection
        )
    
    def on_structure_loaded(self, structure):
        self.set_loading(False)
        self.tree_widget.clear()
        
        for table_info in structure:
            table_item = QTreeWidgetItem(self.tree_widget)
            table_item.setText(0, table_info['name'])
            table_item.setData(0, Qt.UserRole, ("table", table_info['name']))
            
            for col_info in table_info['columns']:
                col_item = QTreeWidgetItem(table_item)
                col_item.setText(0, f"{col_info['name']} ({col_info['type']})")
                col_item.setData(0, Qt.UserRole, ("column", col_info['name'], table_info['name']))
            
            table_item.setExpanded(False)
        
        self.tree_widget.sortItems(0, Qt.AscendingOrder)
        self.status_bar.showMessage("数据库结构加载完成")
    
    def on_structure_load_failed(self, error_message):
        self.set_loading(False)
        QMessageBox.critical(self, "错误", f"加载数据库结构失败: {error_message}")
        self.status_bar.showMessage("加载数据库结构失败")
    
    def on_tree_item_clicked(self, item, column):
        data = item.data(0, Qt.UserRole)
        if data and data[0] == "table":
            self.current_table = data[1]
            self.current_page = 1
            self.load_table_data()
    
    def load_table_data(self):
        if not self.current_table:
            return
        
        self.set_loading(True, f"加载表 {self.current_table}")
        
        QMetaObject.invokeMethod(
            self._db_worker,
            'load_table_data',
            Qt.QueuedConnection,
            str(self.current_table),
            int(self.page_size),
            int(self.current_page)
        )
    
    def on_table_data_loaded(self, result):
        self.set_loading(False)
        
        data = result['data']
        headers = result['headers']
        self.total_records = result['total_records']
        self.current_page = result['current_page']
        
        self.table_model.setData(data, headers)
        
        total_pages = (self.total_records + self.page_size - 1) // self.page_size if self.total_records > 0 else 0
        self.page_info_label.setText(f"第 {self.current_page} 页 / 共 {total_pages} 页 (总计 {self.total_records} 条记录)")
        
        self.prev_btn.setEnabled(self.current_page > 1)
        self.next_btn.setEnabled(self.current_page < total_pages)
        
        self.status_bar.showMessage(f"已加载表 {result['table_name']} 的数据")
    
    def on_table_data_load_failed(self, error_message):
        self.set_loading(False)
        QMessageBox.critical(self, "错误", f"加载表数据失败: {error_message}")
        self.status_bar.showMessage("加载表数据失败")
    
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
        sql = self.sql_input.toPlainText().strip()
        if not sql:
            QMessageBox.warning(self, "警告", "请输入 SQL 查询语句")
            return
        
        if not self._db_file_path:
            QMessageBox.warning(self, "警告", "请先打开一个数据库")
            return
        
        self.set_loading(True, "执行查询")
        
        QMetaObject.invokeMethod(
            self._db_worker,
            'execute_query',
            Qt.QueuedConnection,
            str(sql)
        )
    
    def on_query_executed(self, result):
        self.set_loading(False)
        
        if result['is_select']:
            data = result['data']
            headers = result['headers']
            self.table_model.setData(data, headers)
            
            self.status_bar.showMessage(f"查询成功，返回 {len(data)} 条记录")
            
            self.current_table = None
            self.page_info_label.setText(f"自定义查询结果 (共 {len(data)} 条记录)")
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
        else:
            if result['refresh_structure']:
                self.load_database_structure()
                self.status_bar.showMessage("DDL 语句执行成功，已刷新数据库结构")
            else:
                self.status_bar.showMessage(f"DML 语句执行成功，影响 {result['rowcount']} 行")
                
                if self.current_table:
                    self.load_table_data()
    
    def on_query_execution_failed(self, error_message):
        self.set_loading(False)
        QMessageBox.critical(self, "错误", f"SQL 执行错误: {error_message}")
        self.status_bar.showMessage("SQL 执行失败")
    
    def show_about(self):
        QMessageBox.about(
            self,
            "关于",
            "SQLite 数据库查看器\n\n"
            "版本: 1.1\n"
            "基于 Python 3 和 PyQt5 开发\n\n"
            "功能:\n"
            "- 打开和查看 SQLite 数据库\n"
            "- 左侧树状图显示表结构和字段类型\n"
            "- 右侧分页显示表数据\n"
            "- 支持自定义 SQL 查询\n"
            "- 暗黑模式界面\n"
            "- 异步执行，避免UI假死\n"
            "- 安全转义标识符，支持特殊字符表名"
        )
    
    def closeEvent(self, event):
        if self._db_worker:
            self._db_worker.close_connection()
        
        if self._worker_thread:
            self._worker_thread.quit()
            self._worker_thread.wait()
        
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
