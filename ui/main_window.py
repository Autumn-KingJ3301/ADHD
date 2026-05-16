from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, 
    QListWidgetItem, QPushButton, QLabel, QFrame, QMessageBox,
    QScrollArea, QSizePolicy, QStackedWidget, QGraphicsOpacityEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup
from PyQt6.QtGui import QFont, QColor
from models import Task, Category
import database as db
import voice_assistant
import threading

class VoiceWorker(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    status = pyqtSignal(str)

    def __init__(self, status_callback):
        super().__init__()
        self.status_callback = status_callback
        self.assistant = None
        self._stop_event = threading.Event()

    def run(self):
        print("VoiceWorker: run() started.", flush=True)
        try:
            # Fetch existing categories
            categories = db.get_categories()
            category_names = [c.name for c in categories]

            # Initialize assistant (loads models)
            self.assistant = voice_assistant.VoiceAssistant(status_callback=self.status.emit)
            
            # Start recording
            self.assistant.start_recording()
            print("VoiceWorker: Recording stream active. Waiting for stop signal...", flush=True)
            
            # Wait until stop is signaled (non-blocking wait with small timeout to allow UI interactions)
            while not self._stop_event.is_set():
                self.msleep(100) 
            
            print("VoiceWorker: Stop signal detected! Processing...", flush=True)
            self.status.emit("Processing audio...")
            
            # Process recording
            audio_file = self.assistant.stop_recording()
            if not audio_file:
                print("VoiceWorker: No audio data captured.", flush=True)
                self.error.emit("No audio data recorded.")
                return

            print("VoiceWorker: Beginning transcription...", flush=True)
            text = self.assistant.transcribe(audio_file)
            if not text:
                print("VoiceWorker: Transcription was empty.", flush=True)
                self.error.emit("No speech detected.")
                return
                
            print(f"VoiceWorker: Transcribed: {text}", flush=True)
            
            # Create Task
            structured_str = self.assistant.get_task_struct_from_ai(text, category_names)
            task = self.assistant.parse_and_create_task(structured_str)
            task_id = db.add_task(task)
            task.id = task_id

            # Generate stimulating ADHD question
            question_text = self.assistant.get_adhd_question_from_ai(task)
            db.add_question(task_id, question_text)
            print("VoiceWorker: Quest successfully created.", flush=True)
            self.finished.emit(task)
        except Exception as e:
            print(f"VoiceWorker: CRITICAL ERROR: {e}", flush=True)
            import traceback
            traceback.print_exc()
            self.error.emit(str(e))

    def stop(self):
        print("VoiceWorker: stop() called from main thread.", flush=True)
        self._stop_event.set()

class PraiseWorker(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, task, question):
        super().__init__()
        self.task = task
        self.question = question

    def run(self):
        try:
            assistant = voice_assistant.VoiceAssistant()
            praise = assistant.get_praise_from_ai(self.task, self.question)
            self.finished.emit(praise)
        except Exception as e:
            self.error.emit(str(e))

class QuestionCardWidget(QFrame):
    praise_requested = pyqtSignal(object) # emits self
    praise_dismissed = pyqtSignal(int)    # emits task_id

    def __init__(self, task: Task, question_text: str, parent=None):
        super().__init__(parent)
        self.task = task
        self.question_text = question_text
        
        # Single opacity effect for all animations on this card
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0.0) # Start transparent for entrance
        
        self.setup_ui()

    def setup_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setLineWidth(1)
        
        priority_colors = {
            2: "#FFEBEE", # High
            1: "#E3F2FD", # Medium
            0: "#F1F8E9"  # Low
        }
        self.bg_color = priority_colors.get(self.task.priority, "white")
        self.update_style(self.bg_color)
        
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)

        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)

        # PAGE 1: QUEST
        self.quest_page = QWidget()
        quest_layout = QVBoxLayout(self.quest_page)
        quest_layout.setContentsMargins(0, 0, 0, 0)

        self.question_label = QLabel(self.question_text)
        self.question_label.setWordWrap(True)
        self.question_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #333;")
        quest_layout.addWidget(self.question_label)

        self.detail_label = QLabel(f"Task: {self.task.title}")
        self.detail_label.setStyleSheet("font-size: 14px; color: #444; font-weight: 500; margin-top: 10px; padding: 10px; background: rgba(255,255,255,0.5); border-radius: 8px;")
        self.detail_label.setWordWrap(True)
        self.detail_label.setVisible(False)
        quest_layout.addWidget(self.detail_label)

        self.hint_label = QLabel("(Click card to reveal details)")
        self.hint_label.setStyleSheet("font-size: 10px; color: #888;")
        quest_layout.addWidget(self.hint_label)

        bottom_layout = QHBoxLayout()
        priority_names = ["Low", "Medium", "High"]
        priority_tag = QLabel(priority_names[self.task.priority].upper())
        priority_tag.setStyleSheet("font-size: 10px; font-weight: bold; color: #555; padding: 2px 5px; border: 1px solid #999; border-radius: 3px;")
        bottom_layout.addWidget(priority_tag)
        bottom_layout.addStretch()

        self.solve_btn = QPushButton("SOLVED! ✨")
        self.solve_btn.setStyleSheet("""
            QPushButton {
                background-color: #34C759;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #2ECC71; }
            QPushButton:pressed { background-color: #27AE60; }
        """)
        self.solve_btn.clicked.connect(lambda: self.praise_requested.emit(self))
        bottom_layout.addWidget(self.solve_btn)
        quest_layout.addLayout(bottom_layout)

        self.stack.addWidget(self.quest_page)

        # PAGE 2: PRAISE
        self.praise_page = QWidget()
        praise_layout = QVBoxLayout(self.praise_page)
        praise_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.praise_label = QLabel("Generating reward...")
        self.praise_label.setWordWrap(True)
        self.praise_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.praise_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #155724; line-height: 1.4;")
        praise_layout.addWidget(self.praise_label)

        self.onward_btn = QPushButton("Onward! 🚀")
        self.onward_btn.setVisible(False)
        self.onward_btn.setStyleSheet("""
            QPushButton {
                background-color: #007AFF;
                color: white;
                border-radius: 10px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
                margin-top: 20px;
            }
            QPushButton:hover { background-color: #3399FF; }
            QPushButton:pressed { background-color: #0056B3; }
        """)
        self.onward_btn.clicked.connect(lambda: self.praise_dismissed.emit(self.task.id))
        praise_layout.addWidget(self.onward_btn)
        
        self.stack.addWidget(self.praise_page)

    def update_style(self, color):
        self.setStyleSheet(f"""
            QuestionCardWidget {{
                background-color: {color};
                border-radius: 20px;
                border: 2px solid rgba(0,0,0,0.05);
            }}
        """)

    def mousePressEvent(self, event):
        if self.stack.currentIndex() == 0:
            is_visible = self.detail_label.isVisible()
            self.detail_label.setVisible(not is_visible)
            self.hint_label.setVisible(is_visible)
        super().mousePressEvent(event)

    def fade_to_page(self, index):
        # Animate the single opacity effect
        self.fade_out = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_out.setDuration(250)
        self.fade_out.setStartValue(1.0)
        self.fade_out.setEndValue(0.0)
        
        self.fade_in = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_in.setDuration(250)
        self.fade_in.setStartValue(0.0)
        self.fade_in.setEndValue(1.0)
        
        self.fade_out.finished.connect(lambda: self.stack.setCurrentIndex(index))
        self.fade_out.finished.connect(self.fade_in.start)
        self.fade_out.start()

    def show_loading_praise(self):
        self.praise_label.setText("Summoning your reward...")
        self.onward_btn.setVisible(False)
        self.update_style("#FFF9C4") # Soft gold
        self.fade_to_page(1)

    def show_final_praise(self, text):
        self.praise_label.setText(text)
        self.onward_btn.setVisible(True)
        self.update_style("#C8E6C9") # Success green

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("May")
        self.resize(600, 800)
        self.setup_ui()
        self.refresh_display()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QVBoxLayout(central_widget)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(10)

        header_layout = QHBoxLayout()
        title = QLabel("May")
        title.setStyleSheet("font-size: 32px; font-weight: bold; color: #1D1D1F;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        self.voice_status = QLabel("")
        self.voice_status.setStyleSheet("color: #007AFF; font-weight: bold;")
        header_layout.addWidget(self.voice_status)
        self.main_layout.addLayout(header_layout)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("background-color: transparent;")
        self.scroll_content = QWidget()
        self.questions_layout = QVBoxLayout(self.scroll_content)
        self.questions_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_area.setWidget(self.scroll_content)
        self.main_layout.addWidget(self.scroll_area)

        footer_layout = QHBoxLayout()
        self.voice_btn = QPushButton("🎤 Ask May")
        self.voice_btn.setStyleSheet("""
            QPushButton {
                padding: 15px;
                background-color: #34C759;
                color: white;
                border-radius: 25px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2ECC71; }
            QPushButton:pressed { background-color: #27AE60; }
        """)
        self.voice_btn.clicked.connect(self.start_voice_recording)
        footer_layout.addWidget(self.voice_btn)
        self.main_layout.addLayout(footer_layout)
        self.setStyleSheet("QMainWindow { background-color: #F5F5F7; }")

    def refresh_display(self):
        # Stop and clear existing animations
        if hasattr(self, 'card_animations') and self.card_animations:
            self.card_animations.stop()
            self.card_animations = None

        for i in reversed(range(self.questions_layout.count())): 
            widget = self.questions_layout.itemAt(i).widget()
            if widget: 
                # Ensure graphics effect is cleared to prevent QPainter issues
                widget.setGraphicsEffect(None)
                widget.setParent(None)

        active_items = db.get_active_tasks_with_questions()
        high = [item for item in active_items if item[0].priority == 2]
        med = [item for item in active_items if item[0].priority == 1]
        low = [item for item in active_items if item[0].priority == 0]

        to_display = []
        to_display.extend(high)
        if len(to_display) < 2: to_display.extend(med[:2-len(to_display)])
        if len(to_display) < 2: to_display.extend(low[:2-len(to_display)])

        if not to_display:
            empty_label = QLabel("All caught up! 🎉\nTalk to May to add more.")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("font-size: 18px; color: #999; margin-top: 50px;")
            self.questions_layout.addWidget(empty_label)
        else:
            self.card_animations = QParallelAnimationGroup()
            for task, question_text in to_display:
                card = QuestionCardWidget(task, question_text)
                card.praise_requested.connect(self.handle_praise_request)
                card.praise_dismissed.connect(self.mark_task_solved)
                self.questions_layout.addWidget(card)
                
                # Entrance animation using the card's existing opacity_effect
                anim = QPropertyAnimation(card.opacity_effect, b"opacity")
                anim.setDuration(500)
                anim.setStartValue(0.0)
                anim.setEndValue(1.0)
                anim.setEasingCurve(QEasingCurve.Type.OutQuad)
                self.card_animations.addAnimation(anim)
            
            self.card_animations.start()

    def handle_praise_request(self, card):
        card.show_loading_praise()
        self.praise_worker = PraiseWorker(card.task, card.question_text)
        self.praise_worker.finished.connect(lambda text: self.on_praise_finished(card, text))
        self.praise_worker.error.connect(lambda err: self.on_praise_error(card, err))
        self.praise_worker.start()

    def on_praise_finished(self, card, praise_text):
        card.show_final_praise(praise_text)

    def on_praise_error(self, card, error):
        print(f"Praise error: {error}")
        self.mark_task_solved(card.task.id)

    def mark_task_solved(self, task_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE tasks SET is_completed = 1 WHERE id = ?", (task_id,))
            conn.commit()
        self.refresh_display()

    def start_voice_recording(self):
        if hasattr(self, 'voice_worker') and self.voice_worker.isRunning():
            self.voice_btn.setText("Processing...")
            self.voice_btn.setEnabled(False)
            self.voice_worker.stop()
            return

        self.voice_btn.setText("🛑 Stop Recording")
        self.voice_btn.setStyleSheet("""
            QPushButton {
                padding: 15px;
                background-color: #FF3B30;
                color: white;
                border-radius: 25px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #FF5C5C; }
            QPushButton:pressed { background-color: #C0392B; }
        """)

        self.voice_worker = VoiceWorker(status_callback=self.voice_status.setText)
        self.voice_worker.status.connect(self.voice_status.setText)
        self.voice_worker.finished.connect(self.on_voice_finished)
        self.voice_worker.error.connect(self.on_voice_error)
        self.voice_worker.start()

    def reset_voice_btn(self):
        self.voice_btn.setText("🎤 Ask May")
        self.voice_btn.setEnabled(True)
        self.voice_btn.setStyleSheet("""
            QPushButton {
                padding: 15px;
                background-color: #34C759;
                color: white;
                border-radius: 25px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2ECC71; }
            QPushButton:pressed { background-color: #27AE60; }
        """)


    def on_voice_finished(self, task):
        self.reset_voice_btn()
        self.voice_status.setText("Task Added!")
        self.refresh_display()
        QTimer.singleShot(3000, lambda: self.voice_status.setText(""))

    def on_voice_error(self, error_msg):
        self.reset_voice_btn()
        self.voice_status.setText("Voice Error")
        QMessageBox.warning(self, "Voice Error", f"Failed to process voice command: {error_msg}")
        self.voice_status.setText("")
