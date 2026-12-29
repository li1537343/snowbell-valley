#!/usr/bin/env python3
"""《听雪钟谷》UE5.9 分主题建设演绎：每个主题白模就地切换成品，来回操作，最后整体呈现。

素材全部来自原 UE5.9 工程真实渲染（Film/theme_frames/、Film/tail_frames/）
与用户提供的 SnowBellValley.mp4 真实特写镜头（Film/extra_shots/）。
配乐《少年 你的剑太重了》30s 高潮段，所有切点对齐实测强起音。
"""
import argparse
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REF_FILM = Path("E:/hy3d/镜湖天阙/film")
sys.path.insert(0, str(REF_FILM))
import film_fullframe as FF

FILM = Path(__file__).resolve().parent
THEMES_DIR = FILM / "theme_frames"
EXTRA_DIR = FILM / "extra_shots"
TAIL_DIR = FILM / "tail_frames"
MUSIC = FILM / "audio" / "music_shaonian.wav"

W, H = 1920, 824
FF.W, FF.H = W, H
FPS = 30
DUR = 30.0

# 强起音：2.08 / 6.28 / 10.58 / 15.85 / 18.80 / 21.45 / 24.09 / 26.74
CUTS = [0.0, 2.082, 6.285, 10.581, 15.852, 18.801, 21.448, 24.095, 26.742, 30.0]

TOPICS = [
    ("01", "峡谷基底",       "t01_canyon"),
    ("02", "雪坡崖壁",       "t02_snow_crag"),
    ("03", "山寺遗迹",       "t03_relic_temples"),
    ("04", "悬梁栈道",       "t04_ascent"),
    ("05", "青铜编钟",       "t05_bells"),
    ("06", "倾倒古钟",       "t06_fallen"),
]

FONT_UI = "C:/Windows/Fonts/msyh.ttc"
FONT_UI_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
BTN_CLAY = (0.821, 0.023)
BTN_FINAL = (0.893, 0.023)
WIPE = 0.30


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
    A = {}
    for _, _, key in TOPICS:
        A[key + "_clay"] = load_rgb(THEMES_DIR / (key + "_clay.png"))
        A[key + "_final"] = load_rgb(THEMES_DIR / (key + "_final.png"))
    A["whole_clay"] = load_rgb(THEMES_DIR / "t07_whole_clay.png")
    A["whole_final"] = load_rgb(THEMES_DIR / "t07_whole_final.png")
    extra = [load_rgb(p) for p in sorted(EXTRA_DIR.glob("e_*.jpg"))]
    A["bells_shot"] = extra[:105]      # 上传视频 0–3.5s 编钟特写
    A["fallen_shot"] = extra[255:]     # 上传视频 8.5–12s 倾倒大钟特写
    A["tail"] = [load_rgb(p) for p in sorted(TAIL_DIR.glob("*.jpg"))]
    return A


def toggle(t, a, b, clay, final, special=False):
    """主题内「白模 → 成品 → 白模 → 成品」来回切换，返回 (画面, 是否成品态, 切换序号)。"""
    d = b - a
    if special:
        # 特写主题：给上传视频的成品镜头留足约 1 秒完整展示，再做一次回切
        clicks = [(a + 0.40, 0.28), (a + 1.65, 0.24), (a + 2.32, 0.30)]
    else:
        clicks = [(a + d * 0.18, WIPE), (a + d * 0.50, WIPE), (a + d * 0.74, WIPE)]
    for k, (c, w) in enumerate(clicks):
        to_final = (k % 2 == 0)
        if t < c:
            return (clay if to_final else final), (not to_final), k
        if t < c + w:
            return (FF.wipe(clay, final, (t - c) / w) if to_final
                    else FF.wipe(final, clay, (t - c) / w)), to_final, k + 1
    return final, True, 3


def ue_chrome(canvas, idx, title, is_final, alpha=1.0):
    """克制的 UE5.9 编辑器界面：顶栏 + 白模/成品切换按钮 + 左下主题标签。"""
    if alpha <= 0.01:
        return canvas
    f_ui = ImageFont.truetype(FONT_UI, 16)
    f_b = ImageFont.truetype(FONT_UI_BOLD, 16)
    f_sm = ImageFont.truetype(FONT_UI, 14)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")
    A = lambda v: int(v * alpha)

    # 顶栏（34px）
    d.rectangle([0, 0, W, 36], fill=(24, 27, 32, A(222)))
    d.rectangle([0, 35, W, 36], fill=(68, 76, 88, A(160)))
    d.rounded_rectangle([14, 8, 32, 26], radius=4, fill=(52, 118, 214, A(255)))
    d.text((40, 8), "Unreal Engine 5.9", font=f_b, fill=(232, 237, 244, A(245)))
    d.text((200, 9), "L_SnowBellValley    /    Perspective    /    " + ("Lit" if is_final else "Unlit"),
           font=f_sm, fill=(158, 168, 182, A(210)))

    # 右上角切换控件：白模 Clay / 成品 Final
    def btn(x0, x1, label, active, accent):
        fill = accent + (A(225),) if active else (44, 49, 58, A(215))
        fg = (255, 255, 255, A(255)) if active else (178, 188, 200, A(230))
        d.rounded_rectangle([x0, 6, x1, 30], radius=5, fill=fill,
                            outline=(130, 142, 158, A(120)), width=1)
        tw = d.textbbox((0, 0), label, font=f_ui)[2]
        d.text((x0 + (x1 - x0 - tw) / 2, 8), label, font=f_ui, fill=fg)

    btn(1516, 1636, "白模 Clay", not is_final, (78, 138, 210))
    btn(1644, 1784, "成品 Final", is_final, (196, 134, 62))

    # 左下主题标牌
    label = "%s  /  %s" % (idx, title)
    tw = d.textbbox((0, 0), label, font=f_b)[2]
    d.rounded_rectangle([44, H - 62, 44 + tw + 30, H - 26], radius=5,
                        fill=(20, 23, 28, A(185)))
    d.rectangle([44, H - 62, 48, H - 26], fill=(92, 168, 236, A(230)) if not is_final
                else (224, 162, 86, A(230)))
    d.text((58, H - 55), label, font=f_b, fill=(236, 240, 246, A(245)))
    return Image.alpha_composite(canvas.convert("RGBA"), ov).convert("RGB")


def draw_ui_cursors(canvas, paths, t):
    """与参考片一致的 0.78 倍小箭头 + 点击波纹；按钮本身已有文字，不叠加角色标签。"""
    active = []
    for p in paths:
        hit = FF.FW.lerp_path(p["points"], t)
        if hit is None:
            continue
        x, y, event = hit
        if not (p["points"][0][0] - 0.22 <= t <= p["points"][-1][0] + 0.22):
            continue
        color = FF.FW.CURSOR_COLORS[p["pen"] % len(FF.FW.CURSOR_COLORS)]
        px, py = int(x * W), int(y * H)
        poly = [(px, py), (px, py + 20), (px + 5, py + 15), (px + 10, py + 24),
                (px + 14, py + 22), (px + 9, py + 13), (px + 16, py + 12)]
        active.append(("poly", poly, color))
        if event == "tap":
            active.append(("ring", (px, py, 9), color))
        for row in p["points"]:
            if len(row) > 3:
                dt = t - row[0]
                if 0.0 <= dt <= 0.34:
                    u = dt / 0.34
                    r = 6 + 16 * FF.smooth(u)
                    active.append(("ripple", (row[1] * W, row[2] * H, r, u), color))
    if not active:
        return canvas
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for kind, data, color in active:
        if kind == "poly":
            ld.polygon(data, fill=(*color, 245), outline=(10, 10, 12, 220))
        elif kind == "ring":
            px, py, r = data
            ld.ellipse([px - r, py - r, px + r, py + r], outline=(*color, 200), width=2)
        elif kind == "ripple":
            px, py, r, u = data
            ld.ellipse([px - r, py - r, px + r, py + r],
                       outline=(*color, int(175 * (1.0 - u))), width=2)
    return Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")


def build_paths():
    """每个切换节拍配一枚小光标：从画面中部移到右上按钮点击一次。"""
    paths = []
    for i, (a, b) in enumerate(zip(CUTS[1:-1], CUTS[2:])):
        d = b - a
        if i >= len(TOPICS):
            break
        special = i >= 4
        clicks = ([0.40, 1.65, 2.32] if special else [d * 0.18, d * 0.50, d * 0.74])
        for k, (off, btn, role) in enumerate(zip(clicks,
                                                 [BTN_FINAL, BTN_CLAY, BTN_FINAL],
                                                 ["切换成品", "切回白模", "切换成品"])):
            c = a + off
            if c + 0.28 > b - 0.02:
                continue
            paths.append(dict(role=role, pen=(i + k) % 6, points=[
                [c - 0.42, 0.66, 0.50],
                [c, btn[0], btn[1], "tap"],
                [c + 0.26, btn[0], btn[1]],
            ]))
    # 最终整体场景：一键切换成品
    a, b = CUTS[7], CUTS[8]
    c = a + 0.95
    paths.append(dict(role="整体成品", pen=2, points=[
        [c - 0.48, 0.62, 0.48], [c, BTN_FINAL[0], BTN_FINAL[1], "tap"],
        [c + 0.30, BTN_FINAL[0], BTN_FINAL[1]],
    ]))
    return paths


def frame_at(t, A, slogan, paths):
    seg = next(i for i in range(len(CUTS) - 1) if CUTS[i] <= t < CUTS[i + 1])
    a, b = CUTS[seg], CUTS[seg + 1]
    u = (t - a) / max(1e-6, b - a)

    if seg == 0:
        # 片头：UE5.9 视口内白模 ↔ 成品中线对半擦除
        canvas = FF.wipe(A["whole_clay"], A["whole_final"], 0.12 + 0.76 * FF.smooth(u))
        canvas = ue_chrome(canvas, "00", "整体场景 · 初始态", u > 0.5, FF.smooth(t / 0.30))
    elif seg <= 6:
        idx, title, key = TOPICS[seg - 1]
        clay = A[key + "_clay"]
        if key == "t05_bells":
            final = seq_interp(A["bells_shot"], u)
        elif key == "t06_fallen":
            final = seq_interp(A["fallen_shot"], u)
        else:
            final = A[key + "_final"]
        canvas, is_final, _ = toggle(t, a, b, clay, final, special=(seg >= 5))
        canvas = ue_chrome(canvas, idx, title, is_final)
    elif seg == 7:
        # 整体场景建设：全白模 → 一键切换成品 → 短暂停留
        c = a + 0.95
        if t < c:
            canvas = A["whole_clay"]
            is_final = False
        elif t < c + WIPE:
            canvas = FF.wipe(A["whole_clay"], A["whole_final"], (t - c) / WIPE)
            is_final = True
        else:
            canvas = A["whole_final"]
            is_final = True
        canvas = ue_chrome(canvas, "07", "整体场景", is_final)
    else:
        # 片尾：真实 3D 全景推镜巡览独占并缓停定格，界面与光标淡出
        canvas = seq_interp(A["tail"], u, ease_out=0.55, span=b - a)
        if u < 0.10:
            canvas = Image.blend(A["whole_final"], canvas, FF.smooth(u / 0.10))
        if u < 0.18:
            canvas = ue_chrome(canvas, "07", "整体场景", True, 1.0 - FF.smooth(u / 0.18))

    if t < 2.05:
        reveal = FF.smooth(t / 0.46)
        fade_start = max(0.05, 2.05 - 0.38)
        alpha = FF.smooth(t / 0.14) * (1.0 - FF.smooth((t - fade_start) / 0.38))
        if alpha > 0.001 and reveal > 0.001:
            cut = max(1, round(slogan.width * reveal))
            crop = slogan.crop((0, 0, cut, slogan.height))
            crop.putalpha(crop.getchannel("A").point(lambda v: round(v * alpha)))
            canvas = canvas.convert("RGBA")
            canvas.alpha_composite(crop, (56, 54))
            canvas = canvas.convert("RGB")
    return draw_ui_cursors(canvas, paths, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_演绎成片.mp4"))
    ap.add_argument("--stills", action="store_true")
    arg = ap.parse_args()
    A = build()
    slogan = FF.slogan_layer()
    paths = build_paths()
    if arg.stills:
        out = FILM / "themes_preview"
        out.mkdir(exist_ok=True)
        for t in (0.6, 3.0, 4.2, 5.5, 7.2, 9.2, 12.8, 14.5, 17.0, 19.3, 20.3,
                  22.2, 23.2, 25.2, 26.2, 28.0, 29.6):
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
