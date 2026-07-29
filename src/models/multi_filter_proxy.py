# src/models/mult_filter_proxy.py
from typing import Dict
from PySide6.QtCore import Qt, QSortFilterProxyModel, QModelIndex

class MultiFilterProxyModel(QSortFilterProxyModel):
    """
    A proxy model that allows filtering on multiple columns simultaneously.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filters: Dict[int, str] = {}

    def set_filter(self, column: int, filter_text: str) -> None:
        """
        Sets the filter text for a specific column and triggers a re-filter.
        """
        if filter_text:
            self._filters[column] = filter_text.lower()
        else:
            self._filters.pop(column, None)
            
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        """
        Evaluates whether a row meets all current column filters.
        """
        source_model = self.sourceModel()
        if not source_model:
            return True

        for column, filter_text in self._filters.items():
            index = source_model.index(source_row, column, source_parent)
            data = source_model.data(index, Qt.ItemDataRole.DisplayRole)
            
            if data is None or filter_text not in str(data).lower():
                return False
                
        return True
    