# -*- coding: utf-8 -*-
"""原 UE 5.9 工程内渲染「从 0 空场景 → 逐件落位 → 材质 → 灯光 → 完整成品」同机位累计帧。

只读临时切换材质/可见性/雾与灯光，退出前完整恢复，不保存关卡。
"""
import traceback
from collections import Counter
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir())
OUT = ROOT / "Film" / "zero_frames"
OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "Film" / "zero_log.txt"
LOG.write_text("", encoding="utf-8")


def log(msg):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")


def folder_of(a):
    try:
        return str(a.get_folder_path())
    except Exception:
        return ""


def label_of(a):
    try:
        return a.get_actor_label()
    except Exception:
        return ""


# 累计落位顺序：从 0 个建模物体开始，每一步只新增一类构件
STEPS = [
    ("z00_void",         "clay", set()),
    ("z01_canyon",       "clay", {"07_Canyon"}),
    ("z02_snow",         "clay", {"07_Canyon", "04_Snow"}),
    ("z03_crag",         "clay", {"07_Canyon", "04_Snow", "05_Crag"}),
    ("z04_relic",        "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic"}),
    ("z05_temples",      "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic", "08_Temples"}),
    ("z06_ascent",       "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic", "08_Temples",
                                  "06_Ascent"}),
    ("z07_bells_near",   "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic", "08_Temples",
                                  "06_Ascent", "02_Bells/East", "02_Bells/West"}),
    ("z08_bells_far",    "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic", "08_Temples",
                                  "06_Ascent", "02_Bells/East", "02_Bells/West",
                                  "02_Bells/HorizonL", "02_Bells/HorizonR", "02_Bells/WestEcho"}),
    ("z09_all_clay",     "clay", {"07_Canyon", "04_Snow", "05_Crag", "03_Relic", "08_Temples",
                                  "06_Ascent", "02_Bells/East", "02_Bells/West",
                                  "02_Bells/HorizonL", "02_Bells/HorizonR", "02_Bells/WestEcho",
                                  "01_Crossing", "10_Flurries"}),
    ("z10_material",     "material", None),
    ("z11_final",        "final", None),
]

state = {"tick": 0, "handle": None, "idx": 0, "warm": 0, "task": None,
         "actors": [], "orig_mats": {}, "clay": None, "lights": {},
         "fog": None, "fog_density": None, "cam": None, "seq": None,
         "phase_start": 0, "out": None}


def init():
    seq = unreal.EditorAssetLibrary.load_asset("/Game/Valley/Cinematics/LS_ListeningToSnow")
    if seq:
        unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)
        state["seq"] = seq
    clay = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
    if not clay:
        clay = unreal.load_asset("/Engine/EngineMaterials/DefaultMaterial")
    state["clay"] = clay
    folders = Counter()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        lb = label_of(a)
        if lb == "CAM_01_Valley":
            state["cam"] = a
        f = folder_of(a)
        cls = a.get_class().get_name()
        if cls == "StaticMeshActor":
            state["actors"].append(a)
            folders[f] += 1
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                state["orig_mats"][c.get_name()] = list(c.get_materials())
        elif cls == "DirectionalLight":
            lc = a.get_component_by_class(unreal.DirectionalLightComponent)
            if lc:
                state["lights"][a.get_name()] = (lc, float(lc.intensity))
        elif cls == "ExponentialHeightFog":
            fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            if fc:
                state["fog"] = fc
                state["fog_density"] = float(fc.fog_density)
    log("init meshes=%d cam=%s lights=%d" % (len(state["actors"]), state["cam"], len(state["lights"])))
    for f, n in folders.most_common():
        log("folder %-30s %d" % (f, n))


def apply_state(mode, groups):
    clay = state["clay"]
    # 天空背景始终保留，让「0」是空旷雪雾天地而不是死黑
    base = set(groups) if groups is not None else None
    vis_count = 0
    for a in state["actors"]:
        f = folder_of(a)
        vis = True if base is None else (f.startswith("11_Sky") or
                                         any(f == g or f.startswith(g + "/") for g in base))
        if vis:
            vis_count += 1
        a.set_actor_hidden_in_game(not vis)
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            orig = state["orig_mats"].get(c.get_name(), [])
            if mode == "clay" and orig:
                for i in range(c.get_num_materials()):
                    c.set_material(i, clay)
            else:
                for i, m in enumerate(orig):
                    c.set_material(i, m)
            try:
                c.mark_render_state_dirty()
            except Exception:
                pass
    for name, (lc, base_int) in state["lights"].items():
        try:
            lc.set_editor_property("intensity", base_int * (0.45 if mode == "material" else 1.0))
        except Exception:
            pass
    if state["fog"] and state["fog_density"] is not None:
        try:
            mul = 0.30 if mode == "clay" else (0.22 if mode == "material" else 1.0)
            state["fog"].set_editor_property("fog_density", state["fog_density"] * mul)
        except Exception:
            pass
    return vis_count


def restore():
    for a in state["actors"]:
        a.set_actor_hidden_in_game(False)
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            for i, m in enumerate(state["orig_mats"].get(c.get_name(), [])):
                c.set_material(i, m)
            try:
                c.mark_render_state_dirty()
            except Exception:
                pass
    for name, (lc, base_int) in state["lights"].items():
        try:
            lc.set_editor_property("intensity", base_int)
        except Exception:
            pass
    if state["fog"] and state["fog_density"] is not None:
        try:
            state["fog"].set_editor_property("fog_density", state["fog_density"])
        except Exception:
            pass
    log("restored original state")


def on_tick(dt):
    t = state["tick"]
    state["tick"] += 1
    try:
        if t == 2:
            init()
            return
        if t < 3:
            return
        if state["idx"] >= len(STEPS):
            restore()
            if state["handle"]:
                unreal.unregister_slate_post_tick_callback(state["handle"])
            unreal.SystemLibrary.quit_editor()
            return
        name, mode, groups = STEPS[state["idx"]]
        out = OUT / (name + ".png")
        if state["task"] is None:
            if state["warm"] == 0:
                state["phase_start"] = t
                n = apply_state(mode, groups)
                if state["seq"]:
                    unreal.LevelSequenceEditorBlueprintLibrary.set_current_time(3.75)
                log("apply %s mode=%s visible=%d" % (name, mode, n))
            state["warm"] += 1
            if state["warm"] < 10:
                return
            if out.exists():
                out.unlink()
            state["out"] = out
            state["task"] = unreal.AutomationLibrary.take_high_res_screenshot(
                1920, 824, str(out), camera=state["cam"], delay=0.15, force_game_view=True)
            return
        done = False
        try:
            done = state["task"] is None or state["task"].is_task_done()
        except Exception:
            done = True
        if done and out.exists() and out.stat().st_size > 10000:
            log("shot ok %s size=%d" % (name, out.stat().st_size))
            state["idx"] += 1
            state["warm"] = 0
            state["task"] = None
            return
        if t - state["phase_start"] > 900:
            log("TIMEOUT %s" % name)
            state["idx"] += 1
            state["warm"] = 0
            state["task"] = None
    except Exception:
        log("ERR " + traceback.format_exc())
        try:
            restore()
        except Exception:
            pass
        if state["handle"]:
            unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.SystemLibrary.quit_editor()


state["handle"] = unreal.register_slate_post_tick_callback(on_tick)
log("registered")
