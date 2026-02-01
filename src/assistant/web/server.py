from __future__ import annotations

import io
import logging
import uuid
from pathlib import Path
from typing import Dict, List, Tuple

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from assistant.app.dialogue_manager import handle
from assistant.app.dialogue_state import DialogueState
from assistant.services.asr_service import transcribe_file
from assistant.services.tts_service import text_to_speech
from assistant.services.nlu_service import parse  


LOG_BUFFER: List[str] = []


class BufferHandler(logging.Handler):
    def emit(self, record):
        msg = self.format(record)
        LOG_BUFFER.append(msg)
        if len(LOG_BUFFER) > 300:
            del LOG_BUFFER[:50]


handler = BufferHandler()
handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(name)s - %(message)s", "%H:%M:%S"))

root_logger = logging.getLogger()
root_logger.addHandler(handler)
root_logger.setLevel(logging.INFO)

app = FastAPI(title="NLS Voice Assistant (Web Demo)")

SESSIONS: Dict[str, DialogueState] = {}
HISTORY: Dict[str, List[Tuple[str, str]]] = {}

INDEX_HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>NLS Voice Assistant</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 900px; margin: 24px auto; }
    button { padding: 10px 14px; margin-right: 8px; }
    .box { border: 1px solid #ddd; border-radius: 8px; padding: 12px; margin-top: 12px; }
    pre { white-space: pre-wrap; word-wrap: break-word; }
    .row { display:flex; gap:12px; flex-wrap: wrap; align-items: center; }
    .muted { color:#666; font-size: 0.9em; }
  </style>
</head>
<body>
  <h2>NLS Voice Assistant (Web Demo)</h2>
  <div class="muted">Record in browser → send to Docker backend → get transcript + reply + WAV output</div>

  <div class="row" style="margin-top: 12px;">
    <button id="startBtn">Start recording</button>
    <button id="stopBtn" disabled>Stop & Send</button>
    <button id="newBtn">New session</button>
    <span id="status" class="muted"></span>
  </div>

  <div class="box">
    <b>Transcript</b>
    <pre id="transcript"></pre>
  </div>

  <div class="box">
    <b>NLU (intent + slots)</b>
    <pre id="nlu"></pre>
  </div>

  <div class="box">
    <b>Assistant reply</b>
    <pre id="reply"></pre>
    <audio id="audio" controls></audio>
  </div>

  <div class="box">
    <b>Conversation</b>
    <pre id="history"></pre>
  </div>

<script>
let mediaRecorder;
let chunks = [];
let sessionId = localStorage.getItem("sessionId") || crypto.randomUUID();
localStorage.setItem("sessionId", sessionId);

const startBtn = document.getElementById("startBtn");
const stopBtn  = document.getElementById("stopBtn");
const newBtn   = document.getElementById("newBtn");
const statusEl = document.getElementById("status");
const transcriptEl = document.getElementById("transcript");
const nluEl = document.getElementById("nlu");
const replyEl = document.getElementById("reply");
const historyEl = document.getElementById("history");
const audioEl = document.getElementById("audio");

function setStatus(s) { statusEl.textContent = s; }

newBtn.onclick = () => {
  sessionId = crypto.randomUUID();
  localStorage.setItem("sessionId", sessionId);
  transcriptEl.textContent = "";
  nluEl.textContent = "";
  replyEl.textContent = "";
  historyEl.textContent = "";
  audioEl.src = "";
  setStatus("New session created.");
};

startBtn.onclick = async () => {
  chunks = [];
  setStatus("Requesting microphone permission...");
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

  mediaRecorder = new MediaRecorder(stream);
  mediaRecorder.ondataavailable = e => chunks.push(e.data);

  mediaRecorder.onstop = async () => {
    setStatus("Uploading audio...");
    const blob = new Blob(chunks, { type: "audio/webm" });

    const form = new FormData();
    form.append("audio", blob, "recording.webm");
    form.append("session_id", sessionId);

    const res = await fetch("/api/turn", { method: "POST", body: form });
    const data = await res.json();

    transcriptEl.textContent = data.transcript || "";
    nluEl.textContent = JSON.stringify(data.nlu || {}, null, 2);
    replyEl.textContent = data.reply_text || "";

    historyEl.textContent = (data.history || []).map(
      (t, i) => `Turn ${i+1}\\nUser: ${t.user}\\nAssistant: ${t.assistant}\\n`
    ).join("\\n");

    if (data.audio_url) {
      audioEl.src = data.audio_url + "?t=" + Date.now();
      audioEl.play().catch(() => {});
    }

    setStatus("Done.");
  };

  mediaRecorder.start();
  startBtn.disabled = true;
  stopBtn.disabled = false;
  setStatus("Recording... click Stop & Send.");
};

stopBtn.onclick = () => {
  if (mediaRecorder && mediaRecorder.state !== "inactive") mediaRecorder.stop();
  startBtn.disabled = false;
  stopBtn.disabled = true;
};
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML


@app.post("/api/turn")
async def api_turn(audio: UploadFile = File(...), session_id: str = Form(default="")):
    sid = session_id.strip() or str(uuid.uuid4())

    if sid not in SESSIONS:
        SESSIONS[sid] = DialogueState()
        HISTORY[sid] = []

    tmp_in = Path(f"/tmp/{sid}_in.webm")
    tmp_in.write_bytes(await audio.read())

    asr_result = await transcribe_file(str(tmp_in))
    user_text = (asr_result.get("text") or "").strip()

    if not user_text:
        reply_text = "Sorry, I didn't catch that. Please try again."
        nlu_dbg = {"intent": "none", "slots": {}}
    else:
        nlu_obj = parse(user_text)
        nlu_dbg = {"intent": nlu_obj.intent, "slots": nlu_obj.slots}

        reply_text, SESSIONS[sid] = handle(user_text, SESSIONS[sid])
        HISTORY[sid].append((user_text, reply_text))

    tmp_out = Path(f"/tmp/{sid}_out.wav")
    await text_to_speech(reply_text, output_path=tmp_out)

    history_payload = [{"user": u, "assistant": a} for (u, a) in HISTORY[sid]]

    return JSONResponse({
        "session_id": sid,
        "transcript": user_text,
        "nlu": nlu_dbg,
        "reply_text": reply_text,
        "audio_url": f"/api/audio/{sid}",
        "history": history_payload,
        "logs": LOG_BUFFER[-120:], 
    })


@app.get("/api/audio/{session_id}")
def api_audio(session_id: str):
    wav_path = Path(f"/tmp/{session_id}_out.wav")
    if not wav_path.exists():
        return JSONResponse({"error": "no audio yet"}, status_code=404)

    return StreamingResponse(
        io.BytesIO(wav_path.read_bytes()),
        media_type="audio/wav",
        headers={"Content-Disposition": "inline; filename=tts_output.wav"},
    )
