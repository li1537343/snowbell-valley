# 《听雪钟谷》 SnowBellValley

Unreal Engine 5.9 大场景工程与 30 秒制作流程成片。

## 最终成片

`deliverables/SnowBellValley_演绎成片.mp4`（最终定稿）

| 项目 | 参数 |
|---|---|
| 分辨率 | 1920 × 1080 |
| 帧率 / 时长 | 24 fps / 30.000 s / 720 帧 |
| 编码 | H.264 CRF15 + AAC 320k 48kHz 立体声，bt709 |
| 响度 | -16 LUFS / -1.5 dBTP |
| 配乐 | 《少年 你的剑太重了》20–50s 段，卡点对齐实测强起音 |

30 秒时间轴（切点 `[0, 2.082, 3.600, 6.285, 10.581, 15.852, 18.801, 21.448, 24.095, 30.0]`）：

| 时间 | 内容 |
|---|---|
| 0–2.082s | 编钟 / 全景 / 倒钟成品快切 |
| 2.082–3.600s | 黑底大标题页「codex控制ue 做大场景 / 预演」 |
| 3.600–6.285s | 地形建模：白模起形 |
| 6.285–10.581s | 山石散布 |
| 10.581–15.852s | 山寺搭建 |
| 15.852–18.801s | 悬梁组合 |
| 18.801–21.448s | 铜锈与雪：编钟白模 → 材质成品 |
| 21.448–24.095s | 侧逆光：倒钟白模 → 成品 |
| 24.095–30.000s | 整体推进镜头：满屏纯净呈现并缓停定格 |

鼠标交互：6 枚彩色箭头光标（白底黑描边 + 彩色内芯 + 柔和投影），无姓名标签。按缓入缓出弧线移动到目标 → 悬停 → 按下微缩与实心落点 → 双层扩散波纹 → 主操作者橙色锁定框出现并淡出；画面变化严格在主角点击之后启动。

## 目录结构

```
SnowBellValley.uproject     UE5.9 工程描述
Config/ Scripts/            工程配置与渲染脚本
README_工程说明.txt         原工程使用说明
deliverables/
  SnowBellValley_演绎成片.mp4   最终定稿 30s
  SnowBellValley_成品.mp4       自制整体推进镜头 16s（尾段素材来源）
  SnowBellValley.mp4            三段真实镜头 12s
  SnowBellValley.png            主帧
film/
  film_named30.py               最终合成脚本（30s、纯箭头光标、推进镜头）
  ue_render_from_zero.py        UE5.9 从零累计白模阶段渲染
  ue_render_themes.py           UE5.9 分主题同机位白模/成品配对帧渲染
  ue_probe_themes.py            UE5.9 相机与构件探测
  compose_from_zero.py / film_cloudstyle.py / film_mousegen.py
  film_themes.py / film_bandicam_ref.py   历次迭代合成脚本
  audio/make_music_from_zero.py           配乐响度统一脚本
  audio/music_shaonian.wav                最终 30s 配乐（-16 LUFS / -1.5 dBTP）
  audio/music_shaonian_ref.wav            22.8s 参考版配乐
  *_log.txt                               渲染运行日志
```

## 复现（本机路径）

工程根目录：`E:/UE5/Projects/SnowBellValley`，UE 5.9：`E:/UE5/Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe`。

```bash
# 1. 在原 UE5.9 工程中渲染从零累计白模阶段帧（退出前恢复关卡，不保存）
"E:/UE5/Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" \
  "E:/UE5/Projects/SnowBellValley/SnowBellValley.uproject" \
  -ExecCmds="py E:/UE5/Projects/SnowBellValley/Film/ue_render_from_zero.py" \
  -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput

# 2. 合成最终 30 秒成片
python E:/UE5/Projects/SnowBellValley/Film/film_named30.py \
  --out E:/UE5/Projects/SnowBellValley/SnowBellValley_演绎成片.mp4
```

`film_named30.py` 还依赖本机技能脚本 `C:/Users/18428/.codex/skills/codex-blender-large-scene/scripts/film_win.py` 与帧缓存目录 `Film/zero_frames`、`Film/theme_frames`、`Film/push_frames`、`D:/gpt/Films/SnowFrames`。

## 未入库的大资产

以下文件体积较大或含本机绝对路径，保留在本机而不纳入仓库：

- `Content/`（约 407 MB，UE5.9 关卡 `L_SnowBellValley.umap`、材质与灯光资产）
- `Film/zero_frames/`（21 MB）、`Film/tail_frames/`（46 MB）、`Film/theme_frames/`（26 MB）、`Film/extra_shots/`（95 MB）、`Film/push_frames/`（86 MB）
- `SkillReference/`（16 MB，参考视频与合成素材包）
- 用户本地音乐源文件 `D:/系类/少年 你的剑太重了.m4a`（版权曲目，仅入库响度统一后的成片音轨）
