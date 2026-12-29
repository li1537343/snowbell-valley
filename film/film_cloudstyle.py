#!/usr/bin/env python3
"""《听雪钟谷》30s 云海仙雾版同款感觉：真实曲目精准卡点 + 满屏纯净 + 极简单光标点击。

完全沿用《镜湖天阙》film_fullframe.py 的擦除、书法标语、精简光标与音乐卡点方式，
画面全部来自 SnowBellValley 原 UE5.9 工程真实渲染帧。
"""
import sys
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

REF_FILM = Path("E:/hy3d/镜湖天阙/film")
sys.path.insert(0, str(REF_FILM))
import film_fullframe as FF

FILM = Path(__file__).resolve().parent
Z = FILM / "zero_frames"
TAIL = FILM / "tail_frames"
MUSIC = FILM / "audio" / "music_shaonian.wav"

W, H = 1920, 824
FF.W, FF.H = W, H
FPS = 30
DUR = 30.0
# 对齐《少年 你的剑太重了》20–50s 段的实测强起音：2.08 / 6.28 / 10.58 / 15.85 / 18.80 / 21.45 / 24.09 / 26.74
CUTS = [0.0, 2.082, 6.285, 10.581, 15.852, 18.801, 21.448, 24.095, 26.742, 30.0]

# 与《镜湖天阙》云海仙雾版一致的精简交互：每段 1 个光标、单次点击、落点对准真实构件
CLEAN_PATHS = [
    ("峡谷", 0, [[2.08, 0.50, 0.52], [2.45, 0.50, 0.52, "tap"], [3.60, 0.50, 0.52]]),
    ("崖壁", 1, [[3.90, 0.72, 0.30], [4.55, 0.72, 0.30, "tap"], [5.60, 0.72, 0.30]]),
    ("山寺", 2, [[5.80, 0.52, 0.40], [6.28, 0.52, 0.40, "snap"], [7.20, 0.52, 0.40]]),
    ("编钟", 3, [[7.45, 0.30, 0.32], [8.26, 0.30, 0.32, "tap"], [8.93, 0.30, 0.32]]),
    ("悬梁", 4, [[8.70, 0.22, 0.20], [9.21, 0.22, 0.20, "tap"], [10.40, 0.22, 0.20]]),
    ("青岩", 5, [[10.90, 0.48, 0.66], [13.55, 0.48, 0.66, "tap"], [15.20, 0.48, 0.66]]),
    ("铜锈", 0, [[13.60, 0.72, 0.28], [15.85, 0.72, 0.28, "pull"], [17.50, 0.72, 0.28]]),
    ("天光", 1, [[16.30, 0.50, 0.14], [18.80, 0.50, 0.16, "pull"], [19.30, 0.50, 0.17]]),
]


def load_rgb(p):
    im = Image.open(p).convert("RGB")
    return im if im.size == (W, H) else im.resize((W, H), Image.Resampling.LANCZOS)


def seq_interp(payload, u, ease_out=0.0, span=1.0):
    uu = u
    if ease_out > 0.0 and u > 1.0 - ease_out / span:
        t0 = 1.0 - ease_out / span
        uu = t0 + (1.0 - t0) * FF.smooth((u - t0) / (1.0 - t0))
    pos = uu * (len(payload) - 1)
    i0 = min(len(payload) - 1, int(pos))
    i1 = min(len(payload) - 1, i0 + 1)
    frac = pos - i0
    return payload[i0] if (i0 == i1 or frac < 0.02) else Image.blend(payload[i0], payload[i1], frac)


def build():
    clay = load_rgb(Z / "z09_all_clay.png")
    final = load_rgb(Z / "z11_final.png")
    # 材质帧原灯光仅 0.45，适度提亮为「无雾但有材质」的中间态，避免擦除时黑白割裂
    m = np.asarray(load_rgb(Z / "z10_material.png"), dtype=np.float32)
    mat = Image.fromarray(np.clip(m * 1.28 + 18, 0, 255).astype(np.uint8))
    void = load_rgb(Z / "z00_void.png")
    build_seq = [void] + [load_rgb(Z / (n + ".png")) for n in [
        "z01_canyon", "z02_snow", "z03_crag", "z04_relic",
        "z05_temples", "z06_ascent", "z07_bells_near", "z08_bells_far", "z09_all_clay"]]
    tail = [load_rgb(p) for p in sorted(TAIL.glob("*.jpg"))]
    split = int(len(tail) * 0.36)
    # SnowBellValley.mp4 的三段真实镜头：0–3.5s 编钟特写 / 3.5–8.5s 全景 / 8.5–12s 倾倒大钟特写
    extra = [load_rgb(p) for p in sorted((FILM / "extra_shots").glob("e_*.jpg"))]
    return {
        "clay": clay, "final": final, "mat": mat,
        "build1": build_seq[:6],   # 空场景 → 峡谷/雪坡/崖壁/遗迹/山寺
        "build2": build_seq[5:],   # 山寺 → 悬梁/近钟/远钟/全白模
        "tail_a": tail[:split + 1],          # 全景推镜前段
        "tail_b": tail[split:split + 72],    # 全景推镜续段（与上段连续）
        "extra_a": extra[:105],              # 编钟特写
        "extra_c": extra[255:],              # 雪中倾倒大钟特写
    }


def frame_at(t, A, slogan, paths, slogan_end=2.05):
    seg = next(i for i in range(len(CUTS) - 1) if CUTS[i] <= t < CUTS[i + 1])
    a, b = CUTS[seg], CUTS[seg + 1]
    u = (t - a) / max(1e-6, b - a)

    if seg == 0:
        # 片头：同机位全白模 ↔ 全成品中线对半擦除
        canvas = FF.wipe(A["clay"], A["final"], 0.12 + 0.76 * FF.smooth(u))
    elif seg == 1:
        # 白模起形：按节拍逐件出现
        idx = min(len(A["build1"]) - 1, int(u * len(A["build1"])))
        canvas = A["build1"][idx]
    elif seg == 2:
        # 逐件落位：悬梁、编钟阵列依次入位
        idx = min(len(A["build2"]) - 1, int(u * len(A["build2"])))
        canvas = A["build2"][idx]
    elif seg == 3:
        # 材质回灌：分三拍把原厂青铜/雪岩材质逐组扫回
        k = min(2, int(u * 3))
        local = FF.smooth((u * 3.0) - k)
        lo, hi = k / 3.0, (k + 1) / 3.0
        # 从上一组终点推进到下一组终点
        start = 0.0 if k == 0 else lo
        p = start + (hi - start) * local
        canvas = FF.wipe(A["clay"], A["mat"], p)
    elif seg == 4:
        # 灯光起雾：无雾暗材质擦除到完整成品
        canvas = FF.wipe(A["mat"], A["final"], FF.smooth(u))
    elif seg == 5:
        # 真实 3D 全景推镜前段，帧间线性插值 30fps；开头与固定机位柔和衔接
        canvas = seq_interp(A["tail_a"], u)
        if u < 0.09:
            canvas = Image.blend(A["final"], canvas, FF.smooth(u / 0.09))
    elif seg == 6:
        # 编钟特写：来自 SnowBellValley.mp4 0–3.5s，卡 21.448s 强拍切入
        canvas = seq_interp(A["extra_a"], u)
    elif seg == 7:
        # 回到钟谷全景推镜，卡 24.095s 强拍切入，与前段全景连续
        canvas = seq_interp(A["tail_b"], u)
    else:
        # 片尾：雪中倾倒大钟特写，卡 26.742s 强拍切入并缓停定格，无回退、无擦除
        canvas = seq_interp(A["extra_c"], u, ease_out=0.55, span=b - a)

    if t < slogan_end:
        reveal = FF.smooth(t / 0.46)
        fade_start = max(0.05, slogan_end - 0.38)
        alpha = FF.smooth(t / 0.14) * (1.0 - FF.smooth((t - fade_start) / 0.38))
        if alpha > 0.001 and reveal > 0.001:
            cut = max(1, round(slogan.width * reveal))
            crop = slogan.crop((0, 0, cut, slogan.height))
            crop.putalpha(crop.getchannel("A").point(lambda v: round(v * alpha)))
            canvas = canvas.convert("RGBA")
            canvas.alpha_composite(crop, (56, 46))
            canvas = canvas.convert("RGB")
    return FF.draw_cursors(canvas, paths, t)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_演绎成片.mp4"))
    ap.add_argument("--stills", action="store_true")
    arg = ap.parse_args()
    A = build()
    slogan = FF.slogan_layer()
    paths = [dict(role=tag, pen=pen, points=[list(r) for r in pts])
             for tag, pen, pts in CLEAN_PATHS]
    if arg.stills:
        out = FILM / "cloud_preview"
        out.mkdir(exist_ok=True)
        for t in (0.2, 1.2, 2.6, 3.3, 4.6, 6.4, 8.2, 9.8, 11.7, 14.0, 17.0, 19.2, 23.0, 26.5, 29.5):
            frame_at(t, A, slogan, paths).save(out / ("t_%04.1f.png" % t))
        print("STILLS_OK", out)
        return
    out = Path(arg.out)
    total = round(DUR * FPS)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "pipe:0",
           "-i", str(MUSIC), "-map", "0:v", "-map", "1:a:0", "-t", str(DUR),
           "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-threads", "8", "-preset", "veryfast", "-crf", "15",
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", str(out)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for n in range(total):
            p.stdin.write(frame_at(n / FPS, A, slogan, paths).tobytes())
            if n % 150 == 0:
                print("composed", n, flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
    print("DONE", out, out.stat().st_size, "FRAMES", total)


if __name__ == "__main__":
    main()
