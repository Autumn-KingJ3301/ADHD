import os
import tempfile
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
import whisper
import requests
import database as db
import config
from models import Task
from typing import Optional
import queue
import sys

# Global cache for the Whisper model
_whisper_model_cache = {}

class VoiceAssistant:
    def __init__(self, model_name: str = "base", status_callback=None):
        self.status_callback = status_callback
        self.ai_provider = config.AI_PROVIDER
        self.sample_rate = 16000
        self.audio_queue = queue.Queue()
        self.is_recording = False
        self.stream = None
        
        if model_name not in _whisper_model_cache:
            if self.status_callback:
                self.status_callback(f"Loading Whisper ({model_name})...")
            print(f"VoiceAssistant: Loading Whisper model '{model_name}'...", flush=True)
            _whisper_model_cache[model_name] = whisper.load_model(model_name)
        
        self.stt_model = _whisper_model_cache[model_name]

    def _generate_ai_response(self, prompt: str, status_msg: str) -> str:
        """Generic method to generate response from the configured AI provider."""
        if self.status_callback:
            self.status_callback(status_msg)

        if self.ai_provider == "openai":
            return self._generate_openai_response(prompt)
        else:
            return self._generate_ollama_response(prompt)

    def _generate_ollama_response(self, prompt: str) -> str:
        """Calls Ollama API."""
        print(f"VoiceAssistant: Prompting Ollama ({config.OLLAMA_MODEL})...", flush=True)
        try:
            response = requests.post(config.OLLAMA_BASE_URL, json={
                "model": config.OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            }, timeout=60)
            response.raise_for_status()
            res = response.json().get('response', '').strip()
            return res
        except Exception as e:
            print(f"VoiceAssistant: Ollama error: {e}", flush=True)
            raise Exception(f"Ollama error: {e}")

    def _generate_openai_response(self, prompt: str) -> str:
        """Calls OpenAI API via requests."""
        print(f"VoiceAssistant: Prompting OpenAI ({config.OPENAI_MODEL})...", flush=True)
        try:
            headers = {
                "Authorization": f"Bearer {config.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": config.OPENAI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7
            }
            response = requests.post("https://api.openai.com/v1/chat/completions", 
                                   headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            res = response.json()['choices'][0]['message']['content'].strip()
            return res
        except Exception as e:
            print(f"VoiceAssistant: OpenAI error: {e}", flush=True)
            if response.status_code == 401:
                raise Exception("OpenAI Error: Invalid API Key. Please check config.py")
            raise Exception(f"OpenAI error: {e}")

    def start_recording(self):
        """Starts recording audio in a background stream."""
        print("VoiceAssistant: start_recording() called.", flush=True)
        self.audio_queue = queue.Queue()
        self.is_recording = True
        
        def callback(indata, frames, time, status):
            if status:
                print(f"VoiceAssistant: Stream status: {status}", file=sys.stderr, flush=True)
            self.audio_queue.put(indata.copy())

        try:
            self.stream = sd.InputStream(samplerate=self.sample_rate, channels=1, callback=callback)
            self.stream.start()
            if self.status_callback:
                self.status_callback("Recording... Speak now!")
            print("VoiceAssistant: Stream started successfully.", flush=True)
        except Exception as e:
            print(f"VoiceAssistant: Failed to start stream: {e}", flush=True)
            raise e

    def stop_recording(self) -> Optional[str]:
        """Stops recording and saves to a temp file. Returns path or None."""
        print("VoiceAssistant: stop_recording() requested.", flush=True)
        self.is_recording = False
        
        if self.stream:
            print("VoiceAssistant: Closing stream...", flush=True)
            try:
                self.stream.stop()
                self.stream.close()
            except Exception as e:
                print(f"VoiceAssistant: Error closing stream: {e}", flush=True)
            self.stream = None
        
        # Collect all data from queue
        recording_data = []
        while not self.audio_queue.empty():
            recording_data.append(self.audio_queue.get())
        
        print(f"VoiceAssistant: Captured {len(recording_data)} chunks.", flush=True)
        
        if not recording_data:
            print("VoiceAssistant: No chunks captured!", flush=True)
            return None

        try:
            audio_data = np.concatenate(recording_data, axis=0)
            temp_dir = tempfile.gettempdir()
            temp_path = os.path.join(temp_dir, f"voice_{int(os.getpid())}.wav")
            write(temp_path, self.sample_rate, audio_data)
            print(f"VoiceAssistant: Audio saved to {temp_path}", flush=True)
            return temp_path
        except Exception as e:
            print(f"VoiceAssistant: Error saving audio file: {e}", flush=True)
            return None

    def transcribe(self, audio_path: str) -> str:
        """Transcribes audio file to text using Whisper."""
        if self.status_callback:
            self.status_callback("Transcribing...")
        print("VoiceAssistant: Transcribing...", flush=True)
        result = self.stt_model.transcribe(audio_path)
        text = result["text"].strip()
        print(f"VoiceAssistant: Recognized: {text}", flush=True)
        return text

    def get_task_struct_from_ai(self, text: str, existing_categories: list[str]) -> str:
        """Prompts AI to structure the task."""
        from datetime import datetime
        now = datetime.now()
        current_time_str = now.strftime("%A, %B %d, %Y %I:%M %p")
        categories_str = ", ".join(existing_categories) if existing_categories else "None"

        prompt = f"""
Convert the following voice command into a task.
CONTEXT: 
- Current date/time: {current_time_str}
- Existing categories: {categories_str}

Output STRICTLY in this format using '|' as delimiter:
Title | Description | Category Name | Priority (0 for Low, 1 for Medium, 2 for High) | Due Date (YYYY-MM-DD or empty)

Instructions:
1. Title: Short summary.
2. Description: Additional details.
3. Category: 
   - Choose from existing: {categories_str}
   - Or create a new concise one.
4. Priority: 0, 1, or 2.
5. Due Date: YYYY-MM-DD.
6. DO NOT output any extra text, only the pipe-separated string.

Voice command: "{text}"
"""
        res = self._generate_ai_response(prompt, f"Prompting {self.ai_provider}...")
        print(f"VoiceAssistant: {self.ai_provider} response: {res}", flush=True)
        return res

    def get_adhd_question_from_ai(self, task: Task) -> str:
        """Generates a stimulating ADHD-friendly question for a given task."""
        priority_map = {0: "Low", 1: "Medium", 2: "High"}
        
        prompt = f"""
You are May, an ADHD productivity coach. Your goal is to turn a boring task into an irresistible challenge.
Use Novelty, Challenge, Urgency, or Competition.

TASK DETAILS:
- Title: {task.title}
- Description: {task.description or "None"}
- Priority: {priority_map.get(task.priority, "Medium")}

OUTPUT:
Create a single, very short, and engaging question (under 1 sentences).
DO NOT output any extra text, only the question.
"""
        res = self._generate_ai_response(prompt, "Forging your quest...")
        print(f"VoiceAssistant: Quest question: {res}", flush=True)
        return res

    def get_praise_from_ai(self, task: Task, question: str) -> str:
        """Generates a positive identity-reinforcing praise message."""
        prompt = f"""
You are May, a motivational coach for ADHD. They just completed a "Quest".
Short (1-2 sentences), highly positive message reinforcing their identity as capable and productive.
Task: {task.title}
Question: {question}

DO NOT output any extra text, only the praise message.
"""
        res = self._generate_ai_response(prompt, "Generating praise...")
        print(f"VoiceAssistant: Praise message: {res}", flush=True)
        return res

    def parse_and_create_task(self, structured_str: str) -> Task:
        """Parses the pipe-separated string and creates a Task object."""
        print(f"VoiceAssistant: Parsing: {structured_str}", flush=True)
        parts = [p.strip() for p in structured_str.split('|')]
        if len(parts) < 5: parts.extend([''] * (5 - len(parts)))
        title = parts[0] if parts[0] else "New Task"
        description = parts[1]
        category_name = parts[2] if parts[2] else "Inbox"
        try:
            priority = int(parts[3])
            if priority not in [0, 1, 2]: priority = 1
        except: priority = 1
        due_date = parts[4] if parts[4] else None

        categories = db.get_categories()
        category = next((c for c in categories if c.name.lower() == category_name.lower()), None)
        if not category: category_id = db.add_category(category_name)
        else: category_id = category.id

        return Task(id=None, title=title, description=description, due_date=due_date, 
                   priority=priority, category_id=category_id, is_completed=False)

def process_voice_command():
    assistant = VoiceAssistant()
    assistant.start_recording()
    import time
    time.sleep(5)
    audio_file = assistant.stop_recording()
    text = assistant.transcribe(audio_file)
    return text
