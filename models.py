from dataclasses import dataclass
from typing import Optional
from datetime import date

@dataclass
class Category:
    id: Optional[int]
    name: str

@dataclass
class Task:
    id: Optional[int]
    title: str
    description: Optional[str]
    due_date: Optional[str]  # ISO format: YYYY-MM-DD
    priority: int  # 0: Low, 1: Medium, 2: High
    category_id: int
    is_completed: bool = False

@dataclass
class Question:
    id: Optional[int]
    task_id: int
    text: str
