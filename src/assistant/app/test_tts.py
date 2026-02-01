import asyncio
from ..services.tts_service import text_to_speech

async def main():
    await text_to_speech("This is a text to speech test.")
    print("TTS synthesis completed. Check tts_output.wav.")

if __name__ == "__main__":
    asyncio.run(main())
