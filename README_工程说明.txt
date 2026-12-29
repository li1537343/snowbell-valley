听雪钟谷  |  Unreal Engine 5.9

直接观看
打开同目录下的 SnowBellValley.mp4。成片为 1920 × 824、24 帧/秒、12 秒，无音轨。Previews 目录下有三张单镜头预览。

在 UE 中编辑
1. 用 UE 5.9 打开 SnowBellValley.uproject。首次打开时请等待着色器编译完成。
2. 默认地图是 Content/Valley/Maps/L_SnowBellValley。如编辑器停在其他地图，可以在内容浏览器中双击此地图。
3. 在 Content/Valley/Cinematics 中双击 LS_ListeningToSnow。启用相机切换轨道上的视口锁定按钮，将时间游标拖回第 0 帧，按空格播放。
4. 展开各相机的 Transform 轨道可修改运镜。修改后请另存序列，保留原镜头。

时间线（24 帧/秒）
000–083  悬钟近景  CAM_02_Bronze
084–203  峡谷全景  CAM_01_Valley
204–287  残钟特写  CAM_03_Fallen

场景说明
依据参考录屏重建三个场景镜头，略去录屏操作界面。红衣人物为静态模型。视频按序列相机关键帧逐帧采集，飘雪按帧控制。工程内飘雪使用实时材质，预览时每一片雪的位置会与成片有差异。
模型来自 E:\hy3d\听雪钟谷_混元3D上传。场景使用的网格、贴图、材质、地图和序列都放在 Content 下，打开工程不需要重新导入原始模型。
