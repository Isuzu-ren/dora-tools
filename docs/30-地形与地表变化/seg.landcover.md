# `seg.landcover`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/perception.py`），实现依据见页末「已知坑」。

> 七类地表覆盖一次出全（背景/建筑/道路/水/裸地/林地/农田），承灾体底图与地类面积

| | |
|---|---|
| 模块 | `perception` · `src/dora/tools/perception.py:734`（30 行） |
| 相关性 | ★★★ |
| 可迁移性 | B（≥3 m 退化） |
| 依赖 | 模型 DPT-landcover |
| 异常处理 | 函数内 `try/except`：异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Classify every pixel of a single-temporal optical satellite image into a land-cover class. This opens the full 8-channel land-cover head; seg.vegetation is only a two-class filter on it. Spatial resolution: 0.3m-1.0m.

## 这个工具做什么

把影像里每个像元归进七类地物——背景、建筑、道路、水体、裸地、林地、农田，并给出各类占多大比例。相当于把「植被」那件工具背后的分类器整个打开，可当承灾体底图。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `image_path` | str | 是 | — | 输入栅格路径（GeoTIFF / PNG；PNG 无地理参考） |
| `focus_classes` | str | 否 | `''` | 额外输出一张二值掩膜的类别 id，逗号分隔，如 `1,2`（建筑+道路）；留空则只出类别图 |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `mask_path` | str | Path to the class map (0-7, uint8; GeoTIFF when the input carries a CRS) |
| `classes` | dict | Mapping of class ids to names |
| `class_share` | dict | Share of all pixels per class, in percent |
| `dominant_class` | str | Name of the class covering the most pixels |
| `focus_mask_path` | str | Binary mask (255) of `focus_classes`; present only when requested |

**落盘产物**：`mask_path`、`focus_mask_path`（位于 `--temp_dir` 下，文件名带 6 位哈希）

## 依赖与运行

- 依赖：模型 DPT-landcover
- 硬件：需模型权重；CPU 可跑但慢（秒级/MP），建议 GPU（未实测）
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.perception import seg_landcover
import json

res = json.loads(seg_landcover(image_path="input.tif"))
print(res)
```

```json
{
  "name": "seg.landcover",
  "arguments": {
    "image_path": "input.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：xbd guatemala_volcano_00000004 灾后影像（0.8 m，1024²，RGB）

```json
{
  "image_path": "<DORA_DATA>/images/xbd_agent_benchv1/post/guatemala_volcano_00000004_post.png"
}
```

[![示例输入](../../examples/30-地形与地表变化/seg.landcover/in.webp)](../../examples/30-地形与地表变化/seg.landcover/in.webp)

### 示例输出

```json
{
  "tool": "seg.landcover",
  "mask_path": "<temp_dir>/seg_landcover_map_586cfc.png",
  "classes": {
    "0": "background",
    "1": "building",
    "2": "road",
    "3": "water",
    "4": "barren",
    "5": "forest",
    "6": "agriculture"
  },
  "class_share": {
    "background": 40.23,
    "building": 2.11,
    "road": 0.01,
    "water": 2.05,
    "barren": 41.5,
    "forest": 14.1,
    "agriculture": 0.0
  },
  "dominant_class": "barren",
  "note": "Class ids follow the seven LoveDA classes; id 7 of the 8-channel head is never predicted.",
  "_meta": {
    "forward_ms": 17181.99
  }
}
```

[![影像｜类别图（背景留黑）｜叠加](../../examples/30-地形与地表变化/seg.landcover/out.webp)](../../examples/30-地形与地表变化/seg.landcover/out.webp)

*影像｜类别图（背景留黑）｜叠加*（点击图片看原图）

> 本景各类占比：background 40.23%、building 2.11%、water 2.05%、barren 41.5%、forest 14.1%。背景类不着色，中间图留黑的地方就是 background——它既装硬化地面也装阴影，通常占四成以上，不能当成「没分出来」。

耗时 21.16 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★★ —— 七类地表覆盖一次出全（背景/建筑/道路/水/裸地/林地/农田），承灾体底图与地类面积
- **可迁移性**：B（≥3 m 退化）
- 训练于 0.3–0.5 m 亚米级正射影像。**3.5 m 的 PlanetScope 上几乎只输出三类**（实测 766×777 像元：背景 74.3%、建筑 20.5%、道路 5.1%，水/裸地/林地/农田全为 0）——分辨率不够时不要拿它做地类面积统计。0.3 m 航拍同样会偏：路面整幅归进 background、道路类实测低于 0.01%，因为视角与训练域不同。

## 已知坑与建议

- **坑**：第 0 类 background 是**兜底类**，既装硬化地面也装阴影与废墟，实测占 40–74%，**不能当「未分类」丢掉**。另两层不可信：① 林地与农田几乎不分——农田为主的影像里 forest 占 93.8%、agriculture 为 0；② 水体只在亚米级上被认出（0.8 m 灾后影像 3.5%），3.5 m 上恒为 0，所以它**不能替代 seg.flood 做水体基线**。
- **建议**：要二值掩膜时直接给 `focus_classes`（如 `1,2` 取建筑+道路），比先出类别图再用 `ras.threshold` 少一步；`class_share` 已按全图像元算好百分比，可直接进表。做承灾体底图前先在一小块上核对类别落点。

## 相关工具

- [`seg.vegetation`](seg.vegetation.md)
- [`ras.area`](../40-栅格分析/ras.area.md)
- [`vec.raster_stats`](../50-矢量与空间关系/vec.raster_stats.md)
- [`vis.overlay_mask`](../70-制图与报告/vis.overlay_mask.md)

---

[← 返回 30-地形与地表变化](README.md)　·　[工具总表](../../index/INDEX.md)
