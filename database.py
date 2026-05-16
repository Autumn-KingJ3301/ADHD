import sqlite3
from models import Task, Category, Question
from typing import List, Optional, Tuple

DB_PATH = "tasks.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Create categories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        
        # Create tasks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT,
                priority INTEGER,
                category_id INTEGER,
                is_completed INTEGER DEFAULT 0,
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        """)

        # Create questions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
            )
        """)
        
        # Add default category "Inbox" if it doesn't exist
        cursor.execute("SELECT id FROM categories WHERE name = 'Inbox'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO categories (name) VALUES ('Inbox')")
        
        conn.commit()

def get_categories() -> List[Category]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM categories")
        return [Category(id=row[0], name=row[1]) for row in cursor.fetchall()]

def add_category(name: str) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()
        return cursor.lastrowid

def delete_category(category_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE category_id = ?", (category_id,))
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()

def get_tasks(category_id: int) -> List[Task]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, description, due_date, priority, category_id, is_completed 
            FROM tasks WHERE category_id = ?
        """, (category_id,))
        return [
            Task(
                id=row[0], title=row[1], description=row[2], 
                due_date=row[3], priority=row[4], category_id=row[5], 
                is_completed=bool(row[6])
            ) for row in cursor.fetchall()
        ]

def add_task(task: Task) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (title, description, due_date, priority, category_id, is_completed)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (task.title, task.description, task.due_date, task.priority, task.category_id, int(task.is_completed)))
        conn.commit()
        return cursor.lastrowid

def update_task(task: Task):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks SET 
                title = ?, 
                description = ?, 
                due_date = ?, 
                priority = ?, 
                category_id = ?, 
                is_completed = ?
            WHERE id = ?
        """, (task.title, task.description, task.due_date, task.priority, task.category_id, int(task.is_completed), task.id))
        conn.commit()

def delete_task(task_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()

def add_question(task_id: int, text: str) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO questions (task_id, text) VALUES (?, ?)", (task_id, text))
        conn.commit()
        return cursor.lastrowid

def get_question_for_task(task_id: int) -> Optional[str]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT text FROM questions WHERE task_id = ?", (task_id,))
        row = cursor.fetchone()
        return row[0] if row else None

def get_active_tasks_with_questions() -> List[Tuple[Task, str]]:
    """Returns a list of incomplete tasks paired with their ADHD questions."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.id, t.title, t.description, t.due_date, t.priority, t.category_id, t.is_completed, q.text
            FROM tasks t
            JOIN questions q ON t.id = q.task_id
            WHERE t.is_completed = 0
        """)
        results = []
        for row in cursor.fetchall():
            task = Task(
                id=row[0], title=row[1], description=row[2], 
                due_date=row[3], priority=row[4], category_id=row[5], 
                is_completed=bool(row[6])
            )
            results.append((task, row[7]))
        return results
