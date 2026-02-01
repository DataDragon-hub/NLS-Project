import asyncio
import whisper

from ..helpers.config import WHISPER_MODEL, WHISPER_DEVICE
from ..utils.log_utils import setup_logger

logger = setup_logger()
_whisper_model = None


def _load_whisper_model():
    """
    Lazily load the Whisper model once and reuse it.
    """
    global _whisper_model
    if _whisper_model is None:
        device = WHISPER_DEVICE
        if device == "auto":
            import torch

            device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Whisper model '{WHISPER_MODEL}' on device '{device}'")
        _whisper_model = whisper.load_model(WHISPER_MODEL, device=device)
    return _whisper_model


async def transcribe_file(audio_path: str, word_timestamps: bool = True) -> dict:
    """
    Run Whisper transcription in a thread to avoid blocking the event loop.
    Returns the full Whisper result dict.
    """
    model = await asyncio.to_thread(_load_whisper_model)

    def run():
        logger.info(f"Whisper transcribing: {audio_path}")
        return model.transcribe(
            str(audio_path),
            word_timestamps=word_timestamps,
            verbose=False,
            language="en"
        )

    return await asyncio.to_thread(run)
