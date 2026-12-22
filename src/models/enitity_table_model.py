from typing import List, Any
from dataclasses import fields, is_dataclass
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QColor, QBrush

class EntityTableModel(QAbstractTableModel):
    """
    A generic table model for displaying lists of dataclass entities in a QTableView.
    Supports in-place deletion, data editing, and custom visual rendering.
    """
    def __init__(self, entities: List[Any] = None, parent=None):
        """
        Initializes the table model with a list of entity data.
        """
        super().__init__(parent)
        self._all_data: List[Any] = entities or []
        self._headers: List[str] = []
        
        if self._all_data and is_dataclass(self._all_data[0]):
            self._headers = [f.name for f in fields(self._all_data[0])]

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """
        Returns the total number of rows in the dataset.
        """
        return len(self._all_data) if not parent.isValid() else 0

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """
        Returns the total number of columns based on entity attributes.
        """
        return len(self._headers) if not parent.isValid() else 0

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """
        Provides data and formatting instructions for the table view cells.
        Safely handles empty database values for the status column.
        """
        if not index.isValid() or not (0 <= index.row() < len(self._all_data)):
            return None

        entity = self._all_data[index.row()]
        field_name = self._headers[index.column()]
        value = getattr(entity, field_name, "")

        if role == Qt.ItemDataRole.DisplayRole:
            if field_name == "status":
                try:
                    status_val = int(value)
                except (ValueError, TypeError):
                    status_val = 0
                return "✅ Checked" if status_val == 1 else "⬜ Unchecked"
            if field_name == "connected":
                try:
                    conn_val = int(value)
                except (ValueError, TypeError):
                    conn_val = 0
                return "🔌 Connected" if conn_val == 1 else "❌ Disconnected"
            return str(value)

        if role == Qt.ItemDataRole.BackgroundRole:
            if field_name == "status":
                try:
                    status_val = int(value)
                except (ValueError, TypeError):
                    status_val = 0
                if status_val == 1:
                    return QBrush(QColor(200, 255, 200))
            elif field_name == "lead_score":
                try:
                    score_val = int(value)
                except (ValueError, TypeError):
                    score_val = 50
                if score_val >= 70:
                    return QBrush(QColor(215, 245, 215))
                if score_val < 40:
                    return QBrush(QColor(255, 225, 210))

        return None
    
    def setData(self, index: QModelIndex, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:
        """
        Updates the internal dataset and notifies attached views of the data change.
        """
        if index.isValid() and role == Qt.ItemDataRole.EditRole:
            entity = self._all_data[index.row()]
            field_name = self._headers[index.column()]
            setattr(entity, field_name, value)
            
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.BackgroundRole])
            return True
        return False

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        """
        Provides formatted header labels for the table view.
        """
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self._headers[section].replace("_", " ").title()
        return None

    def update_data(self, new_entities: List[Any]) -> None:
        """
        Resets the model with a completely new dataset.
        """
        self.beginResetModel()
        self._all_data = new_entities
        if self._all_data and not self._headers and is_dataclass(self._all_data[0]):
            self._headers = [f.name for f in fields(self._all_data[0])]
        self.endResetModel()
    
    def remove_rows(self, row_indices: List[int]) -> None:
        """
        Removes specific rows seamlessly without triggering a full model reset.
        """
        for row in sorted(row_indices, reverse=True):
            if 0 <= row < len(self._all_data):
                self.beginRemoveRows(QModelIndex(), row, row)
                self._all_data.pop(row)
                self.endRemoveRows()