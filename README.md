# NLS Voice Assistant (Docker + Web UI)
   
# Source code: https://github.com/DataDragon-hub/NLS-Project

This project implements a local, privacy-preserving voice assistant for:
- Weather queries
- Calendar appointment management

The system supports:
- Web-based audio recording (recommended for evaluation)
- Dockerized backend
- Offline ASR (Whisper) and Text-to-Speech
- Formal evaluation scripts (ASR, NLU, task success)

---

## System Overview

### Frontend
- Simple web UI (HTML / JavaScript)
- Records audio in the browser
- Displays transcript, intent, assistant reply, audio output, and logs

### Backend
- Python voice assistant (Dockerized)
- Whisper ASR (CPU)
- Rule-based NLU
- External Weather & Calendar APIs
- pyttsx3 Text-to-Speech

---

## Recommended Setup (Web UI + Docker)

This is the intended evaluation workflow.  
No manual audio file handling is required.

### 1. Start the Backend (Docker)

From the project root:

docker compose up --build

Docker will:
- Build the image
- Start the backend in DOCKER MODE
- Load the Whisper model once
- Start the API server

You should see:

Uvicorn running on http://0.0.0.0:8000 (or) open at http://localhost:8000/

---

### 2. Open the Web UI

Open the provided frontend HTML file in a browser (Chrome recommended).

#### Workflow
1. Click **Start recording**
2. Speak a command
3. Click **Stop & Send**
4. View:
   - Transcript
   - NLU intent + slots
   - Assistant reply
   - Generated WAV output

#### Example Commands

**Weather**
- “What is the weather in Frankfurt tomorrow?”
- “Will it rain there on Saturday?”
- “Is it snowing in Chennai?”

**Calendar**
- “Add an appointment titled Team Meeting tomorrow”
- “When is my next appointment?”
- “Change my appointment to Room 15”
- “Delete that appointment”
- “List all appointments”

---

### 3. Output

- Assistant speech is returned as a WAV file
- Playback is available directly in the UI
- No microphone or speaker access is required inside Docker

---

## Evaluation Scripts

All evaluation scripts are located in:

src/assistant/evaluation/

ASR test data is located in:

audio/


### 1. Activate Virtual Environment (Windows)

.\venv\Scripts\Activate.ps1


### 2. Set PYTHONPATH

From the project root:

$env:PYTHONPATH="$PWD/src"

### 3. Run Evaluations

#### ASR Evaluation (Word Error Rate)
python -m assistant.evaluation.asr_eval


#### Intent Classification Evaluation
python -m assistant.evaluation.intent_eval


#### End-to-End Task Success
python -m assistant.evaluation.task_success_eval

---

## Docker Notes

- Runs in file-based audio mode
- Live microphone/speaker access is disabled
- Fully compliant with course Docker requirements

---

## Local / Development Mode (Optional)

python -m assistant.app.main

---

## Summary for Evaluators

1. Start Docker backend
2. Open web UI
3. Record voice commands
4. View transcript, intent, reply, and audio output
5. Run evaluation scripts
