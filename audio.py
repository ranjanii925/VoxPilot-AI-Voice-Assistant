from faster_whisper import WhisperModel
from io import BytesIO

# Load the speech recognition model
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


def convert_voice_to_text(audio_bytes):

    audio_file = BytesIO(audio_bytes)

    segments, info = model.transcribe(
    audio_file,
    language="en",
    beam_size=5,
    vad_filter=True
)
    
    print("Detected Language:", info.language)
    print("Language Probability:", info.language_probability)

    text = " ".join(
        segment.text.strip()
        for segment in segments
    )

    return text.strip()