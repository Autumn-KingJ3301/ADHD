# May 🌸

> "I hope happiness May reach to everyone facing ADHD. You are not alone."

May is an intelligent, voice-first productivity assistant designed specifically for minds that work differently. It is a core component of **MARS** (an intent-based computer system), built to bridge the gap between intention and action.

---

## 🧠 What is ADHD?

ADHD (Attention-Deficit/Hyperactivity Disorder) is a neurodevelopmental condition that affects the brain's executive functions. For many, it's not just "being distracted"—it's a constant battle with:

- **Executive Dysfunction:** Difficulty starting tasks, even when they are important.
- **Decision Paralysis:** Feeling overwhelmed by too many choices or steps.
- **Time Blindness:** Losing track of time or struggling to estimate how long a task will take.
- **Mundane Friction:** The small, "boring" administrative steps of life that feel like mountains.

---

## ✨ About May

May isn't just another task manager; she is an **ADHD Productivity Coach**. 

Instead of a static list of chores, May turns your life into a series of **Quests**. She uses advanced AI (OpenAI or Ollama) to:
- **Simplify Intent:** Just speak to May. She listens to your messy thoughts and structures them into clear, actionable tasks.
- **Spark Engagement:** Every task is reframed as a stimulating challenge or "Quest" to trigger the dopamine-driven interest system common in ADHD brains.
- **Reinforce Identity:** May provides identity-reinforcing praise, celebrating the person you are becoming, not just the box you checked.

---

## 🚀 The Vision: Part of MARS

May was built as a foundational piece of **MARS**—an **Intent-Based Computer**.

The philosophy behind MARS is simple: **Automate the mundane so the user is only left with thinking.**

Most technology today adds "digital friction"—notifications to manage, fields to fill, and menus to navigate. MARS aims to remove that friction. By understanding human intent through natural language, May handles the "how" so you can focus on the "what" and the "why."

---

## 🛠 Features

- **Voice-First Interaction:** Powered by OpenAI's Whisper for local, high-accuracy transcription.
- **Swappable AI Brain:** Choose between local privacy with **Ollama** or high-performance intelligence with **OpenAI**.
- **ADHD-Friendly UI:** A minimalist, aesthetic interface that reduces cognitive load.
- **Smart Categorization:** Automatically organizes tasks into categories based on your existing habits.

---

## ⚙️ Configuration

May is designed to be flexible. You can configure your preferred AI provider in `config.py`:

```python
# Options: "ollama", "openai"
AI_PROVIDER = "openai"

# OpenAI Configuration
OPENAI_API_KEY = "your-key-here"

# Ollama Configuration
OLLAMA_MODEL = "gemma2"
```

---

## 🔨 Development & Compilation

May is built with **Python 3.14**, **PyQt6**, and **PyTorch**.

To compile into a standalone macOS App:
```bash
pyinstaller --windowed --name "May" --add-data "ui:ui" --collect-all whisper --collect-all torch main.py
```

---

*May you find the focus you seek and the peace you deserve.*
I couldn't write it myself so asked AI to write it. If you don't have anyone that you can talk to or feel better about what you're feeling, don't worry you are not alone.d
