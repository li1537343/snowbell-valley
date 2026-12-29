#!/usr/bin/env python3
"""《听雪钟谷》30 秒制作流程成片：
6 枚彩色箭头光标（无姓名标签）+ 按下/抬起点击反馈 + 分阶段白模到成品 + 用户自制整体推进镜头。
画面来自原 UE5.9 工程分阶段截图与真实场景帧序列；配乐《少年 你的剑太重了》。
"""
import argparse
import subprocess
import sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SKILL = Path("C:/Users/18428/.codex/skills/codex-blender-large-scene")
sys.path.insert(0, str(SKILL / "scripts"))
import film_win as FF

FILM = Path(__file__).resolve().parent
CAPTURES = Path("E:/UE5/Projects/SnowBellValley/Film")
Z = CAPTURES / "zero_frames"
T = CAPTURES / "theme_frames"
HERO = Path("D:/gpt/Films/SnowFrames")
PUSH = CAPTURES / "push_frames"
MUSIC = CAPTURES / "audio" / "music_shaonian.wav"

W, H = 1920, 1080
FPS = 24
DUR = 30.0
# 对齐《少年 你的剑太重了》20–50s 段实测强起音：1.152 / 4.309 / 5.088 / 6.293 / 7.605 / 8.277 / 10.581 / 13.547 / 18.827
# 标题预览停留 3.16s；白模建造压缩至 3.97s；实体材质/灯光渲染放宽至 10.55s；最后 11.17s 真实推进镜头
CUTS = [0.000, 1.152, 4.309, 5.088, 6.293, 7.605, 8.277, 13.547, 18.827, 30.000]
# 6 个编辑器建设阶段的时间区间
STAGE_CUTS = list(zip(CUTS[2:8], CUTS[3:9]))

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_AR = "C:/Windows/Fonts/arial.ttf"
FONT_ARB = "C:/Windows/Fonts/arialbd.ttf"

ORANGE = (255, 90, 31)
WHITE = (238, 240, 244)
GREY = (148, 156, 168)
DARK = (12, 13, 16)

# 左侧信息栏：胶囊 / 英文上行 / 英文下行(橙) / 中文 / 数字 / 单位 / 字幕 / 页码
STAGES = [
    ("01 / GEO", "TERRAIN", "MODELING", "地形建模", "257", "257", "VISIBLE MESHES", "雪崖与雪坡分层出现，确定山谷纵深。", "01 / 06"),
    ("02 / STONE", "ROCK", "SCATTER", "山石散布", "637", "637", "VISIBLE MESHES", "加入山石、碎坡与崖壁，留出石阶。", "02 / 06"),
    ("03 / TEMPLE", "TEMPLE", "ASSEMBLY", "山寺搭建", "755", "755", "VISIBLE MESHES", "放入残钟与山寺，建立远近比例。", "03 / 06"),
    ("04 / RIG", "TIMBER", "RIGGING", "悬梁组合", "808", "808", "VISIBLE MESHES", "补齐石阶与松枝，再展示悬梁编钟。", "04 / 06"),
    ("05 / PATINA", "SURFACE", "DETAIL", "铜锈与雪", "846", "846", "SCENE MESHES", "从白模切换到模型原有的铜锈与积雪材质。", "05 / 06"),
    ("06 / LIGHT", "LIGHT", "DIRECTION", "侧逆光", "846", "846", "SCENE MESHES", "查看残钟细节、侧逆光与远处雾谷。", "06 / 06"),
]

# 6 枚真实姓名的协同光标：姓名、颜色
CURSORS = [
    ("李瑞峰", (255, 122, 46)),
    ("陈思远", (246, 200, 62)),
    ("林若溪", (96, 178, 240)),
    ("王砚",   (120, 218, 140)),
    ("周牧",   (220, 132, 232)),
    ("沈青",   (238, 240, 244)),
]

# 光标初始停驻位（分散，避免未轮到操作时姓名胶囊互相重叠）
HOME_POS = [
    (0.38, 0.62), (0.62, 0.26), (0.22, 0.72),
    (0.30, 0.46), (0.74, 0.66), (0.80, 0.20),
]
# 每个阶段由主操作者点击触发画面变化，其余协作者错峰点击真实构件，不周期性齐点
# (阶段索引 0..5, 光标索引, 阶段内进度 u, 视口归一化落点 nx, ny, 是否主点击)
CLICK_PLAN = [
    (0, 0, 0.10, 0.42, 0.55, True),   (0, 1, 0.48, 0.66, 0.32, False), (0, 2, 0.74, 0.28, 0.70, False),
    (1, 0, 0.10, 0.58, 0.62, True),   (1, 3, 0.54, 0.32, 0.45, False), (1, 4, 0.80, 0.74, 0.50, False),
    (2, 0, 0.10, 0.48, 0.40, True),   (2, 5, 0.50, 0.70, 0.28, False), (2, 1, 0.82, 0.35, 0.68, False),
    (3, 0, 0.10, 0.52, 0.30, True),   (3, 2, 0.60, 0.26, 0.55, False),
    (4, 0, 0.08, 0.32, 0.48, True),   (4, 4, 0.36, 0.62, 0.42, False), (4, 3, 0.64, 0.44, 0.72, False),
                                      (4, 5, 0.86, 0.72, 0.65, False),
    (5, 0, 0.10, 0.60, 0.55, True),   (5, 1, 0.60, 0.38, 0.32, False),
]

# 视口与编辑器布局
LEFT = 216
VP = (LEFT + 10, 108, 1640, 962)     # 视口矩形 (x0,y0,x1,y1)
DETAILS_X = 1650


@lru_cache(maxsize=420)
def load_rgb(p):
    im = Image.open(p).convert("RGB")
    if im.size == (W, H):
        return im
    result = Image.new("RGB", (W, H), (8, 9, 11))
    fitted, xy = FF.fit(im, (0, 0, W, H))
    result.paste(fitted.convert("RGB"), xy)
    return result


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
    extra = [load_rgb(p) for p in sorted(HERO.glob("*.png"))]
    assert len(extra) == 288, "Expected the complete original UE frame sequence"
    push = [load_rgb(p) for p in sorted(PUSH.glob("p_*.jpg"))]
    assert len(push) == 384, "Expected the complete user-rendered push sequence"
    return {
        **z,
        "bells_clay": load_rgb(T / "t05_bells_clay.png"),
        "bells_final": extra[0],
        "fallen_clay": load_rgb(T / "t06_fallen_clay.png"),
        "whole_clay": load_rgb(T / "t07_whole_clay.png"),
        "whole_final": extra[84],
        "bells_shot": extra[:84],
        "fallen_shot": extra[204:],
        "tail": extra[84:204],
        "push": push,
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
    uu = max(0.0, min(1.0, uu))
    pos = uu * (len(payload) - 1)
    i0 = min(len(payload) - 1, int(pos))
    i1 = min(len(payload) - 1, i0 + 1)
    return payload[i0] if i0 == i1 else Image.blend(payload[i0], payload[i1], pos - i0)


@lru_cache(maxsize=96)
def f(sz, bold=False, arial=False):
    return ImageFont.truetype(FONT_ARB if arial else (FONT_B if bold else FONT), sz)


def topbar(d):
    """Bandicam 录屏顶栏。"""
    d.rectangle([0, 0, W, 30], fill=(8, 9, 11))
    d.text((16, 6), "codex", font=f(16, True, True), fill=(240, 242, 246))
    d.text((152, 6), "UNREAL ENGINE 5.9", font=f(13, True, True), fill=(205, 212, 222))
    d.text((310, 8), "SNOW BELL VALLEY", font=f(11, False, True), fill=(112, 120, 132))
    d.text((470, 5), "操作预演 · UE 分阶段画面", font=f(15, True), fill=(255, 171, 111))
    d.text((1690, 6), "听雪钟谷  24 FPS", font=f(13), fill=(190, 198, 210))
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
    d.text((24, y0 + 18), "听雪钟谷 · 操作预演", font=f(13), fill=(150, 158, 170))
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

    d.rectangle([0, 30, LEFT, H], fill=(6, 7, 9))
    d.rounded_rectangle([18, 56, 118, 82], radius=13, fill=(28, 30, 35), outline=(55, 60, 70))
    d.text((28, 60), cap, font=f(14, True, True), fill=(232, 236, 242))

    d.text((18, 120), en1, font=f(31, True, True), fill=WHITE)
    d.text((18, 164), en2, font=f(31, True, True), fill=ORANGE)
    d.text((18, 222), cn, font=f(24, True), fill=(224, 228, 236))
    d.line([(18, 272), (198, 272)], fill=(48, 52, 60), width=1)

    a = float(num0.replace(",", ""))
    b = float(num1.replace(",", ""))
    val = a + (b - a) * FF.smooth(u)
    txt = "{:,}".format(int(round(val))) if unit in ("TRIANGLES", "OBJECTS", "VISIBLE MESHES", "SCENE MESHES") else "%.2f" % val
    d.text((18, 320), txt, font=f(46, True, True), fill=WHITE)
    d.text((18, 382), unit, font=f(14, False, True), fill=(110, 118, 130))
    d.text((18, 860), "操作轨迹预演", font=f(18, True), fill=(255, 171, 111))
    d.text((18, 900), "06 / CURSORS", font=f(13, False, True), fill=(150, 158, 170))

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

    d.rectangle([VP[0], VP[1], VP[2], VP[3]], outline=(60, 66, 76), width=1)
    d.rectangle([VP[0], VP[3] - 26, VP[2], VP[3]], fill=(18, 20, 24))
    for k in range(10):
        x = VP[0] + 12 + k * 34
        d.rectangle([x, VP[3] - 21, x + 24, VP[3] - 6], fill=(42, 46, 54))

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


def build_cursor_tracks():
    """把点击计划展开为每枚光标的「移动 → 悬停 → 按下 → 抬起」时间轨道。"""
    p0, q0, _, _ = VP
    vw, vh = VP[2] - VP[0], VP[3] - VP[1]
    events = [[] for _ in CURSORS]
    for stage, ci, u, nx, ny, lead in CLICK_PLAN:
        a, b = STAGE_CUTS[stage]
        tc = a + u * (b - a)
        events[ci].append(dict(t=tc, x=p0 + nx * vw, y=q0 + ny * vh,
                               lead=lead, stage=stage))
    for ev in events:
        ev.sort(key=lambda e: e["t"])
    return events


def ease_in_out(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def cursor_at(events, t, home):
    """返回该光标此刻的 (x, y, 按下程度, 最近一次点击信息)。"""
    if not events:
        return None
    p0, q0, _, _ = VP
    vw, vh = VP[2] - VP[0], VP[3] - VP[1]
    hx, hy = p0 + home[0] * vw, q0 + home[1] * vh
    prev = None
    for e in events:
        if e["t"] <= t:
            prev = e
        else:
            break
    nxt = next((e for e in events if e["t"] > t), None)
    if prev is None:
        e0 = events[0]
        travel = min(0.55, e0["t"] * 0.7)
        start = e0["t"] - travel
        if t < start:
            return hx, hy, 0.0, None
        u = ease_in_out((t - start) / max(1e-6, travel))
        return hx + (e0["x"] - hx) * u, hy + (e0["y"] - hy) * u, 0.0, None
    if nxt is None:
        return prev["x"], prev["y"], 0.0, prev
    travel = min(0.48, (nxt["t"] - prev["t"]) * 0.72)
    start = nxt["t"] - travel
    if t < start:
        return prev["x"], prev["y"], 0.0, prev
    u = ease_in_out((t - start) / max(1e-6, travel))
    dx, dy = nxt["x"] - prev["x"], nxt["y"] - prev["y"]
    arc = np.sin(np.pi * u) * min(18.0, np.hypot(dx, dy) * 0.04)
    x = prev["x"] + dx * u - arc * (dy / max(1.0, np.hypot(dx, dy)))
    y = prev["y"] + dy * u + arc * (dx / max(1.0, np.hypot(dx, dy)))
    return x, y, 0.0, prev


def draw_cursors(canvas, tracks, t):
    """只显示箭头的协作光标：白底黑描边 + 彩色内芯 + 按下回弹与双层点击波纹。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    for k, (name, col) in enumerate(CURSORS):
        pos = cursor_at(tracks[k], t, HOME_POS[k])
        if pos is None:
            continue
        x, y, _, last = pos
        px, py = int(round(x)), int(round(y))
        dt = t - last["t"] if last else 99.0

        press = 0.0
        if -0.02 <= dt < 0.10:
            press = np.sin(np.pi * max(0.0, (dt + 0.02) / 0.12))
        scale = 1.0 - 0.14 * press

        if 0.0 <= dt <= 0.46:
            u = dt / 0.46
            r = 5 + 32 * FF.smooth(u)
            d.ellipse([px - r, py - r, px + r, py + r],
                      outline=(*col, int(245 * (1 - u))), width=3)
            if dt > 0.07:
                u2 = (dt - 0.07) / 0.39
                r2 = 3 + 18 * FF.smooth(u2)
                d.ellipse([px - r2, py - r2, px + r2, py + r2],
                          outline=(*col, int(150 * (1 - u2))), width=2)
            if dt < 0.10:
                d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(*col, 235))

        if last and last["lead"] and 0.0 <= dt <= 0.75:
            fade = 1.0 - FF.smooth(dt / 0.75)
            bw, bh = 54, 38
            d.rectangle([px - bw, py - bh, px + bw, py + bh],
                        outline=(255, 120, 40, int(220 * fade)), width=2)
            for sx, sy in ((-bw, -bh), (bw, -bh), (-bw, bh), (bw, bh)):
                d.rectangle([px + sx - 3, py + sy - 3, px + sx + 3, py + sy + 3],
                            fill=(255, 120, 40, int(220 * fade)))

        # 只显示箭头：白底黑描边 + 彩色内芯 + 柔和投影，不附姓名标签
        base = [(0, 0), (0, 23), (5, 18), (11, 27), (14, 25), (9, 15), (17, 14)]
        poly = [(px + int(round(a * scale)), py + int(round(b * scale))) for a, b in base]
        shadow = [(a + 2, b + 3) for a, b in poly]
        d.polygon(shadow, fill=(0, 0, 0, 95))
        d.polygon(poly, fill=(255, 255, 255, 250), outline=(18, 20, 24, 235))
        inner = [(px + int(round(a * scale * 0.82 + 1)), py + int(round(b * scale * 0.82 + 1)))
                 for a, b in base]
        d.polygon(inner, fill=(*col, 245))
    return Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")


def title_page(t, A, u):
    """1.152–4.309 黑底大标题页，右侧成品窗缓慢推进展示真实渲染。"""
    canvas = Image.new("RGB", (W, H), (6, 7, 9))
    d = ImageDraw.Draw(canvas)
    topbar(d)
    d.rounded_rectangle([18, 56, 118, 82], radius=13, fill=(28, 30, 35), outline=(55, 60, 70))
    d.text((28, 60), "(01) PROCESS", font=f(14, True, True), fill=(232, 236, 242))
    d.text((18, 130), "codex控制ue", font=f(72, True), fill=WHITE)
    d.text((18, 220), "做大场景", font=f(72, True), fill=WHITE)
    d.text((18, 356), "SIX CURSORS", font=f(24, True, True), fill=(190, 198, 210))
    d.text((18, 388), "ONE VALLEY", font=f(24, True, True), fill=(190, 198, 210))
    d.text((310, 330), "预演", font=f(88, True), fill=ORANGE)
    d.text((24, 520), "听雪钟谷", font=f(64, True), fill=WHITE)
    d.text((24, 760), "钟谷 · 三维场景演绎", font=f(30, True), fill=WHITE)
    d.text((24, 820), "界面与多光标为操作预演", font=f(24), fill=GREY)
    shot = cover(seq(A["tail"][:100], u * 0.85, ease_out=0.25), (552, 92, 1888, 930))
    canvas.paste(shot, (552, 92))
    d = ImageDraw.Draw(canvas)
    d.rectangle([552, 92, 1888, 930], outline=(70, 76, 86), width=2)
    d.line([(552, 930), (552 + int(1336 * u), 930)], fill=ORANGE, width=3)
    bottombar(d, "", "00 / 06", u)
    return canvas


def viewport_frame(seg, A, u):
    """按 6 个阶段生成视口内画面（seg = 2..7）。"""
    if seg == 2:      # TERRAIN MODELING：空场景 → 峡谷 → 雪坡
        if u < 0.5:
            return wipe(A["z00_void"], A["z01_canyon"], u * 2)
        return wipe(A["z01_canyon"], A["z02_snow"], (u - 0.5) * 2)
    if seg == 3:      # ROCK SCATTER：崖壁 → 山石散布
        return wipe(A["z02_snow"], A["z03_crag"], u)
    if seg == 4:      # TEMPLE ASSEMBLY：遗迹 → 山寺白模
        return wipe(A["z03_crag"], A["z05_temples"], u)
    if seg == 5:      # TIMBER RIGGING：山寺 → 悬梁栈道 → 全白模
        if u < 0.45:
            return wipe(A["z05_temples"], A["z06_ascent"], u / 0.45)
        return wipe(A["z06_ascent"], A["z09_all_clay"], (u - 0.45) / 0.55)
    if seg == 6:      # SURFACE DETAIL：编钟白模 → 铜锈与雪，显影后继续真实镜头推进
        if u < 0.35:
            return wipe(A["bells_clay"], A["bells_final"], u / 0.35)
        return seq(A["bells_shot"], (u - 0.35) / 0.65, ease_out=0.25)
    # LIGHT DIRECTION：倒钟白模 → 侧逆光成品，显影后继续真实镜头推进
    if u < 0.35:
        return wipe(A["fallen_clay"], seq(A["fallen_shot"], u), u / 0.35)
    return seq(A["fallen_shot"], (u - 0.35) / 0.65, ease_out=0.25)


def frame_at(t, A, tracks):
    seg = next(i for i in range(len(CUTS) - 1) if CUTS[i] <= t < CUTS[i + 1])
    a, b = CUTS[seg], CUTS[seg + 1]
    u = (t - a) / max(1e-6, b - a)

    if seg == 0:      # 成品快切：编钟 → 全景 → 倒钟
        src = [seq(A["bells_shot"], u), seq(A["tail"], u * 0.6),
               seq(A["fallen_shot"], u)][min(2, int(u * 3))]
        canvas = src.copy()
        d = ImageDraw.Draw(canvas)
        topbar(d)
        bottombar(d, "", "00 / 06", t / DUR, full=True)
        return canvas
    if seg == 1:
        return title_page(t, A, u)
    if seg == 8:      # 用户自己完成的整体推进镜头：满屏纯净呈现并缓停定格
        canvas = seq(A["push"], u, ease_out=0.42).copy()
        d = ImageDraw.Draw(canvas)
        topbar(d)
        bottombar(d, "整体场景 · 真实推进呈现", "06 / 06", t / DUR, full=True)
        return canvas

    stage_idx = seg - 2
    # 主操作者点击之后，画面与计数才开始推进，形成「点一下 → 生成」的因果
    lead = next(e for e in tracks[0] if e["stage"] == stage_idx and e["lead"])
    lead_u = (lead["t"] - a) / max(1e-6, b - a)
    eu = max(0.0, (u - lead_u) / max(1e-6, 1.0 - lead_u))
    vp = viewport_frame(seg, A, eu)
    canvas = Image.new("RGB", (W, H), DARK)
    canvas.paste(cover(vp, VP), (VP[0], VP[1]))
    canvas = editor_frame(canvas, stage_idx, eu, STAGES[stage_idx][7], STAGES[stage_idx][8])
    return draw_cursors(canvas, tracks, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FILM.parent / "SnowBellValley_演绎成片.mp4"))
    ap.add_argument("--stills", action="store_true")
    arg = ap.parse_args()
    A = build()
    tracks = build_cursor_tracks()
    if arg.stills:
        out = FILM / "_named_preview"
        out.mkdir(exist_ok=True)
        for t in (0.6, 2.0, 3.8, 4.7, 5.6, 7.0, 8.5, 10.9, 13.0, 14.5, 17.2, 19.5, 22.0, 25.0, 29.2):
            frame_at(t, A, tracks).save(out / ("t_%04.1f.png" % t))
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
            im = frame_at(n / FPS, A, tracks)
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
