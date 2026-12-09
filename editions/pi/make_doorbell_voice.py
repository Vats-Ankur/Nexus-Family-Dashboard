"""Record the sentence spoken after the doorbell chime, with Piper (open-source neural voices, runs offline).

Needs: pip install piper-tts, and ffmpeg on the PATH.
Usage: python editions/pi/make_doorbell_voice.py ["Someone is at the door."] [voice]     ->  core/audio/doorbell.mp3

The default voice is en_GB-alba-medium (a British woman); others are listed at github.com/OHF-Voice/piper1-gpl.
The voice model (about 60 MB) is downloaded once into cache/piper/.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "cache" / "piper"


def main():
    text = sys.argv[1] if len(sys.argv) > 1 else "Someone is at the door."
    voice = sys.argv[2] if len(sys.argv) > 2 else "en_GB-alba-medium"
    MODELS.mkdir(parents=True, exist_ok=True)
    if not (MODELS / f"{voice}.onnx").exists():
        subprocess.run([sys.executable, "-m", "piper.download_voices", voice], cwd=MODELS, check=True)
    wav, out = MODELS / "doorbell.wav", ROOT / "core" / "audio" / "doorbell.mp3"
    subprocess.run([sys.executable, "-m", "piper", "-m", str(MODELS / f"{voice}.onnx"), "--sentence-silence", "0.2", "-f", str(wav)],
                   input=text.encode("utf-8"), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-14:TP=-1.5,apad=pad_dur=0.25",
                    "-ar", "44100", "-b:a", "128k", str(out)], check=True)
    wav.unlink()
    print(f"{out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB  ({voice})")


if __name__ == "__main__":
    main()
