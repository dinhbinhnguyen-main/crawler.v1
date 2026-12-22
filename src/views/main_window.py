import os
from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QTableView,
    QMenu,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
    QLabel,
    QPushButton,
)
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QFileDialog, QMessageBox
from PySide6.QtCore import Qt, QFile, QUrl, QModelIndex, Signal
from PySide6.QtGui import (
    QDesktopServices,
    QAction,
    QKeySequence,
    QShortcut,
    QFontDatabase,
)

from src.ui.crawler_config_ui import Ui_CrawlerConfigUI
from src.controllers.manager_controllers import ControllerManager
from src.models import EntityTableModel, MultiFilterProxyModel


class BaseDataTab(QWidget):
    """
    Base class containing shared functionality for data tabs: Table, Filter, Context Menu, and Sorting.
    """

    def __init__(self, controller_manager: ControllerManager, parent=None):
        super().__init__(parent)
        self.controllers = controller_manager

        self.layout = QVBoxLayout(self)

        self.filter_layout = QHBoxLayout()
        self.layout.addLayout(self.filter_layout)

        self.filter_inputs = []

        self.table_view = QTableView()
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.table_view.setSortingEnabled(True)
        self.table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table_view.customContextMenuRequested.connect(self.show_context_menu)

        self.layout.addWidget(self.table_view)

        self.base_model = EntityTableModel()
        self.proxy_model = MultiFilterProxyModel()
        self.proxy_model.setSourceModel(self.base_model)
        self.table_view.setModel(self.proxy_model)

    def add_filter(self, column_name: str, placeholder: str):
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.textChanged.connect(
            lambda text, col=column_name: self._apply_filter(col, text)
        )
        self.filter_inputs.append(line_edit)
        self.filter_layout.addWidget(line_edit)

    def _apply_filter(self, column_name: str, text: str):
        if column_name in self.base_model._headers:
            col_idx = self.base_model._headers.index(column_name)
            self.proxy_model.set_filter(col_idx, text)

    def load_data(self, data_list):
        self.base_model.update_data(data_list)
        # if "created_at" in self.base_model._headers:
        #     created_at_idx = self.base_model._headers.index("created_at")
        #     self.table_view.sortByColumn(created_at_idx, Qt.SortOrder.DescendingOrder)

    def show_context_menu(self, position):
        menu = QMenu()
        delete_action = QAction("Delete selected rows", self)
        delete_action.triggered.connect(self.delete_selected_rows)
        menu.addAction(delete_action)
        menu.exec_(self.table_view.viewport().mapToGlobal(position))

    def delete_selected_rows(self, confirm: bool = True):
        pass

    def get_selected_ids(self) -> list:
        selected_ids = []
        id_col_idx = (
            self.base_model._headers.index("id")
            if "id" in self.base_model._headers
            else 0
        )

        for index in self.table_view.selectionModel().selectedRows():
            source_index = self.proxy_model.mapToSource(index)
            entity_id = self.base_model.data(
                self.base_model.index(source_index.row(), id_col_idx)
            )
            selected_ids.append(entity_id)
        return selected_ids


from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QHeaderView,
    QPushButton,
    QMenu,
    QMessageBox,
)
from PySide6.QtCore import Qt, QUrl, QModelIndex, Signal
from PySide6.QtGui import QDesktopServices, QAction, QKeySequence, QShortcut

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QHeaderView,
    QPushButton,
    QMenu,
    QMessageBox,
)
from PySide6.QtCore import Qt, QUrl, QModelIndex, Signal
from PySide6.QtGui import QDesktopServices, QAction, QKeySequence, QShortcut


class ArticlesTab(BaseDataTab):
    """
    A tab widget designed for viewing, filtering, and managing scraped articles.
    Provides real-time pagination statistics and dynamic row deletion tracking.
    """

    blacklist_updated = Signal()

    def __init__(self, controller_manager, parent=None):
        super().__init__(controller_manager, parent)

        self.current_page = 1
        self.page_size = 100
        self.total_records = 0
        self.current_page_records = 0
        self.undo_stack = []

        self.filter_layout.addWidget(QLabel("Filters:"))
        self.add_filter("author_name", "Filter Author Name...")
        self.add_filter("author_id", "Filter UID...")
        self.add_filter("phone_number", "Filter Phone...")
        self.add_filter("filter_tags", "Filter Tags (NO_PHONE, SUSPECT)...")
        self.add_filter("article_content", "Filter Content...")
        self.add_filter("status", "Filter Status (Unchecked)...")

        if self.filter_inputs:
            self.filter_inputs[-1].setText("Unchecked")

        self.table_view.setWordWrap(True)
        self.table_view.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table_view.doubleClicked.connect(self.handle_double_click)

        self.pagination_layout = QHBoxLayout()
        self.btn_prev = QPushButton("◀ Previous")
        self.btn_prev.clicked.connect(self.go_to_prev_page)

        self.lbl_page = QLabel("Page 1")
        self.lbl_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_page.setStyleSheet("font-weight: bold; padding: 0 15px;")

        self.btn_next = QPushButton("Next ▶")
        self.btn_next.clicked.connect(self.go_to_next_page)

        self.btn_refresh = QPushButton("🔄 Refresh")
        self.btn_refresh.clicked.connect(self.refresh_data)

        self.pagination_layout.addStretch()
        self.pagination_layout.addWidget(self.btn_prev)
        self.pagination_layout.addWidget(self.lbl_page)
        self.pagination_layout.addWidget(self.btn_next)
        self.pagination_layout.addWidget(self.btn_refresh)
        self.pagination_layout.addStretch()

        self.layout.addLayout(self.pagination_layout)

        self._setup_shortcuts()
        self.refresh_data()

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("B"), self).activated.connect(
            lambda: self.block_entities_and_delete(confirm=False)
        )
        QShortcut(QKeySequence("Backspace"), self).activated.connect(
            lambda: self.delete_selected_rows(confirm=False)
        )
        QShortcut(QKeySequence("Del"), self).activated.connect(
            lambda: self.delete_selected_rows(confirm=False)
        )
        QShortcut(QKeySequence.Undo, self).activated.connect(self.undo_last_deletion)
        QShortcut(QKeySequence("F"), self).activated.connect(self.focus_first_filter)
        QShortcut(QKeySequence("O"), self).activated.connect(self.open_selected_article_url)
        QShortcut(QKeySequence("C"), self).activated.connect(self.mark_selected_rows_connected)
        QShortcut(QKeySequence("Return"), self).activated.connect(self.toggle_status_selected_rows)
        QShortcut(QKeySequence("Enter"), self).activated.connect(self.toggle_status_selected_rows)

    def focus_first_filter(self):
        if self.filter_inputs:
            self.filter_inputs[0].setFocus()
            self.filter_inputs[0].selectAll()

    def open_selected_article_url(self):
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            return

        for index in selected_rows:
            source_index = self.proxy_model.mapToSource(index)
            entity = self.base_model._all_data[source_index.row()]
            url = getattr(entity, "article_url", None)
            if url and str(url) != "None" and str(url).strip():
                QDesktopServices.openUrl(QUrl(str(url).strip()))

    def toggle_status_selected_rows(self):
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            return

        status_col = (
            self.base_model._headers.index("status")
            if "status" in self.base_model._headers
            else -1
        )
        if status_col == -1:
            return

        min_view_row = min(index.row() for index in selected_rows)
        target_row = max(0, min_view_row)

        for index in selected_rows:
            source_index = self.proxy_model.mapToSource(index)
            entity = self.base_model._all_data[source_index.row()]
            try:
                current_status = int(getattr(entity, "status", 0))
            except (ValueError, TypeError):
                current_status = 0

            new_status = 1 if current_status == 0 else 0
            if self.controllers.articles.update_status(entity.id, new_status):
                status_index = self.base_model.index(source_index.row(), status_col)
                self.base_model.setData(status_index, new_status)

        self.proxy_model.invalidateFilter()

        if self.proxy_model.rowCount() > 0:
            target_row = min(target_row, self.proxy_model.rowCount() - 1)
            model_index = self.proxy_model.index(target_row, 0)
            if model_index.isValid():
                self.table_view.selectRow(target_row)
                self.table_view.setCurrentIndex(model_index)
                self.table_view.scrollTo(model_index)

    def mark_selected_rows_connected(self):
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            return

        status_col = (
            self.base_model._headers.index("status")
            if "status" in self.base_model._headers
            else -1
        )
        connected_col = (
            self.base_model._headers.index("connected")
            if "connected" in self.base_model._headers
            else -1
        )

        min_view_row = min(index.row() for index in selected_rows)
        target_row = max(0, min_view_row)

        for index in selected_rows:
            source_index = self.proxy_model.mapToSource(index)
            entity = self.base_model._all_data[source_index.row()]
            
            # Update db and update local model data
            if self.controllers.articles.update_connected_and_status(entity.id, 1, 1):
                if status_col != -1:
                    status_index = self.base_model.index(source_index.row(), status_col)
                    self.base_model.setData(status_index, 1)
                if connected_col != -1:
                    connected_index = self.base_model.index(source_index.row(), connected_col)
                    self.base_model.setData(connected_index, 1)

        self.proxy_model.invalidateFilter()

        if self.proxy_model.rowCount() > 0:
            target_row = min(target_row, self.proxy_model.rowCount() - 1)
            model_index = self.proxy_model.index(target_row, 0)
            if model_index.isValid():
                self.table_view.selectRow(target_row)
                self.table_view.setCurrentIndex(model_index)
                self.table_view.scrollTo(model_index)

    def update_pagination_label(self):
        """
        Calculates and updates the UI label to display the current page,
        pages remaining, and active records versus total database records.
        """
        total_pages = max(
            1, (self.total_records + self.page_size - 1) // self.page_size
        )
        pages_left = max(0, total_pages - self.current_page)

        info_text = (
            f"Page {self.current_page} / {total_pages} ({pages_left} pages left) | "
            f"Showing: {self.current_page_records} items (Total DB: {self.total_records})"
        )

        self.lbl_page.setText(info_text)

    def refresh_data(self):
        offset = (self.current_page - 1) * self.page_size

        try:
            self.total_records = self.controllers.articles.get_total_articles_count()
            data = self.controllers.articles.fetch_articles_paginated(
                limit=self.page_size, offset=offset
            )
        except AttributeError:
            all_data = self.controllers.articles.fetch_all_articles()
            self.total_records = len(all_data)
            data = all_data[offset : offset + self.page_size]

        self.load_data(data)
        self.current_page_records = len(data)

        self.update_pagination_label()

        self.btn_prev.setEnabled(self.current_page > 1)
        self.btn_next.setEnabled(self.current_page_records == self.page_size)

        if "article_content" in self.base_model._headers:
            content_idx = self.base_model._headers.index("article_content")
            self.table_view.setColumnWidth(content_idx, 400)
        if "lead_score" in self.base_model._headers:
            score_idx = self.base_model._headers.index("lead_score")
            self.table_view.setColumnWidth(score_idx, 80)
        if "filter_tags" in self.base_model._headers:
            tags_idx = self.base_model._headers.index("filter_tags")
            self.table_view.setColumnWidth(tags_idx, 180)
        if "content_hash" in self.base_model._headers:
            hash_idx = self.base_model._headers.index("content_hash")
            self.table_view.setColumnHidden(hash_idx, True)

    def go_to_prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.refresh_data()

    def go_to_next_page(self):
        self.current_page += 1
        self.refresh_data()

    def handle_double_click(self, index: QModelIndex):
        source_index = self.proxy_model.mapToSource(index)
        col_name = self.base_model._headers[source_index.column()]
        value = str(self.base_model.data(source_index))

        if col_name == "status":
            entity = self.base_model._all_data[source_index.row()]
            try:
                current_status = int(getattr(entity, "status", 0))
            except (ValueError, TypeError):
                current_status = 0

            if current_status == 0:
                new_status = 1
            else:
                new_status = 0
            if self.controllers.articles.update_status(entity.id, new_status):
                self.base_model.setData(source_index, new_status)
                self.proxy_model.invalidateFilter()
            return

        if not value or value == "None":
            return

        if col_name == "author_id":
            QDesktopServices.openUrl(QUrl(f"https://www.facebook.com/{value}"))
        elif col_name == "phone_number":
            QDesktopServices.openUrl(
                QUrl(
                    f"https://www.google.com/search?q=site%3Awww.facebook.com+%22{value}%22"
                )
            )
            # QDesktopServices.openUrl(QUrl(f"https://www.google.com/search?q={value}"))
        elif col_name == "article_url":
            QDesktopServices.openUrl(QUrl(value))

    def show_context_menu(self, position):
        menu = QMenu()
        delete_action = QAction("Delete selected articles", self)
        delete_action.triggered.connect(lambda: self.delete_selected_rows(confirm=True))

        block_action = QAction("Block Author & Phone, then Delete", self)
        block_action.triggered.connect(
            lambda: self.block_entities_and_delete(confirm=True)
        )

        menu.addAction(delete_action)
        menu.addSeparator()
        menu.addAction(block_action)

        menu.exec_(self.table_view.viewport().mapToGlobal(position))

    def delete_selected_rows(self, confirm: bool = True):
        """
        Deletes the currently selected articles from the database and the table model.
        Skips records with a 'status' of 1 (Checked).
        Adjusts the UI focus to the row immediately preceding the deleted selection.
        """
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            return

        min_view_row = min(index.row() for index in selected_rows)
        target_row = max(0, min_view_row)

        valid_source_indices = []
        for index in selected_rows:
            source_index = self.proxy_model.mapToSource(index)
            entity = self.base_model._all_data[source_index.row()]
            try:
                status = int(getattr(entity, "status", 0))
            except (ValueError, TypeError):
                status = 0

            if status == 0:
                valid_source_indices.append(source_index)

        if not valid_source_indices:
            return

        if confirm and len(valid_source_indices) > 1:
            reply = QMessageBox.question(
                self,
                "Confirm Deletion",
                f"Are you sure you want to delete these {len(valid_source_indices)} articles?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        id_col = (
            self.base_model._headers.index("id")
            if "id" in self.base_model._headers
            else 0
        )
        deleted_articles = []
        for source_index in valid_source_indices:
            entity = self.base_model._all_data[source_index.row()]
            deleted_articles.append(entity)

        rows_to_remove = []

        for source_index in valid_source_indices:
            entity_id = self.base_model.data(
                self.base_model.index(source_index.row(), id_col)
            )
            self.controllers.articles.delete_article(str(entity_id))
            rows_to_remove.append(source_index.row())

        if deleted_articles:
            self.undo_stack.append({
                "type": "delete_rows",
                "articles": deleted_articles
            })

        self.base_model.remove_rows(rows_to_remove)

        deleted_count = len(rows_to_remove)
        self.current_page_records -= deleted_count
        self.total_records -= deleted_count
        self.update_pagination_label()

        if self.proxy_model.rowCount() > 0:
            target_row = min(target_row, self.proxy_model.rowCount() - 1)
            model_index = self.proxy_model.index(target_row, 0)

            if model_index.isValid():
                self.table_view.selectRow(target_row)
                self.table_view.setCurrentIndex(model_index)
                self.table_view.scrollTo(model_index)

    def block_entities_and_delete(self, confirm: bool = True):
        """
        Blocks authors and phone numbers associated with selected articles by adding
        them to the blacklist, then deletes all related articles from the system.

        Skips articles with a status of 1 (Checked). After deletion, updates the
        UI focus to the row previously above the deleted items.

        Args:
            confirm (bool): Whether to show a confirmation dialog before proceeding.
        """
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            return

        # Determine the target row for UI focus after deletion
        min_view_row = min(index.row() for index in selected_rows)
        target_row = max(0, min_view_row)

        valid_source_indices = []
        for index in selected_rows:
            source_index = self.proxy_model.mapToSource(index)
            entity = self.base_model._all_data[source_index.row()]
            try:
                status = int(getattr(entity, "status", 0))
            except (ValueError, TypeError):
                status = 0

            if status == 0:
                valid_source_indices.append(source_index)

        if not valid_source_indices:
            return

        if confirm:
            reply = QMessageBox.question(
                self,
                "Confirm Block & Mass Delete",
                f"Move {len(valid_source_indices)} entities to Blacklist and DELETE ALL their related posts from the system?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        uid_col = self.base_model._headers.index("author_id")
        phone_col = self.base_model._headers.index("phone_number")

        authors_to_block = set()
        phones_to_block = set()

        for source_index in valid_source_indices:
            author_id = str(
                self.base_model.data(self.base_model.index(source_index.row(), uid_col))
            ).strip()
            phone_number = str(
                self.base_model.data(
                    self.base_model.index(source_index.row(), phone_col)
                )
            ).strip()

            if author_id and author_id.lower() != "none":
                authors_to_block.add(author_id)
            if phone_number and phone_number.lower() != "none":
                for p in phone_number.split(","):
                    p_clean = p.strip()
                    if p_clean:
                        phones_to_block.add(p_clean)

        added_authors = []
        added_phones = []
        added_to_blacklist = False
        
        for uid in authors_to_block:
            success, msg = self.controllers.blacklists.add_author(uid)
            if success:
                added_authors.append(uid)
                added_to_blacklist = True

        for phone in phones_to_block:
            success, msg = self.controllers.blacklists.add_phone(phone)
            if success:
                added_phones.append(phone)
                added_to_blacklist = True

        deleted_articles = []
        if authors_to_block or phones_to_block:
            deleted_count, deleted_articles = (
                self.controllers.articles.delete_articles_by_authors_and_phones(
                    list(authors_to_block), list(phones_to_block)
                )
            )
            print(f"Cleaned up {deleted_count} posts from Database.")

        if deleted_articles or added_authors or added_phones:
            self.undo_stack.append({
                "type": "block_and_delete",
                "articles": deleted_articles,
                "added_authors": added_authors,
                "added_phones": added_phones
            })

        self.refresh_data()

        if self.proxy_model.rowCount() > 0:
            target_row = min(target_row, self.proxy_model.rowCount() - 1)
            model_index = self.proxy_model.index(target_row, 0)

            if model_index.isValid():
                self.table_view.selectRow(target_row)
                self.table_view.setCurrentIndex(model_index)
                self.table_view.scrollTo(model_index)

        if added_to_blacklist:
            self.blacklist_updated.emit()

    def undo_last_deletion(self):
        """
        Undoes the most recent deletion event (LIFO).
        """
        if not self.undo_stack:
            return

        event = self.undo_stack.pop()
        event_type = event.get("type")
        articles = event.get("articles", [])

        for article in articles:
            self.controllers.articles.restore_deleted_article(article.id)

        if event_type == "block_and_delete":
            added_authors = event.get("added_authors", [])
            added_phones = event.get("added_phones", [])

            for author in added_authors:
                self.controllers.blacklists.remove_author(author)

            for phone in added_phones:
                self.controllers.blacklists.remove_phone(phone)

            if added_authors or added_phones:
                self.blacklist_updated.emit()

        self.refresh_data()

        # Try to select the first restored row to give visual feedback
        if articles:
            target_id = articles[0].id
            id_col = (
                self.base_model._headers.index("id")
                if "id" in self.base_model._headers
                else 0
            )
            for row in range(self.base_model.rowCount()):
                idx = self.base_model.index(row, id_col)
                if str(self.base_model.data(idx)) == str(target_id):
                    proxy_idx = self.proxy_model.mapFromSource(
                        self.base_model.index(row, 0)
                    )
                    if proxy_idx.isValid():
                        self.table_view.selectRow(proxy_idx.row())
                        self.table_view.setCurrentIndex(proxy_idx)
                        self.table_view.scrollTo(proxy_idx)
                    break


class BlacklistPhoneTab(BaseDataTab):
    """
    Tab for managing blacklisted phone numbers.
    """

    def __init__(self, controller_manager: ControllerManager, parent=None):
        """
        Initializes the blacklist phone tab with an input field for manual blocking.

        Args:
            controller_manager (ControllerManager): Shared controller instance.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(controller_manager, parent)

        self.input_layout = QHBoxLayout()
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Enter phone number to block...")
        self.btn_add_phone = QPushButton("Add to Blacklist")
        self.btn_add_phone.clicked.connect(self.handle_add_phone)
        self.input_layout.addWidget(self.phone_input)
        self.input_layout.addWidget(self.btn_add_phone)
        self.layout.insertLayout(0, self.input_layout)

        self.filter_layout.addWidget(QLabel("Filter:"))
        self.add_filter("phone_number", "Search Phone...")
        self.refresh_data()

    def handle_add_phone(self):
        """
        Processes the phone number from the input field and adds it to the blacklist.
        """
        phone_text = self.phone_input.text().strip()
        if not phone_text:
            return

        success, message = self.controllers.blacklists.add_phone(phone_text)
        if success:
            self.phone_input.clear()
            self.refresh_data()
        else:
            QMessageBox.warning(self, "Error", message)

    def refresh_data(self):
        """
        Reloads all blacklisted phone numbers from the database.
        """
        data = self.controllers.blacklists.fetch_all_phones()
        self.load_data(data)

    def delete_selected_rows(self):
        """
        Removes selected phone numbers from the blacklist.
        """
        phone_col_idx = self.base_model._headers.index("phone_number")
        selected_phones = []
        for index in self.table_view.selectionModel().selectedRows():
            source_index = self.proxy_model.mapToSource(index)
            phone = self.base_model.data(
                self.base_model.index(source_index.row(), phone_col_idx)
            )
            selected_phones.append(phone)

        if not selected_phones:
            return

        if len(selected_phones) > 1:
            reply = QMessageBox.question(
                self,
                "Confirm Unblock",
                f"Unblock these {len(selected_phones)} phone numbers?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        for phone in selected_phones:
            self.controllers.blacklists.remove_phone(phone)
        self.refresh_data()


class BlacklistAuthorTab(BaseDataTab):
    """
    Tab for managing blacklisted Facebook Author UIDs.
    """

    def __init__(self, controller_manager: ControllerManager, parent=None):
        """
        Initializes the blacklist author tab with an input field for manual blocking.

        Args:
            controller_manager (ControllerManager): Shared controller instance.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(controller_manager, parent)

        self.input_layout = QHBoxLayout()
        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("Enter author UID to block...")
        self.btn_add_author = QPushButton("Add to Blacklist")
        self.btn_add_author.clicked.connect(self.handle_add_author)
        self.input_layout.addWidget(self.author_input)
        self.input_layout.addWidget(self.btn_add_author)
        self.layout.insertLayout(0, self.input_layout)

        self.filter_layout.addWidget(QLabel("Filter:"))
        self.add_filter("author_id", "Search Author UID...")
        self.refresh_data()

    def handle_add_author(self):
        """
        Processes the author UID from the input field and adds it to the blacklist.
        """
        author_text = self.author_input.text().strip()
        if not author_text:
            return

        success, message = self.controllers.blacklists.add_author(author_text)
        if success:
            self.author_input.clear()
            self.refresh_data()
        else:
            QMessageBox.warning(self, "Error", message)

    def refresh_data(self):
        """
        Reloads all blacklisted author UIDs from the database.
        """
        data = self.controllers.blacklists.fetch_all_authors()
        self.load_data(data)

    def delete_selected_rows(self):
        """
        Removes selected author UIDs from the blacklist.
        """
        uid_col_idx = self.base_model._headers.index("author_id")
        selected_uids = []
        for index in self.table_view.selectionModel().selectedRows():
            source_index = self.proxy_model.mapToSource(index)
            uid = self.base_model.data(
                self.base_model.index(source_index.row(), uid_col_idx)
            )
            selected_uids.append(uid)

        if not selected_uids:
            return

        if len(selected_uids) > 1:
            reply = QMessageBox.question(
                self,
                "Confirm Unblock",
                f"Unblock these {len(selected_uids)} UIDs?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        for uid in selected_uids:
            self.controllers.blacklists.remove_author(uid)
        self.refresh_data()


class MainWindow(QMainWindow):
    """
    Main application window that hosts the Crawler Configuration and Database Manager tabs.
    """

    def __init__(self, controller_manager: ControllerManager):
        """
        Sets up the main window UI and integrates various functional tabs.

        Args:
            controller_manager (ControllerManager): Shared controller manager for the application.
        """
        super().__init__()
        self.controllers = controller_manager

        self.setWindowTitle("Facebook Crawler & Database Manager System")
        self.resize(1200, 800)

        self.main_tabs = QTabWidget()
        self.setCentralWidget(self.main_tabs)

        self.tab_config = QWidget()
        self.ui_config = Ui_CrawlerConfigUI()
        self.ui_config.setupUi(self.tab_config)
        fixed_font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        self.ui_config.log_console.setFont(fixed_font)

        # Rearrange buttons to put btn_start and btn_open_browser side-by-side
        self.ui_config.main_layout.removeWidget(self.ui_config.btn_start)
        self.button_layout = QHBoxLayout()
        self.button_layout.addWidget(self.ui_config.btn_start)

        self.btn_open_browser = QPushButton("🌐 OPEN BROWSER ONLY", self.tab_config)
        self.btn_open_browser.setMinimumSize(0, 50)
        self.btn_open_browser.setStyleSheet(
            "QPushButton { background-color: #2980b9; color: white; font-weight: bold; border-radius: 5px; }\n"
            "QPushButton:disabled { background-color: #7f8c8d; }"
        )
        self.button_layout.addWidget(self.btn_open_browser)
        self.ui_config.main_layout.insertLayout(3, self.button_layout)

        self.main_tabs.addTab(self.tab_config, "⚙️ Crawler Config")

        self.tab_database = QTabWidget()
        self.main_tabs.addTab(self.tab_database, "🗄️ Database Manager")

        self.view_articles = ArticlesTab(self.controllers)
        self.view_bl_phones = BlacklistPhoneTab(self.controllers)
        self.view_bl_authors = BlacklistAuthorTab(self.controllers)

        self.tab_database.addTab(self.view_articles, "📰 Articles")
        self.tab_database.addTab(self.view_bl_phones, "🚫 Blacklist Phones")
        self.tab_database.addTab(self.view_bl_authors, "🚫 Blacklist Authors")

        self.setup_events()

    def setup_events(self):
        """
        Connects UI signals to their respective handler methods.
        """
        self.ui_config.btn_add_udd.clicked.connect(self.add_udd)
        self.ui_config.btn_remove_udd.clicked.connect(self.remove_udd)
        self.ui_config.btn_start.clicked.connect(self.handle_start_click)
        self.btn_open_browser.clicked.connect(self.handle_open_browser_click)

        self.controllers.robot_manager.log_signal.connect(self.update_log)
        self.controllers.robot_manager.finished_signal.connect(self.crawler_finished)

        self.view_articles.blacklist_updated.connect(self.refresh_blacklist_tabs)

    def refresh_blacklist_tabs(self):
        """
        Triggers a data refresh for both phone and author blacklist tabs.
        """
        self.view_bl_phones.refresh_data()
        self.view_bl_authors.refresh_data()

    def add_udd(self):
        """
        Opens a directory dialog to add a new User Data Directory (profile) to the list.
        """
        default_path = os.path.abspath("./bin/profiles/")
        folder = QFileDialog.getExistingDirectory(
            self, "Select Profile Folder", default_path
        )

        if folder:
            items = [
                self.ui_config.list_udd.item(i).text()
                for i in range(self.ui_config.list_udd.count())
            ]
            if folder not in items:
                self.ui_config.list_udd.addItem(folder)
                self.update_thread_count()

    def remove_udd(self):
        """
        Removes selected profiles from the list.
        """
        for item in self.ui_config.list_udd.selectedItems():
            self.ui_config.list_udd.takeItem(self.ui_config.list_udd.row(item))
        self.update_thread_count()

    def update_thread_count(self):
        """
        Updates the thread count label based on the number of profiles added.
        """
        count = self.ui_config.list_udd.count()
        self.ui_config.lbl_thread_count.setText(f"Expected number of threads: {count}")
        color = "#27ae60" if count > 0 else "#e74c3c"
        self.ui_config.lbl_thread_count.setStyleSheet(
            f"font-weight: bold; color: {color};"
        )

    def handle_start_click(self):
        """
        Collects configuration settings from the UI and initiates the crawling process.
        """
        udds = [
            self.ui_config.list_udd.item(i).text()
            for i in range(self.ui_config.list_udd.count())
        ]
        if not udds:
            QMessageBox.warning(self, "Warning", "Please add at least one profile!")
            return

        def parse_keywords(widget):
            raw = widget.toPlainText().replace(",", "\n")
            return [k.strip().lower() for k in raw.split("\n") if k.strip()]

        config = {
            "user_data_dirs": udds,
            "keywords": {
                "positive": parse_keywords(self.ui_config.txt_positive_kw),
                "negative": parse_keywords(self.ui_config.txt_negative_kw),
            },
            "runtime": {
                "groups": self.ui_config.spin_groups.value(),
                "posts": self.ui_config.spin_posts.value(),
                "show_window": self.ui_config.chk_show_window.isChecked(),
            },
        }

        self.ui_config.btn_start.setEnabled(False)
        self.ui_config.btn_start.setText("⏳ SYSTEM RUNNING...")
        self.btn_open_browser.setEnabled(False)

        self.controllers.robot_manager.start_crawling(config)

    def handle_open_browser_click(self):
        """
        Opens the selected user data directories in headless = False browsers
        and waits for them to be closed without performing any crawling.
        """
        udds = [
            self.ui_config.list_udd.item(i).text()
            for i in range(self.ui_config.list_udd.count())
        ]
        if not udds:
            QMessageBox.warning(self, "Warning", "Please add at least one profile!")
            return

        config = {
            "user_data_dirs": udds,
            "keywords": {
                "positive": [],
                "negative": [],
            },
            "runtime": {
                "groups": 0,
                "posts": 0,
                "show_window": True,
            },
            "just_open_browser": True,
        }

        self.ui_config.btn_start.setEnabled(False)
        self.btn_open_browser.setEnabled(False)
        self.btn_open_browser.setText("⏳ BROWSERS OPENED...")

        self.controllers.robot_manager.start_crawling(config)

    def update_log(self, message: str):
        """
        Appends a log message to the console and scrolls to the bottom.

        Args:
            message (str): Log message content.
        """
        if self.ui_config.log_console:
            self.ui_config.log_console.appendPlainText(message)
            scrollbar = self.ui_config.log_console.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())

    def crawler_finished(self):
        """
        Handles UI state updates once the crawler has finished all tasks.
        """
        self.ui_config.btn_start.setEnabled(True)
        self.ui_config.btn_start.setText("🚀 START CRAWLING SYSTEM")
        self.btn_open_browser.setEnabled(True)
        self.btn_open_browser.setText("🌐 OPEN BROWSER ONLY")
        self.view_articles.refresh_data()
