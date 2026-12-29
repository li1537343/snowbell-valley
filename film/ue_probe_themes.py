# -*- coding: utf-8 -*-
"""探测 UE5.9 工程内相机、镜头序列与编钟/倒钟构件，为主题白模配对渲染做准备。"""
import traceback
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir())
LOG = ROOT / "Film" / "probe_log.txt"
LOG.write_text("", encoding="utf-8")


def log(msg):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")


def tick(dt):
    try:
        if getattr(tick, "done", False):
            return
        tick.done = True
        actors = unreal.EditorLevelLibrary.get_all_level_actors()
        log("total actors=%d" % len(actors))
        for a in actors:
            cls = a.get_class().get_name()
            if "Camera" in cls:
                loc = a.get_actor_location()
                rot = a.get_actor_rotation()
                log("CAM %s  loc=(%.1f,%.1f,%.1f) rot=(%.1f,%.1f,%.1f)" % (
                    a.get_actor_label(), loc.x, loc.y, loc.z, rot.pitch, rot.yaw, rot.roll))
        seq = unreal.EditorAssetLibrary.load_asset("/Game/Valley/Cinematics/LS_ListeningToSnow")
        if seq:
            log("SEQ %s  playback=%s" % (seq.get_name(), seq.get_playback_end()))
            for b in seq.get_bindings():
                log("  BIND %s  cls=%s" % (b.get_name(), b.get_possessed_object_class()))
            for tr in seq.get_master_tracks():
                log("  TRACK %s" % tr.get_class().get_name())
                if "CameraCut" in tr.get_class().get_name():
                    for s in tr.get_sections():
                        log("    CUT [%s, %s] cam=%s" % (
                            s.get_start_frame(), s.get_end_frame(), s.get_camera_binding_id()))
        for a in actors:
            lb = a.get_actor_label()
            f = str(a.get_folder_path())
            if any(k in (lb + f).lower() for k in ("bell", "fallen", "tilt", "zhong", "ruin")):
                loc = a.get_actor_location()
                try:
                    o, e = a.get_actor_bounds(False)
                    bs = "ext=(%.0f,%.0f,%.0f)" % (e.x, e.y, e.z)
                except Exception:
                    bs = ""
                log("OBJ %-36s folder=%-24s loc=(%.0f,%.0f,%.0f) %s" % (
                    lb, f, loc.x, loc.y, loc.z, bs))
    except Exception:
        log("ERR " + traceback.format_exc())
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass


unreal.register_slate_post_tick_callback(tick)
log("probe registered")
