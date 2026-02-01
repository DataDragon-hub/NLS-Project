import asyncio
import os
from pathlib import Path

import numpy as np
import wavio

from ..services.asr_service import transcribe_file
from ..services.tts_service import text_to_speech
from ..utils.log_utils import setup_logger
from .dialogue_state import DialogueState
from .dialogue_manager import handle

logger = setup_logger()


def record_audio(filename: str = "input.wav", duration: float = 5.0, fs: int = 16000) -> Path:
    """
    Microphone mode (LOCAL ONLY).
    sounddevice import is inside the function so Docker won't crash on import.
    """
    import sounddevice as sd  

    logger.info(f"Recording {duration} seconds of audio...")
    frames = int(duration * fs)
    audio = sd.rec(frames, samplerate=fs, channels=1, dtype="int16")
    sd.wait()
    wavio.write(filename, audio, fs, sampwidth=2)
    logger.info(f"Saved recording to {filename}")
    return Path(filename)


def play_audio(filename: str | Path):
    """
    Speaker playback (LOCAL ONLY).
    """
    import sounddevice as sd  

    logger.info(f"Playing audio from {filename}")
    wav = wavio.read(str(filename))
    data = wav.data.astype(np.int16)
    sd.play(data, wav.rate)
    sd.wait()


def ensure_file_exists(path: str | Path):
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Expected file not found: {p.resolve()}")
    return p


async def run_turn(state: DialogueState, input_path: Path, docker_mode: bool) -> DialogueState:
    result = await transcribe_file(str(input_path))
    user_text = result.get("text", "").strip()
    logger.info(f"User said: {user_text!r}")

    if not user_text:
        reply = "Sorry, I didn't catch that. Please repeat."
        tts_path = await text_to_speech(reply)

        if docker_mode:
            logger.info(f"[DOCKER MODE] TTS saved to: {tts_path}")
        else:
            play_audio(tts_path)
        return state

    if user_text.lower() in {"stop", "quit", "exit"}:
        reply = "Goodbye."
        tts_path = await text_to_speech(reply)
        if docker_mode:
            logger.info(f"[DOCKER MODE] TTS saved to: {tts_path}")
        else:
            play_audio(tts_path)
        raise SystemExit

    reply, state = handle(user_text, state)
    logger.info(f"Assistant reply: {reply}")

    tts_path = await text_to_speech(reply)

    if docker_mode:
       
        logger.info(f"[DOCKER MODE] TTS saved to: {tts_path}")
    else:
        play_audio(tts_path)

    return state


async def main():
    state = DialogueState()
    docker_mode = os.getenv("DOCKER_MODE", "0").strip() in {"1", "true", "True", "yes", "YES"}

    if docker_mode:
        logger.info("Running in DOCKER MODE (no microphone/speaker).")
        input_wav = ensure_file_exists("input.wav")
        state = await run_turn(state, input_wav, docker_mode=True)
        logger.info("Done (one turn).")
        return

    logger.info("Voice assistant started (LOCAL MODE). Say 'stop' to quit.")
    while True:
        input("Press ENTER to record...")
        input_path = record_audio()
        state = await run_turn(state, input_path, docker_mode=False)


if __name__ == "__main__":
    asyncio.run(main())
