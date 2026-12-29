# -*- coding: utf-8 -*-
"""从原 UE 5.9 工程 LS_ListeningToSnow 序列逐帧采集 288 帧（1920×824，24 fps）。

时间线（与《使用说明.txt》一致）：
  000–083  CAM_02_Bronze  悬钟近景
  084–203  CAM_01_Valley  峡谷全景
  204–287  CAM_03_Fallen  残钟特写
"""
import traceback
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir())
OUT = ROOT / "Saved" / "Frames"
OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "Scripts" / "render_sequence_log.txt"
LOG.write_text("", encoding="utf-8")


def log(msg):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")


def camera_for(frame):
    if frame < 84:
        return "CAM_02_Bronze"
    if frame < 204:
        return "CAM_01_Valley"
    return "CAM_03_Fallen"


cams = {}
seq = None
state = {"tick": 0, "handle": None, "frame": 0, "warm": 0, "task": None, "out": None, "stuck": 0}


def on_tick(dt):
    t = state["tick"]
    state["tick"] += 1
    try:
        if t == 2:
            seq = unreal.EditorAssetLibrary.load_asset("/Game/Valley/Cinematics/LS_ListeningToSnow")
            unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)
            for a in unreal.EditorLevelLibrary.get_all_level_actors():
                if a.get_actor_label() in ("CAM_02_Bronze", "CAM_01_Valley", "CAM_03_Fallen"):
                    cams[a.get_actor_label()] = a
            log("START cams=" + str(list(cams.keys())) + " frames=288")
            return
        if state["frame"] >= 288:
            log("DONE frames=288")
            if state["handle"]:
                unreal.unregister_slate_post_tick_callback(state["handle"])
            unreal.SystemLibrary.quit_editor()
            return
        frame = state["frame"]
        label = camera_for(frame)
        out = OUT / ("%04d.png" % (frame + 1))
        if state["task"] is None:
            if state["warm"] == 0:
                unreal.LevelSequenceEditorBlueprintLibrary.set_current_time(frame / 24.0)
            state["warm"] += 1
            if state["warm"] < 4:
                return
            if out.exists():
                out.unlink()
            state["out"] = out
            state["task"] = unreal.AutomationLibrary.take_high_res_screenshot(
                1920, 824, str(out), camera=cams.get(label), delay=0.0, force_game_view=True)
            return
        try:
            done = state["task"] is None or state["task"].is_task_done()
        except Exception:
            done = True
        if done and out.exists() and out.stat().st_size > 10000:
            if frame % 24 == 0 or frame == 287:
                log("frame=%03d cam=%s size=%d" % (frame, label, out.stat().st_size))
            state["frame"] += 1
            state["warm"] = 0
            state["task"] = None
            state["stuck"] = 0
            return
        state["stuck"] += 1
        if state["stuck"] > 600:
            log("TIMEOUT frame=%03d cam=%s" % (frame, label))
            state["frame"] += 1
            state["warm"] = 0
            state["task"] = None
            state["stuck"] = 0
    except Exception:
        log("ERR frame=%03d %s" % (state["frame"], traceback.format_exc()))
        if state["handle"]:
            unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.SystemLibrary.quit_editor()


state["handle"] = unreal.register_slate_post_tick_callback(on_tick)
log("registered")
