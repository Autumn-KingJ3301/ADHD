from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit, 
    QComboBox, QDateEdit, QPushButton, QLabel, QFormLayout
)
from PyQt6.QtCore import QDate
from models import Task, Category
from typing import List, Optional

class TaskDialog(QDialog):
    def __init__(self, categories: List[Category], task: Optional[Task] = None, parent=None):
        super().__init__(parent)
        self.categories = categories
        self.task = task
        self.setWindowTitle("Add Task" if task is None else "Edit Task")
        self.setMinimumWidth(400)
        
        self.setup_ui()
        if task:
            self.load_task_data(task)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.title_edit = QLineEdit()
        form_layout.addRow("Title:", self.title_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(100)
        form_layout.addRow("Description:", self.description_edit)

        self.category_combo = QComboBox()
        for cat in self.categories:
            self.category_combo.addItem(cat.name, cat.id)
        form_layout.addRow("Category:", self.category_combo)

        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Low", "Medium", "High"])
        form_layout.addRow("Priority:", self.priority_combo)

        self.due_date_edit = QDateEdit()
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Due Date:", self.due_date_edit)

        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self.accept)
        self.save_button.setDefault(True)
        
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)
        layout.addLayout(button_layout)

    def load_task_data(self, task: Task):
        self.title_edit.setText(task.title)
        self.description_edit.setPlainText(task.description or "")
        
        # Set category
        index = self.category_combo.findData(task.category_id)
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
            
        self.priority_combo.setCurrentIndex(task.priority)
        
        if task.due_date:
            self.due_date_edit.setDate(QDate.fromString(task.due_date, "yyyy-MM-dd"))

    def get_task_data(self) -> Task:
        return Task(
            id=self.task.id if self.task else None,
            title=self.title_edit.text(),
            description=self.description_edit.toPlainText(),
            due_date=self.due_date_edit.date().toString("yyyy-MM-dd"),
            priority=self.priority_combo.currentIndex(),
            category_id=self.category_combo.currentData(),
            is_completed=self.task.is_completed if self.task else False
        )
