"""Frame-synchronous transparent cutout of the presenter take with Robust Video Matting (ONNX, local CPU, no
provider call). Writes media/kev.webm: the horizontal band of the 1080x1920 take that holds the presenter
(head to desk), VP9 with alpha, plus media/kev.json (frame count, band, alpha bounds) for build.py.

Model: rvm_mobilenetv3_fp32.onnx from https://github.com/PeterL1n/RobustVideoMatting (release v1.0.0).
Put it at short-kit/models/rvm_mobilenetv3_fp32.onnx or point RVM_MODEL at it. Check the model's license
fits your use before you ship videos made with it.

Usage: python short-kit/matte.py <slug|project-dir> [--src renders/presenter.mp4] [--out media/kev.webm]
       [--band 380 1540] [--fps 25] [--limit N]
The band defaults to plan.json "presenter.band_y", then 380..1540 (a seated, desk-height look). The fps
must match the take: HeyGen returns 25 fps."""
import argparse, json, os, subprocess, time
import numpy as np
import onnxruntime as ort

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, os.path.join(ROOT, "scripts"))
import _env; _env.load()  # repo-root .env (RVM_MODEL, SHORTS_DELIVERY_DIR)
ap = argparse.ArgumentParser(); ap.add_argument("project")
ap.add_argument("--src", default="renders/presenter.mp4"); ap.add_argument("--out", default="media/kev.webm")
ap.add_argument("--band", type=int, nargs=2); ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--limit", type=int, default=0, help="stop after N frames (a quick test)")
ap.add_argument("--threads", type=int, default=6)
a = ap.parse_args()
HERE = a.project if os.path.isdir(a.project) else os.path.join(ROOT, "projects", a.project)
plan_p = os.path.join(HERE, "plan.json")
plan = json.load(open(plan_p, encoding="utf-8")) if os.path.exists(plan_p) else {}
Y0, Y1 = a.band or plan.get("presenter", {}).get("band_y", [380, 1540])
W, H, FPS = 1080, 1920, a.fps
MODEL = os.environ.get("RVM_MODEL") or os.path.join(ROOT, "short-kit", "models", "rvm_mobilenetv3_fp32.onnx")
if not os.path.exists(MODEL):
    raise SystemExit(f"RVM model not found at {MODEL}. Download rvm_mobilenetv3_fp32.onnx from "
                     "https://github.com/PeterL1n/RobustVideoMatting/releases/tag/v1.0.0 into short-kit/models/ or set RVM_MODEL.")
src, out = os.path.join(HERE, a.src), os.path.join(HERE, a.out)
os.makedirs(os.path.dirname(out), exist_ok=True)
tmp = out.replace(".webm", ".building.webm")

opts = ort.SessionOptions(); opts.intra_op_num_threads = a.threads; opts.inter_op_num_threads = 1
model = ort.InferenceSession(MODEL, sess_options=opts, providers=["CPUExecutionProvider"])
inputs = {f"r{i}i": np.zeros((1, 1, 1, 1), np.float32) for i in range(1, 5)}
inputs["downsample_ratio"] = np.array([.25], np.float32)
rgba = np.empty((Y1 - Y0, W, 4), np.uint8)
x0, y0, x1, y1 = W, H, 0, 0
n = 0; t0 = time.time()
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-an", "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", f"{W}x{Y1 - Y0}",
                        "-framerate", str(FPS), "-i", "-", "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "18", "-b:v", "0",
                        "-g", "10", "-deadline", "realtime", "-cpu-used", "6", "-threads", "4", "-row-mt", "1", "-auto-alt-ref", "0", tmp],
                       stdin=subprocess.PIPE)
try:
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) != W * H * 3 or (a.limit and n >= a.limit):
            break
        rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        inputs["src"] = np.ascontiguousarray(rgb.transpose(2, 0, 1)[None], dtype=np.float32) / 255
        fg, alpha, *state = model.run(None, inputs)
        for i, t in enumerate(state, 1):
            inputs[f"r{i}i"] = t
        cov = np.clip((alpha[0, 0, Y0:Y1] - .014) / .974, 0, 1)
        clean = np.rint(fg[0, :, Y0:Y1].transpose(1, 2, 0).clip(0, 1) * 255).astype(np.uint8)
        rgba[:, :, :3] = np.where((cov >= .995)[:, :, None], rgb[Y0:Y1], clean)   # keep the source pixels where fully opaque
        rgba[:, :, 3] = np.rint(cov * 255).astype(np.uint8)
        enc.stdin.write(memoryview(rgba).cast("B"))
        ys, xs = np.where(cov > .5)
        if len(xs):
            x0, y0, x1, y1 = min(x0, xs.min()), min(y0, ys.min()), max(x1, xs.max()), max(y1, ys.max())
        n += 1
        if n % 100 == 0:
            print(n, "frames", round(n / (time.time() - t0), 2), "fps", flush=True)
finally:
    enc.stdin.close(); dec.stdout.close()
dec.wait()
if enc.wait():
    raise SystemExit("ffmpeg failed during matte")
os.replace(tmp, out)
json.dump({"frames": n, "fps": FPS, "size": [W, Y1 - Y0], "band_y": [Y0, Y1],
           "alpha_bounds_in_band": [int(x0), int(y0), int(x1) + 1, int(y1) + 1]}, open(out.replace(".webm", ".json"), "w"), indent=1)
print("OK", out, n, "frames, bounds in band", [int(x0), int(y0), int(x1) + 1, int(y1) + 1])
