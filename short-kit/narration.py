"""Make the audio the presenter is rendered to: narration.wav = vo.mp3 + a quiet tail (48 kHz mono PCM), and
narration.mp3 re-encoded from that WAV. Upload narration.mp3 to HeyGen, not vo.mp3: a WAV-derived mp3 measured
0 ms lip-sync lag on Avatar 6, while uploading the raw ElevenLabs mp3 measured +23 ms. The tail gives the
presenter a beat to finish the last word and smile before the take ends.
Usage: python short-kit/narration.py <slug|project-dir> [--tail 1.0]"""
import argparse, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--tail", type=float, default=1.0)
a = ap.parse_args()
P = a.project if os.path.isdir(a.project) else os.path.join(ROOT, "projects", a.project)
vo = os.path.join(P, "vo.mp3")
if not os.path.exists(vo):
    raise SystemExit(f"{vo} not found: run python scripts/gen_vo.py <slug> first")
wav, mp3 = os.path.join(P, "narration.wav"), os.path.join(P, "narration.mp3")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vo, "-af", f"apad=pad_dur={a.tail}", "-ar", "48000", "-ac", "1",
                "-c:a", "pcm_s16le", wav], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "192k", mp3], check=True)
d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                   capture_output=True, text=True).stdout.strip()
print(f"OK {wav} and {mp3}: {float(d):.3f} s (vo.mp3 + {a.tail:.1f} s tail)")
