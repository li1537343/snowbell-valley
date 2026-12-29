#!/usr/bin/env python3
"""《听雪钟谷》鼠标生图版：满屏纯净、单枚小光标点击、单向生成，无按钮无来回切换。

从空场景 → 白模逐件生成 → 材质 → 灯光 → 各主题就地生成成品特写 → 整体推镜定格。
画面全部来自原 UE5.9 工程真实渲染（zero_frames / theme_frames / tail_frames）
与用户提供的 SnowBellValley.mp4 同机位特写（extra_shots）。
配乐《少年 你的剑太重了》30s 高潮段，所有切点与光标点击对齐实测强起音。
"""
import argparse
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

REF_FILM = Path("E:/hy3d/镜湖天阙/film")
sys.path.insert(0, str(REF_FILM))
import film_fullframe as FF

FILM = Path(__file__).resolve().parent
Z = FILM / "zero_frames"
T = FILM / "theme_frames"
TAIL = FILM / "tail_frames"
EXTRA = FILM / "extra_shots"
MUSIC = FILM / "audio" / "music_shaonian.wav"

W, H = 1920, 824
FF.W, FF.H = W, H
FPS = 30
DUR = 30.0
# 强起音：2.082 / 6.285 / 10.581 / 15.852 / 18.801 / 21.448 / 24.095 / 26.742
CUTS = [0.0, 2.082, 6.285, 10.581, 15.852, 18.801, 21.448, 24.095, 26.742, 30.0]

# 主点击：每段 1 枚主光标触发单向生成，落点对准真实构件；画面生成后不回切
# (段号, 标签, 光标笔色, 点击时刻, 归一化落点 x, y, 事件)
CLICKS = [
    (1, "峡谷", 0, 2.45, 0.50, 0.52, "tap"),
    (2, "崖壁", 1, 6.60, 0.52, 0.40, "tap"),
    (3, "悬梁", 2, 10.90, 0.48, 0.66, "tap"),
    (4, "材质", 3, 16.10, 0.50, 0.30, "tap"),
    (5, "天光", 4, 19.10, 0.50, 0.16, "pull"),
    (6, "编钟", 5, 21.85, 0.30, 0.34, "tap"),
    (7, "古钟", 2, 24.50, 0.62, 0.48, "tap"),
    (8, "整体", 4, 27.20, 0.50, 0.30, "pull"),
]
# 辅点击：参考片的多光标协同操作感，落在同主题其他构件上，不触发回退
AUX_CLICKS = [
    (1, "雪坡", 3, 3.60, 0.70, 0.38, "tap"),
    (2, "山寺", 4, 8.40, 0.62, 0.34, "snap"),
    (3, "编钟", 5, 13.20, 0.30, 0.32, "tap"),
    (6, "钟纹", 1, 23.10, 0.42, 0.42, "tap"),
]
WIPE = 0.78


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
    void = load_rgb(Z / "z00_void.png")
    z = {n: load_rgb(Z / (n + ".png")) for n in [
        "z01_canyon", "z02_snow", "z03_crag", "z04_relic", "z05_temples",
        "z06_ascent", "z07_bells_near", "z08_bells_far", "z09_all_clay", "z11_final"]}
    m = np.asarray(load_rgb(Z / "z10_material.png"), dtype=np.float32)
    z["z10_material"] = Image.fromarray(np.clip(m * 1.28 + 18, 0, 255).astype(np.uint8))
    extra = [load_rgb(p) for p in sorted(EXTRA.glob("e_*.jpg"))]
    tail = [load_rgb(p) for p in sorted(TAIL.glob("*.jpg"))]
    return {
        "void": void, **z,
        "bells_clay": load_rgb(T / "t05_bells_clay.png"),
        "fallen_clay": load_rgb(T / "t06_fallen_clay.png"),
        "whole_clay": load_rgb(T / "t07_whole_clay.png"),
        "whole_final": load_rgb(T / "t07_whole_final.png"),
        "bells_shot": extra[:105],     # 上传视频 0–3.5s 编钟特写
        "fallen_shot": extra[255:],    # 上传视频 8.5–12s 雪中倾倒大钟特写
        "tail": tail[:72],             # 全景推镜前段
    }


def build_paths():
    """恢复《镜湖天阙》云海仙雾版的多光标点击：0.78 倍小箭头 + 简短标签 + 点击波纹。"""
    paths = []
    for seg, role, pen, c, x, y, ev in CLICKS + AUX_CLICKS:
        paths.append(dict(role=role, pen=pen, points=[
            [c - 0.46, 0.68 if seg != 6 else 0.72, 0.56],
            [c, x, y, ev],
            [c + 0.30, x, y],
        ]))
    return paths


def reveal(t, click_t, before, after, w=WIPE):
    if t < click_t:
        return before
    if t < click_t + w:
        return FF.wipe(before, after, FF.smooth((t - click_t) / w))
    return after


def frame_at(t, A, slogan, paths):
    seg = next(i for i in range(len(CUTS) - 1) if CUTS[i] <= t < CUTS[i + 1])
    a, b = CUTS[seg], CUTS[seg + 1]
    u = (t - a) / max(1e-6, b - a)
    c = {s: (ct, x, y) for s, _, _, ct, x, y, _ in CLICKS}

    if seg == 0:
        # 片头：同机位全白模 ↔ 全成品中线对半擦除
        canvas = FF.wipe(A["whole_clay"], A["whole_final"], 0.12 + 0.76 * FF.smooth(u))
    elif seg == 1:
        # 鼠标点一下：从空白生成峡谷/雪坡/崖壁白模
        canvas = reveal(t, c[1][0], A["void"], A["z03_crag"])
    elif seg == 2:
        # 鼠标点一下：从崖壁生成山寺遗迹与悬梁栈道白模
        canvas = reveal(t, c[2][0], A["z03_crag"], A["z06_ascent"])
    elif seg == 3:
        # 鼠标点一下：编钟阵列入位，全白模建成
        canvas = reveal(t, c[3][0], A["z06_ascent"], A["z09_all_clay"])
    elif seg == 4:
        # 鼠标点一下：原厂青铜/雪岩材质扫回
        canvas = reveal(t, c[4][0], A["z09_all_clay"], A["z10_material"])
    elif seg == 5:
        # 鼠标点一下：灯光与云海仙雾生成，完整成品
        canvas = reveal(t, c[5][0], A["z10_material"], A["z11_final"])
    elif seg == 6:
        # 编钟白模就地生成：同机位接入上传视频的编钟特写
        after = seq_interp(A["bells_shot"], u)
        canvas = reveal(t, c[6][0], A["bells_clay"], after)
    elif seg == 7:
        # 倾倒古钟白模就地生成：同机位接入上传视频的雪中倒钟特写
        after = seq_interp(A["fallen_shot"], u)
        canvas = reveal(t, c[7][0], A["fallen_clay"], after)
    else:
        # 整体场景白模生成成品，随后切入真实全景推镜并缓停定格
        ct = c[8][0]
        if t < ct + WIPE + 0.35:
            canvas = reveal(t, ct, A["whole_clay"], A["whole_final"])
        else:
            uu = (t - (ct + WIPE + 0.35)) / max(0.01, b - (ct + WIPE + 0.35))
            canvas = seq_interp(A["tail"], uu, ease_out=0.55, span=b - (ct + WIPE + 0.35))
            if uu < 0.14:
                canvas = Image.blend(A["whole_final"], canvas, FF.smooth(uu / 0.14))

    if t < 2.05:
        reveal_p = FF.smooth(t / 0.46)
        fade_start = max(0.05, 2.05 - 0.38)
        alpha = FF.smooth(t / 0.14) * (1.0 - FF.smooth((t - fade_start) / 0.38))
        if alpha > 0.001 and reveal_p > 0.001:
            cut = max(1, round(slogan.width * reveal_p))
            crop = slogan.crop((0, 0, cut, slogan.height))
            crop.putalpha(crop.getchannel("A").point(lambda v: round(v * alpha)))
            canvas = canvas.convert("RGBA")
            canvas.alpha_composite(crop, (56, 46))
            canvas = canvas.convert("RGB")
    return FF.draw_cursors(canvas, paths, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_演绎成片.mp4"))
    ap.add_argument("--stills", action="store_true")
    arg = ap.parse_args()
    A = build()
    slogan = FF.slogan_layer()
    paths = build_paths()
    if arg.stills:
        out = FILM / "mousegen_preview"
        out.mkdir(exist_ok=True)
        for t in (0.6, 2.3, 2.6, 3.5, 6.4, 6.9, 10.7, 11.2, 15.9, 16.4,
                  18.9, 19.4, 21.5, 22.1, 23.4, 24.3, 24.9, 26.0, 27.0, 27.6, 29.5):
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
