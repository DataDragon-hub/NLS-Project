from __future__ import annotations

import asyncio
from pathlib import Path
import pyttsx3

from ..helpers.config import TTS_OUTPUT_PATH
from ..utils.log_utils import setup_logger

logger = setup_logger()


async def text_to_speech(text: str, output_path: str | Path | None = None) -> Path:
    """
    Convert text to speech using pyttsx3 and save to a WAV file.
    Uses a fresh engine per call (avoids runAndWait() hanging on repeated calls).
    """
    if output_path is None:
        output_path = Path(TTS_OUTPUT_PATH)
    else:
        output_path = Path(output_path)

    def run():
        logger.info(f"TTS (pyttsx3) synthesizing to {output_path}")
        engine = pyttsx3.init()     
        engine.setProperty("rate", 180)
        engine.setProperty("volume", 1.0)
        engine.save_to_file(text, str(output_path))
        engine.runAndWait()
        engine.stop()

    await asyncio.to_thread(run)
    return output_path
