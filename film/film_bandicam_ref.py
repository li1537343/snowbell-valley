#!/usr/bin/env python3
"""《听雪钟谷》完全参照 bandicam 2026-12-26 18-32-36-952 - Trim.mp4 的复刻版。

22.75s / 24fps / 1920x1080：成品快切 → 黑底大标题 → 8 段 UE5.9 编辑器建设流程
（左栏英文/中文主题 + 递增数字 + 右侧 Details 面板 + 6 枚彩色光标点击 + 底部字幕）
→ 渲染 logo → 倒钟特写成品。
画面全部来自原 UE5.9 工程真实渲染与用户提供的 SnowBellValley.mp4 同机位特写。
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
Z = FILM / "zero_frames"
T = FILM / "theme_frames"
TAIL = FILM / "tail_frames"
EXTRA = FILM / "extra_shots"
MUSIC = FILM / "audio" / "music_shaonian_ref.wav"

W, H = 1920, 1080
FPS = 24
DUR = 22.75
# 参考视频实测硬切点
CUTS = [0.000, 0.681, 1.661, 2.512, 3.108, 4.854, 7.452, 9.581,
        11.880, 13.499, 16.948, 18.694, 20.823, 21.450, 22.750]

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_AR = "C:/Windows/Fonts/arial.ttf"
FONT_ARB = "C:/Windows/Fonts/arialbd.ttf"

ORANGE = (255, 90, 31)
WHITE = (238, 240, 244)
GREY = (148, 156, 168)
DARK = (12, 13, 16)
PANEL = (22, 24, 28)

# 左侧信息栏：胶囊 / 英文上行 / 英文下行(橙) / 中文 / 数字 / 单位 / 字幕
STAGES = [
    ("(01) GEO",    "TERRAIN",  "MODELING", "地形建模", "4,182",     "1,269,602", "TRIANGLES",      "从一张平面，拉起雪崖。",     "01 / 10"),
    ("(1) STONE",   "ROCK",     "SCATTER",  "山石散布", "278",       "493",       "OBJECTS",        "凿石为壁，散布山石。",       "02 / 10"),
    ("(3) TEMPLE",  "TEMPLE",   "ASSEMBLY", "山寺搭建", "535",       "568",       "OBJECTS",        "沿着山脊，架起层层楼阁。",   "03 / 10"),
    ("(4) RIG",     "TIMBER",   "RIGGING",  "悬梁组合", "885",       "892",       "OBJECTS",        "先立梁架，再挂编钟。",       "04 / 10"),
    ("(5) PATINA",  "SURFACE",  "DETAIL",   "铜锈与雪", "0.19",      "0.59",      "CLAY",           "凹处积锈，凸缘覆雪。",       "05 / 10"),
    ("(5) LIGHT",   "LIGHT",    "DIRECTION","侧逆光",   "7.95",      "9.60",      "KEY LIGHT / LUX","压暗近景，让光穿过雾谷。",   "06 / 10"),
    ("(7) CAMERA",  "WIDE",     "SHOT",     "全景定镜", "913",       "913",       "OBJECTS",        "镜头后移，山谷展开。",       "09 / 10"),
]
# 6 枚彩色光标（参考片的多光标协同）：视口内归一化位置、标签、颜色
CURSORS = [
    ("SS", (255, 122, 46), (0.30, 0.30)),
    ("SD", (246, 200, 62), (0.56, 0.24)),
    ("LQ", (96, 178, 240), (0.74, 0.42)),
    ("HS", (120, 218, 140), (0.40, 0.64)),
    ("BC", (220, 132, 232), (0.66, 0.72)),
    ("YL", (238, 240, 244), (0.20, 0.74)),
]

# 视口与编辑器布局
LEFT = 216
VP = (LEFT + 10, 108, 1640, 962)     # 视口矩形 (x0,y0,x1,y1)
DETAILS_X = 1650


def load_rgb(p):
    im = Image.open(p).convert("RGB")
    return im if im.size == (W, H) else im.resize((W, H), Image.Resampling.LANCZOS)


def cover(im, box):
    """按 cover 裁切填满指定矩形。"""
    x0, y0, x1, y1 = box
    tw, th = x1 - x0, y1 - y0
    iw, ih = im.size
    s = max(tw / iw, th / ih)
    nw, nh = int(round(iw * s)), int(round(ih * s))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    cx, cy = (nw - tw) // 2, (nh - th) // 2
    return r.crop((cx, cy, cx + tw, cy + th))


def build():
    z = {n: load_rgb(Z / (n + ".png")) for n in [
        "z00_void", "z01_canyon", "z02_snow", "z03_crag", "z04_relic",
        "z05_temples", "z06_ascent", "z07_bells_near", "z09_all_clay", "z11_final"]}
    m = np.asarray(load_rgb(Z / "z10_material.png"), dtype=np.float32)
    z["z10_material"] = Image.fromarray(np.clip(m * 1.28 + 18, 0, 255).astype(np.uint8))
    extra = [load_rgb(p) for p in sorted(EXTRA.glob("e_*.jpg"))]
    tail = [load_rgb(p) for p in sorted(TAIL.glob("*.jpg"))]
    return {
        **z,
        "bells_clay": load_rgb(T / "t05_bells_clay.png"),
        "bells_final": load_rgb(T / "t05_bells_final.png"),
        "fallen_clay": load_rgb(T / "t06_fallen_clay.png"),
        "whole_clay": load_rgb(T / "t07_whole_clay.png"),
        "whole_final": load_rgb(T / "t07_whole_final.png"),
        "bells_shot": extra[:84],
        "fallen_shot": extra[255:],
        "tail": tail[:140],
    }


def wipe(a, b, u):
    u = FF.smooth(max(0.0, min(1.0, u)))
    aa, bb = np.asarray(a, dtype=np.uint8), np.asarray(b, dtype=np.uint8)
    cut = int(round(W * (1.0 - u)))
    out = np.empty_like(aa)
    out[:, :cut] = aa[:, :cut]
    out[:, cut:] = bb[:, cut:]
    return Image.fromarray(out, "RGB")


def seq(payload, u, ease_out=0.0):
    uu = u
    if ease_out > 0 and u > 1 - ease_out:
        t0 = 1 - ease_out
        uu = t0 + (1 - t0) * FF.smooth((u - t0) / (1 - t0))
    pos = uu * (len(payload) - 1)
    i0 = min(len(payload) - 1, int(pos))
    i1 = min(len(payload) - 1, i0 + 1)
    return payload[i0] if i0 == i1 else Image.blend(payload[i0], payload[i1], pos - i0)


def f(sz, bold=False, arial=False):
    return ImageFont.truetype(FONT_ARB if arial else (FONT_B if bold else FONT), sz)


def topbar(d):
    """Bandicam 录屏顶栏。"""
    d.rectangle([0, 0, W, 30], fill=(8, 9, 11))
    d.text((16, 6), "codex", font=f(16, True, True), fill=(240, 242, 246))
    d.text((152, 6), "UNREAL ENGINE 5.9", font=f(13, True, True), fill=(205, 212, 222))
    d.text((310, 8), "SNOW BELL VALLEY", font=f(11, False, True), fill=(112, 120, 132))
    d.text((470, 7), "www.BANDICAM.com", font=f(12, False, True), fill=(150, 158, 170))
    d.text((1710, 6), "听雪钟谷  24 FPS", font=f(13), fill=(190, 198, 210))
    d.ellipse([1852, 3, 1884, 27], fill=ORANGE)
    d.arc([1858, 8, 1878, 22], 30, 300, fill=(255, 255, 255), width=2)
    d.polygon([(1877, 8), (1881, 15), (1873, 14)], fill=(255, 255, 255))
    d.rectangle([0, 29, W, 30], fill=(38, 42, 50))


def bottombar(d, subtitle, page, u, full=False):
    """底部字幕 + 橙色进度条 + 页码。"""
    y0 = 962 if not full else 982
    d.rectangle([0, y0, W, H], fill=(8, 9, 11))
    if subtitle:
        d.text((248, y0 + 18), subtitle, font=f(28, True), fill=(238, 240, 244))
    d.rectangle([0, y0, W, y0 + 3], fill=(40, 44, 52))
    d.rectangle([0, y0, int(W * min(1.0, u)), y0 + 3], fill=ORANGE)
    d.text((24, y0 + 18), "codex控制ue 做大场景渲染", font=f(13), fill=(110, 118, 130))
    d.text((1680, y0 + 18), page, font=f(14, False, True), fill=(150, 158, 170))
    d.ellipse([1830, y0 + 18, 1848, y0 + 36], outline=(150, 158, 170), width=2)
    d.polygon([(1836, y0 + 22), (1836, y0 + 32), (1844, y0 + 27)], fill=(150, 158, 170))
    d.rectangle([1864, y0 + 18, 1892, y0 + 36], outline=(150, 158, 170), width=2)


def editor_frame(canvas, stage_idx, u, subtitle, page):
    """左侧信息栏 + UE5.9 编辑器外框 + 视口 + 右侧 Details 面板 + 底部字幕。"""
    cap, en1, en2, cn, num0, num1, unit, sub, pg = STAGES[stage_idx]
    img = canvas.copy()
    d = ImageDraw.Draw(img)
    topbar(d)

    # 左侧信息栏
    d.rectangle([0, 30, LEFT, H], fill=(6, 7, 9))
    d.rounded_rectangle([18, 56, 118, 82], radius=13, fill=(28, 30, 35), outline=(55, 60, 70))
    d.text((28, 60), cap, font=f(14, True, True), fill=(232, 236, 242))

    d.text((18, 120), en1, font=f(36, True, True), fill=WHITE)
    d.text((18, 164), en2, font=f(36, True, True), fill=ORANGE)
    d.text((18, 222), cn, font=f(24, True), fill=(224, 228, 236))
    d.line([(18, 272), (198, 272)], fill=(48, 52, 60), width=1)

    # 递增数字
    a = float(num0.replace(",", ""))
    b = float(num1.replace(",", ""))
    val = a + (b - a) * FF.smooth(u)
    if unit in ("TRIANGLES", "OBJECTS"):
        txt = "{:,}".format(int(round(val)))
    else:
        txt = "%.2f" % val
    d.text((18, 320), txt, font=f(46, True, True), fill=WHITE)
    d.text((18, 382), unit, font=f(14, False, True), fill=(110, 118, 130))
    d.text((18, 900), "06 / CURSORS", font=f(13, False, True), fill=(110, 118, 130))

    # 编辑器顶栏与工具栏
    d.rectangle([LEFT, 30, W, 72], fill=(26, 28, 33))
    d.text((LEFT + 16, 40), "Unreal Engine 5.9", font=f(14, True, True), fill=(200, 208, 220))
    for k in range(14):
        x = LEFT + 190 + k * 28
        d.rectangle([x, 42, x + 18, 58], fill=(44, 48, 56))
    d.text((DETAILS_X + 16, 42), "Content Drawer", font=f(11, False, True), fill=(120, 128, 140))
    d.rectangle([LEFT, 72, W, 108], fill=(32, 35, 41))
    for k in range(22):
        x = LEFT + 12 + k * 30
        d.rectangle([x, 80, x + 22, 98], fill=(48, 52, 60))
    d.rectangle([LEFT + 660, 78, LEFT + 700, 100], fill=(64, 132, 214))
    d.polygon([(LEFT + 675, 83), (LEFT + 675, 95), (LEFT + 692, 89)], fill=(240, 245, 255))
    d.text((VP[0] + 12, 112), "Perspective     /     Lit     /     Show", font=f(12, False, True), fill=(158, 168, 180))

    # 视口边框
    d.rectangle([VP[0], VP[1], VP[2], VP[3]], outline=(60, 66, 76), width=1)
    # 视口底部小工具条
    d.rectangle([VP[0], VP[3] - 26, VP[2], VP[3]], fill=(18, 20, 24))
    for k in range(10):
        x = VP[0] + 12 + k * 34
        d.rectangle([x, VP[3] - 21, x + 24, VP[3] - 6], fill=(42, 46, 54))

    # 右侧 Details 面板
    d.rectangle([DETAILS_X, 72, W, 962], fill=(24, 26, 31))
    d.line([(DETAILS_X, 72), (DETAILS_X, 962)], fill=(55, 60, 70))
    d.rectangle([DETAILS_X, 72, W, 100], fill=(32, 35, 42))
    d.text((DETAILS_X + 14, 78), "Details", font=f(13, True, True), fill=(210, 216, 226))
    rows = ["Transform", "Location", "Rotation", "Scale", "Static Mesh",
            "Materials", "Nanite", "Collision", "Lighting", "Fog", "Post Process"]
    for i, rname in enumerate(rows):
        y = 114 + i * 38
        d.rectangle([DETAILS_X + 10, y, W - 10, y + 32], fill=(30, 33, 39))
        d.text((DETAILS_X + 18, y + 8), rname, font=f(12, False, True), fill=(150, 158, 170))
        d.rectangle([W - 92, y + 6, W - 20, y + 26], fill=(42, 46, 54))
        if i % 3 == 0:
            d.rectangle([W - 92, y + 6, W - 20, y + 26], fill=(58, 126, 208))
    d.text((DETAILS_X + 18, 570), "SnowBellValley", font=f(13, True, True), fill=(205, 212, 222))
    for i in range(8):
        y = 602 + i * 38
        d.rectangle([DETAILS_X + 10, y, W - 10, y + 32], fill=(30, 33, 39))
        d.rectangle([DETAILS_X + 18, y + 8, DETAILS_X + 110, y + 24], fill=(46, 50, 58))
        d.rectangle([W - 92, y + 6, W - 20, y + 26], fill=(40, 44, 52))

    bottombar(d, subtitle, page, u)
    return img


def draw_cursors(canvas, t, stage_idx, u):
    """6 枚彩色光标在视口内点击/移动，带短标签与点击波纹。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    p0, q0, _, _ = VP
    vw, vh = VP[2] - VP[0], VP[3] - VP[1]
    for k, (tag, col, (nx, ny)) in enumerate(CURSORS):
        phase = t * (0.85 + k * 0.11) + k * 1.7
        dx = 26 * np.sin(phase)
        dy = 16 * np.cos(phase * 0.8)
        px = int(p0 + nx * vw + dx)
        py = int(q0 + ny * vh + dy)
        # 小箭头
        poly = [(px, py), (px, py + 22), (px + 5, py + 17), (px + 11, py + 26),
                (px + 14, py + 23), (px + 9, py + 14), (px + 17, py + 13)]
        d.polygon(poly, fill=(*col, 250), outline=(12, 12, 14, 230))
        # 彩色小标签
        d.rounded_rectangle([px + 16, py + 12, px + 46, py + 32], radius=3, fill=(*col, 235))
        d.text((px + 20, py + 14), tag, font=f(12, True, True), fill=(16, 16, 18, 255))
        # 周期性点击波纹
        cp = (phase % 2.2)
        if cp < 0.36:
            r = 5 + 18 * FF.smooth(cp / 0.36)
            d.ellipse([px - r, py - r, px + r, py + r],
                      outline=(*col, int(200 * (1 - cp / 0.36))), width=2)
    # 主操作橙色高亮框（参考片中的橙色框选）
    cx = int(p0 + (0.44 + 0.10 * np.sin(t * 0.6)) * vw)
    cy = int(q0 + (0.42 + 0.08 * np.cos(t * 0.5)) * vh)
    d.rectangle([cx - 46, cy - 34, cx + 46, cy + 34], outline=(255, 120, 40, 210), width=2)
    return Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")


def title_page(t, A):
    """3.108–4.854 黑底大标题页。"""
    u = (t - CUTS[4]) / (CUTS[5] - CUTS[4])
    canvas = Image.new("RGB", (W, H), (6, 7, 9))
    d = ImageDraw.Draw(canvas)
    topbar(d)
    d.rounded_rectangle([18, 56, 118, 82], radius=13, fill=(28, 30, 35), outline=(55, 60, 70))
    d.text((28, 60), "(01) PROCESS", font=f(14, True, True), fill=(232, 236, 242))
    d.text((18, 130), "codex控制ue", font=f(72, True), fill=WHITE)
    d.text((18, 220), "做大场景", font=f(72, True), fill=WHITE)
    d.text((18, 356), "SIX CURSORS", font=f(24, True, True), fill=(190, 198, 210))
    d.text((18, 388), "ONE VALLEY", font=f(24, True, True), fill=(190, 198, 210))
    d.text((310, 330), "渲染", font=f(88, True), fill=ORANGE)
    # 右侧成品全景窗
    shot = cover(A["tail"][45], (552, 92, 1888, 930))
    canvas.paste(shot, (552, 92))
    d = ImageDraw.Draw(canvas)
    d.rectangle([552, 92, 1888, 930], outline=(70, 76, 86), width=2)
    d.line([(552, 930), (552 + int(1336 * u), 930)], fill=ORANGE, width=3)
    bottombar(d, "", "00 / 10", u)
    return canvas


def render_logo(t):
    """20.823–21.450 渲染 logo 页。"""
    canvas = Image.new("RGB", (W, H), (6, 7, 9))
    d = ImageDraw.Draw(canvas)
    topbar(d)
    for x in (880, 960):
        d.ellipse([x, 400, x + 72, 472], fill=ORANGE)
        d.arc([x + 12, 414, x + 60, 458], 30, 300, fill=(255, 255, 255), width=4)
    d.text((900, 500), "渲染", font=f(64, True), fill=ORANGE)
    d.text((918, 590), "RENDERING", font=f(16, False, True), fill=(130, 138, 150))
    bottombar(d, "", "10 / 10", 1.0)
    return canvas


def blue_plane(base):
    """参考片地形建模起手式：淡蓝色平面 + 细橙边。"""
    canvas = base.copy()
    d = ImageDraw.Draw(canvas, "RGBA")
    poly = [(330, 430), (1180, 330), (1560, 520), (960, 660), (420, 600)]
    d.polygon(poly, fill=(86, 178, 208, 175), outline=(255, 140, 60, 220))
    d.line(poly + [poly[0]], fill=(255, 140, 60, 220), width=3)
    return canvas


def viewport_frame(t, seg, A, u):
    """按参考片 8 个阶段生成视口内画面。"""
    if seg == 5:      # TERRAIN MODELING：蓝色平面 → 雪崖
        if u < 0.34:
            return wipe(blue_plane(A["z00_void"]), A["z01_canyon"], u / 0.34)
        k = min(1, int((u - 0.34) / 0.33))
        before = [A["z01_canyon"], A["z02_snow"]][k]
        after = [A["z02_snow"], A["z03_crag"]][k]
        return wipe(before, after, ((u - 0.34) / 0.33) - k)
    if seg == 6:      # ROCK SCATTER：崖壁 → 山石散布
        return wipe(A["z03_crag"], load_rgb(T / "t02_snow_crag_clay.png"), u)
    if seg == 7:      # TEMPLE ASSEMBLY：遗迹 → 山寺白模
        return wipe(A["z04_relic"], load_rgb(T / "t03_relic_temples_clay.png"), u)
    if seg == 8:      # TIMBER RIGGING：山寺 → 悬梁栈道
        return wipe(A["z05_temples"], load_rgb(T / "t04_ascent_clay.png"), u)
    if seg == 9:      # SURFACE DETAIL：编钟白模 → 铜锈与雪
        return wipe(A["bells_clay"], A["bells_final"], u)
    if seg == 10:     # LIGHT DIRECTION：倒钟白模 → 侧逆光成品
        return wipe(A["fallen_clay"], seq(A["fallen_shot"], u), u)
    # WIDE SHOT：整体白模 → 成品 → 全景推镜
    if u < 0.45:
        return wipe(A["whole_clay"], A["whole_final"], u / 0.45)
    return seq(A["tail"], (u - 0.45) / 0.55)


def frame_at(t, A):
    seg = next(i for i in range(len(CUTS) - 1) if CUTS[i] <= t < CUTS[i + 1])
    a, b = CUTS[seg], CUTS[seg + 1]
    u = (t - a) / max(1e-6, b - a)

    if seg <= 3:      # 成品快切（带顶栏与底部进度条）
        src = [seq(A["bells_shot"], u), seq(A["tail"], u * 0.35),
               seq(A["fallen_shot"], u), seq(A["bells_shot"], 0.3 + u * 0.5)][seg]
        canvas = Image.new("RGB", (W, H), DARK)
        canvas.paste(cover(src, (0, 30, W, 982)), (0, 30))
        d = ImageDraw.Draw(canvas)
        topbar(d)
        bottombar(d, "", "00 / 10", (t / DUR), full=True)
        return canvas
    if seg == 4:
        return title_page(t, A)
    if seg == 12:
        return render_logo(t)
    if seg == 13:     # 片尾倒钟特写
        canvas = Image.new("RGB", (W, H), DARK)
        canvas.paste(cover(seq(A["fallen_shot"], u, ease_out=0.55), (0, 30, W, 982)), (0, 30))
        d = ImageDraw.Draw(canvas)
        topbar(d)
        bottombar(d, "", "10 / 10", 1.0, full=True)
        return canvas

    stage_idx = seg - 5
    vp = viewport_frame(t, seg, A, u)
    canvas = Image.new("RGB", (W, H), DARK)
    canvas.paste(cover(vp, VP), (VP[0], VP[1]))
    canvas = editor_frame(canvas, stage_idx, u, STAGES[stage_idx][7], STAGES[stage_idx][8])
    return draw_cursors(canvas, t, stage_idx, u)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_演绎成片.mp4"))
    ap.add_argument("--stills", action="store_true")
    arg = ap.parse_args()
    A = build()
    if arg.stills:
        out = FILM / "ref_preview"
        out.mkdir(exist_ok=True)
        for t in (0.3, 1.0, 2.0, 3.8, 5.4, 6.8, 8.2, 10.4, 12.4, 15.0, 17.8, 19.6, 21.1, 22.2):
            frame_at(t, A).save(out / ("t_%04.1f.png" % t))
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
            im = frame_at(n / FPS, A)
            assert im.size == (W, H), (n, im.size)
            p.stdin.write(im.tobytes())
            if n % 120 == 0:
                print("composed", n, flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
    print("DONE", out, out.stat().st_size, "FRAMES", total)


if __name__ == "__main__":
    main()
