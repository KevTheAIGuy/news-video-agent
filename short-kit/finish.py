"""Finish a short from its native HyperFrames render.
1) Every scene-cut frame is replaced by the frame after it: the native render can show a mixed state on a cut
   frame (outgoing video lingering or incoming video missing). The cut stays on time and the audio stream is
   copied unchanged.
2) Measure the delivered file (frames, size, loudness of the encoded audio) and write check.json.
3) Copy it to the delivery folder: --deliver, else SHORTS_DELIVERY_DIR, else "<repo>/Final Videos". Nothing is posted.
Usage: python short-kit/finish.py <slug|project-dir> <native.mp4> "<Title> - final.mp4" [--deliver DIR]"""
import argparse, hashlib, json, os, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, os.path.join(ROOT, "scripts"))
import _env; _env.load()  # repo-root .env (RVM_MODEL, SHORTS_DELIVERY_DIR)
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("native"); ap.add_argument("name")
ap.add_argument("--deliver", default=os.environ.get("SHORTS_DELIVERY_DIR") or os.path.join(ROOT, "Final Videos"))
a = ap.parse_args()
HERE = a.project if os.path.isdir(a.project) else os.path.join(ROOT, "projects", a.project)
native = a.native if os.path.isabs(a.native) else os.path.join(HERE, a.native)
tl = json.load(open(os.path.join(HERE, "timeline.json")))
plan_p = os.path.join(HERE, "plan.json")
FPS = int(json.load(open(plan_p)).get("fps", 30)) if os.path.exists(plan_p) else 30
cuts = [round(s["start"] * FPS) for s in tl["scenes"]][1:]
out = os.path.join(HERE, a.name)
if cuts:
    en = "+".join(f"between(t,{(f - .3) / FPS:.6f},{(f + .3) / FPS:.6f})" for f in cuts)
    graph = f"[0:v]split[a][b];[b]trim=start_frame=1,setpts=PTS-STARTPTS[adv];[a][adv]overlay=enable='{en}':eof_action=pass,format=yuv420p[v]"
else:
    graph = "[0:v]format=yuv420p[v]"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", native, "-filter_complex", graph, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "16",
                "-preset", "medium", "-r", str(FPS), "-c:a", "copy", "-movflags", "+faststart", out], check=True)
p = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
    "stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels:format=duration,size", "-of", "json", out]).decode())
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"): m.rindex("}") + 1])
sha = hashlib.sha256(open(out, "rb").read()).hexdigest()
os.makedirs(a.deliver, exist_ok=True)
dst = os.path.join(a.deliver, a.name)
shutil.copy2(out, dst)
check = {"file": a.name, "delivered_to": dst, "sha256": sha, "probe": p, "encoded_audio": {"lufs": j["input_i"], "true_peak": j["input_tp"], "lra": j["input_lra"]},
         "replaced_cut_frames": cuts, "rule": "each cut frame takes the frame after it; no clock shift; AAC packets copied unchanged",
         "copy_matches": hashlib.sha256(open(dst, "rb").read()).hexdigest() == sha}
json.dump(check, open(os.path.join(HERE, "check.json"), "w"), indent=1)
v = [s for s in p["streams"] if s["codec_name"] == "h264"][0]
print(f'{a.name}: {v["width"]}x{v["height"]} {v["r_frame_rate"]} {v["nb_frames"]} frames, {float(p["format"]["duration"]):.3f}s, '
      f'{int(p["format"]["size"]) / 1e6:.1f} MB | audio {j["input_i"]} LUFS, TP {j["input_tp"]} | cut frames {cuts} | delivered {dst} | copy ok {check["copy_matches"]}')
