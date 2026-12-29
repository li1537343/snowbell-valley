#!/usr/bin/env python3
"""《听雪钟谷》原 UE5 工程「从 0 空场景 → 逐件落位 → 材质 → 灯光 → 完整画面」多光标演绎成片。

全屏仅呈现原工程真实渲染视口与参考视频风格的多枚鼠标光标：
移动轨迹、点击波纹、黄色框选轮廓；不绘制侧栏、标题卡、网格或字幕条。
"""
import argparse
import math
import subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FILM = Path(__file__).resolve().parent
Z = FILM / "zero_frames"
MUSIC = FILM / "audio" / "music_from_zero.wav"
FPS = 24
W, H = 1920, 824
VOID = 24
STEP = 40
LIGHT = 56
HOLD = 144
TOTAL = VOID + 10 * STEP + LIGHT + HOLD  # 624 帧 = 26.0s

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/simsun.ttc",
]
FONT_PATH = next((p for p in FONT_CANDIDATES if Path(p).exists()), None)

ORANGE = (255, 77, 26)
YELLOW = (255, 214, 70)
WHITE = (250, 250, 250)
CREAM = (245, 217, 184)


def smootherstep(u):
    if isinstance(u, np.ndarray):
        u = np.clip(u, 0.0, 1.0)
    else:
        u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)


def edge_mask(cur, prev):
    """两阶段差异区域的稀疏轮廓，近似 UE 选中新落位物体的黄色描边。"""
    diff = np.max(np.abs(cur - prev), axis=2) > 20.0
    m = Image.fromarray((diff * 255).astype(np.uint8))
    dil = np.asarray(m.filter(ImageFilter.MaxFilter(3))) > 0
    ero = np.asarray(m.filter(ImageFilter.MinFilter(3))) > 0
    edge = dil & (~ero)
    edge[1::2, :] = False
    return edge


def draw_arrow(d, x, y, scale=1.0, alpha=255):
    pts = [(0, 0), (0, 25), (6, 19), (11, 30), (15, 28), (10, 17), (18, 17)]
    ang = math.radians(-12)
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for px, py in pts:
        rx = px * ca - py * sa
        ry = px * sa + py * ca
        out.append((x + rx * scale, y + ry * scale))
    d.polygon(out, fill=(255, 255, 255, alpha), outline=(20, 20, 20, alpha), width=2)


def draw_cursor(ov, x, y, label, color, alpha=1.0, click_phase=-1.0, font=None):
    d = ImageDraw.Draw(ov, "RGBA")
    a = int(255 * alpha)
    if a <= 0:
        return
    scale = 1.0 - 0.18 * math.exp(-((click_phase * 8.0) ** 2)) if click_phase >= 0 else 1.0
    if 0.0 <= click_phase <= 0.55:
        p = click_phase / 0.55
        r = 14 + 46 * smootherstep(p)
        ga = int(150 * (1.0 - p) * alpha)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 100, 24, max(0, ga // 3)))
        d.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55],
                  outline=(255, 140, 40, ga), width=3)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 90, 20, ga))
    draw_arrow(d, x, y, scale, a)
    if label:
        tw = d.textbbox((0, 0), label, font=font)[2]
        pw, ph = tw + 20, 28
        bx, by = x + 12, y + 24
        d.rounded_rectangle([bx, by, bx + pw, by + ph], radius=5,
                            fill=(color[0], color[1], color[2], a))
        fg = (255, 255, 255, a) if color == ORANGE else (25, 25, 25, a)
        d.text((bx + 10, by + 3), label, font=font, fill=fg)


def bezier(p0, p1, p2, u):
    v = 1.0 - u
    return (v * v * p0[0] + 2 * v * u * p1[0] + u * u * p2[0],
            v * v * p0[1] + 2 * v * u * p1[1] + u * u * p2[1])


# 10 个累计落位阶段：每步从上一帧柔和「刷出」新增构件，配多枚光标点击
# 光标：(起点, 控制点, 终点, 标签, 颜色, 点击比例)
ZERO_CFGS = [
    {"img": "z01_canyon", "cursors": [
        ((520, 660), (660, 560), (820, 470), "峡谷基底", ORANGE, 0.34),
        ((1300, 620), (1180, 540), (1060, 470), "谷底", YELLOW, 0.60),
    ]},
    {"img": "z02_snow", "cursors": [
        ((640, 580), (760, 500), (880, 430), "雪坡", WHITE, 0.40),
        ((1360, 300), (1260, 350), (1160, 400), "积雪", CREAM, 0.64),
    ]},
    {"img": "z03_crag", "cursors": [
        ((340, 400), (440, 450), (540, 500), "崖壁", YELLOW, 0.38),
        ((1480, 200), (1380, 270), (1280, 340), "危岩", ORANGE, 0.56),
        ((980, 220), (1020, 290), (1060, 350), "山脊", WHITE, 0.72),
    ]},
    {"img": "z04_relic", "cursors": [
        ((400, 300), (480, 350), (560, 400), "遗迹", ORANGE, 0.42),
        ((1200, 560), (1120, 500), (1040, 450), "石阶", CREAM, 0.64),
    ]},
    {"img": "z05_temples", "cursors": [
        ((920, 240), (960, 300), (1000, 360), "山寺", ORANGE, 0.40),
        ((660, 480), (730, 440), (800, 410), "楼阁", YELLOW, 0.58),
        ((1420, 380), (1340, 400), (1260, 420), "飞檐", WHITE, 0.74),
    ]},
    {"img": "z06_ascent", "cursors": [
        ((260, 220), (360, 270), (460, 320), "悬梁", CREAM, 0.36),
        ((1520, 180), (1420, 250), (1320, 310), "栈道", WHITE, 0.56),
        ((1140, 440), (1080, 400), (1020, 360), "吊索", YELLOW, 0.72),
    ]},
    {"img": "z07_bells_near", "cursors": [
        ((360, 320), (450, 350), (540, 380), "青铜编钟", ORANGE, 0.40),
        ((1300, 240), (1220, 280), (1140, 320), "钟架", YELLOW, 0.62),
    ]},
    {"img": "z08_bells_far", "cursors": [
        ((240, 260), (340, 300), (440, 340), "远钟阵列", CREAM, 0.38),
        ((1560, 240), (1460, 280), (1360, 320), "钟列", WHITE, 0.58),
        ((920, 180), (960, 230), (1000, 280), "悬钟", YELLOW, 0.74),
    ]},
    {"img": "z09_all_clay", "cursors": [
        ((300, 420), (400, 460), (500, 500), "渡口", YELLOW, 0.36),
        ((1600, 480), (1480, 460), (1360, 440), "风雪", WHITE, 0.56),
        ((960, 640), (940, 580), (920, 520), "场景落位", ORANGE, 0.74),
    ]},
    {"img": "z10_material", "cursors": [
        ((620, 400), (700, 430), (790, 460), "铜锈", ORANGE, 0.34),
        ((1080, 280), (1020, 340), (960, 400), "落雪", WHITE, 0.52),
        ((1380, 560), (1300, 520), (1220, 480), "材质", YELLOW, 0.68),
    ]},
]


def make_field():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return 0.70 * (xx / (W - 1)) + 0.30 * (yy / (H - 1))


def reveal_img(prev, cur, u, field, band=0.32):
    """新构件沿斜向羽化扫光从无到有浮现，不硬切。"""
    if u >= 0.999:
        return cur.astype(np.uint8)
    p = float(smootherstep(u))
    threshold = -band + p * (1.0 + 2.0 * band)
    alpha = smootherstep((threshold - field) / band)[..., None]
    return np.clip(prev * (1.0 - alpha) + cur * alpha, 0, 255).astype(np.uint8)


def zoom_center(img_arr, scale):
    """成品全景极缓推进，保持与逐件落位同一机位。"""
    if scale <= 1.0001:
        return Image.fromarray(img_arr.astype(np.uint8))
    nw, nh = int(W * scale), int(H * scale)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    big = Image.fromarray(img_arr.astype(np.uint8)).resize((nw, nh), Image.Resampling.BILINEAR)
    return big.crop((x0, y0, x0 + W, y0 + H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_从零呈现.mp4"))
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()

    font = ImageFont.truetype(FONT_PATH, 20) if FONT_PATH else ImageFont.load_default()
    field = make_field()

    # 预加载 12 张真实渲染帧
    frames = {}
    for name in ["z00_void"] + [c["img"] for c in ZERO_CFGS] + ["z11_final"]:
        frames[name] = load(Z / (name + ".png"))
    void = frames["z00_void"]
    final = frames["z11_final"]

    edges = []
    for k, cfg in enumerate(ZERO_CFGS):
        prev = frames["z00_void"] if k == 0 else frames[ZERO_CFGS[k - 1]["img"]]
        edges.append(edge_mask(frames[cfg["img"]], prev))

    def frame_at(g):
        # 1) 空场景 0：光标移动并点击，场景从 0 开始
        if g < VOID:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            u = g / float(VOID - 1)
            a = smootherstep(g / 5.0) * (1.0 - smootherstep((g - (VOID - 6)) / 6.0))
            x, y = bezier((860, 560), (920, 490), (980, 430), smootherstep(min(1.0, u / 0.58)))
            draw_cursor(ov, x, y, "新建场景", ORANGE, a,
                        (u - 0.58) / 0.55 if u >= 0.58 else -1.0, font)
            return Image.alpha_composite(Image.fromarray(void.astype(np.uint8)).convert("RGBA"), ov).convert("RGB")

        # 2) 10 个累计落位阶段（含材质）
        if g < VOID + 10 * STEP:
            k = (g - VOID) // STEP
            i = (g - VOID) % STEP
            u = i / float(STEP - 1)
            cfg = ZERO_CFGS[k]
            prev = void if k == 0 else frames[ZERO_CFGS[k - 1]["img"]]
            cur = frames[cfg["img"]]
            arr = reveal_img(prev, cur, u, field, band=0.34 if k < 9 else 0.42)
            im = Image.fromarray(arr)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            edge = edges[k]
            earliest = min(c[5] for c in cfg["cursors"])
            ea = smootherstep((u - earliest) / 0.09) * (1.0 - smootherstep((u - (earliest + 0.30)) / 0.14))
            if ea > 0.02:
                oa = np.asarray(ov, dtype=np.uint8).copy()
                oa[edge, 0] = 255
                oa[edge, 1] = 208
                oa[edge, 2] = 45
                oa[edge, 3] = int(105 * ea)
                ov = Image.fromarray(oa, "RGBA")
            c_alpha = smootherstep(i / 5.0) * (1.0 - smootherstep((i - (STEP - 6)) / 6.0))
            for p0, p1, p2, label, color, ct in cfg["cursors"]:
                mu = smootherstep(min(1.0, u / max(0.01, ct)))
                x, y = bezier(p0, p1, p2, mu)
                cp = (u - ct) / 0.55 if u >= ct else -1.0
                draw_cursor(ov, x, y, label, color, c_alpha, cp, font)
            return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

        # 3) 灯光显影到完整成品
        if g < VOID + 10 * STEP + LIGHT:
            i = g - (VOID + 10 * STEP)
            u = i / float(LIGHT - 1)
            arr = reveal_img(frames["z10_material"], final, u, field, band=0.45)
            im = Image.fromarray(arr)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            c_alpha = smootherstep(i / 6.0) * (1.0 - smootherstep((i - (LIGHT - 9)) / 9.0))
            for p0, p1, p2, label, color, ct in [
                ((1180, 150), (1100, 220), (1020, 290), "灯光", WHITE, 0.32),
                ((760, 460), (820, 420), (880, 390), "雾谷", YELLOW, 0.50),
                ((1460, 380), (1380, 420), (1300, 460), "侧逆光", CREAM, 0.68),
            ]:
                mu = smootherstep(min(1.0, u / max(0.01, ct)))
                x, y = bezier(p0, p1, p2, mu)
                cp = (u - ct) / 0.55 if u >= ct else -1.0
                draw_cursor(ov, x, y, label, color, c_alpha, cp, font)
            return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

        # 4) 完整成品全景缓缓推进并停留，光标淡出
        t = g - (VOID + 10 * STEP + LIGHT)
        u = t / float(HOLD - 1)
        im = zoom_center(final, 1.0 + 0.026 * smootherstep(u))
        if t < 24:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            a = smootherstep(t / 6.0) * (1.0 - smootherstep((t - 12) / 12.0))
            x, y = bezier((980, 520), (940, 480), (900, 450), smootherstep(min(1.0, t / 12.0)))
            draw_cursor(ov, x, y, "成品", ORANGE, a, (u - 0.35) / 0.55 if u >= 0.35 else -1.0, font)
            return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
        return im

    if args.preview:
        out = FILM / "zero_preview"
        out.mkdir(exist_ok=True)
        marks = [0, 12, 23, 32, 60, 100, 140, 180, 220, 260, 300, 340, 380,
                 420, 460, 500, 530, 560, 590, 623]
        for g in marks:
            if g < TOTAL:
                frame_at(g).save(out / ("g%04d.png" % g))
                print("preview", g, "t=%.2fs" % (g / FPS))
        return

    out = Path(args.out)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "%dx%d" % (W, H),
        "-framerate", str(FPS), "-i", "-",
        "-i", str(MUSIC),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart", str(out),
    ]
    proc = sp.Popen(cmd, stdin=sp.PIPE)
    try:
        for g in range(TOTAL):
            proc.stdin.write(np.asarray(frame_at(g), dtype=np.uint8).tobytes())
            if g % 60 == 0:
                print("composed", g, flush=True)
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit("ffmpeg failed: %d" % rc)
    print("written", out, out.stat().st_size)


if __name__ == "__main__":
    main()
