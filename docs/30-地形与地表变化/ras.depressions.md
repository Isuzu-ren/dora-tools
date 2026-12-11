# `ras.depressions`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/terrain.py`），实现依据见页末「已知坑」。

> 填洼深度与内流诊断：判断 flow/hand/catchment 能不能直接用这片 DEM

| | |
|---|---|
| 模块 | `terrain` · `src/dora/tools/terrain.py:674`（189 行） |
| 相关性 | ★★★ |
| 可迁移性 | A |
| 依赖 | numpy / scikit-image |
| 异常处理 | 函数内 `try/except`：异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Diagnose closed depressions and endorheic ground before any hydrological routing. Filling is what ras.flow / ras.hand / ras.catchment do silently; this tool reports how much terrain that filling invents, where the deepest sinks are, and whether the scene should be filled at all. Fill depth is `priority-flood filled DEM - original DEM`. A depression is a connected run of cells deeper than `min_depth`. The endorheic share is measured on the **original** DEM: the share of cells whose D8 flow path never reaches the scene border, i.e. whose water cannot leave the tile by surface runoff. That is the

## 这个工具做什么

先量这片地形有多少坑、每个坑多深、填平要多少水；再给出结论——能不能直接做流向和淹没分析，还是得先处理这些坑。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `dem_path` | str | 是 | — | DEM 路径 |
| `min_depth` | float | 否 | `0.1` | 多深算一个坑（米）。0.1 可滤掉大部分数据噪声 |
| `min_area_cells` | int | 否 | `1` | 洼地最小格数，小于它的当碎坑丢掉 |
| `deep_threshold` | float | 否 | `1.0` | 「深坑」的深度门槛（米），用于内流比例与警告 |
| `epsilon` | float | 否 | `0.0001` | 填洼时的抬升步长（米），给平地一个微梯度 |
| `out_dir` | str? | 否 | `None` | Directory for the outputs; defaults to the session temp directory |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `paths` | dict | Fill-depth raster and sink-id raster (0 = not a depression) |
| `stats` | dict | Depression count and area share, depth percentiles, storage volume, endorheic shares, local minima |
| `largest_sinks` | list | Ten largest depressions with area, max depth, spill elevation and location |
| `applicability` | dict | Level ok / caution / unsuitable, the reasons, and what to do instead |
| `warnings` | list | Human-readable red flags |
| `cell_size_m` | dict | Cell size used (degrees are converted to metres) |

## 依赖与运行

- 依赖：numpy / scikit-image
- 硬件：纯算法，CPU 毫秒级；无需 GPU
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.terrain import ras_depressions
import json

res = json.loads(ras_depressions(dem_path="dem.tif"))
print(res)
```

```json
{
  "name": "ras.depressions",
  "arguments": {
    "dem_path": "dem.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：Landslide4Sense 日本 DEM 的 900×900 子区（10 m）

```json
{
  "dem_path": "<temp_dir>/dem_flow_crop.tif",
  "out_dir": "<temp_dir>/dep"
}
```

### 示例输出

```json
{
  "tool": "ras.depressions",
  "paths": {
    "fill_depth": "<temp_dir>/dep/depression_fill_depth.tif",
    "sink_id": "<temp_dir>/dep/depression_sink_id.tif"
  },
  "stats": {
    "depression_count": 834,
    "depression_cells": 4550,
    "depression_share": 0.0056,
    "max_depth_m": 12.001,
    "depth_percentiles_m": {
      "p50": 1.001,
      "p90": 3.006,
      "p99": 7.002
    },
    "volume_m3": 1105014.2,
    "filled_cells": 45682,
    "endorheic_share": 0.9157,
    "endorheic_share_deep": 0.0056,
    "local_minima_cells": 40993,
    "flat_cells": 37959,
    "elevation_range_m": [
      22.0,
      420.0
    ],
    "deep_threshold_m": 1.0
  },
  "largest_sinks": [
    {
      "sink_id": 1,
      "cells": 519,
      "area_m2": 74950.16,
      "max_depth_m": 5.006,
      "mean_depth_m": 2.741,
      "volume_m3": 205463.38,
      "spill_elevation_m": 119.008,
      "centroid_rc": [
        341.3,
        867.6
      ],
      "bbox_rc": [
        315,
        843,
        365,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "sink_id": 2,
      "cells": 430,
      "area_m2": 62097.43,
      "max_depth_m": 7.003,
      "mean_depth_m": 2.623,
      "volume_m3": 162896.4,
      "spill_elevation_m": 35.004,
      "centroid_rc": [
        643.5,
        228.0
      ],
      "bbox_rc": [
        629,
        210,
        664,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "sink_id": 3,
      "cells": 190,
      "area_m2": 27438.4,
      "max_depth_m": 2.01,
      "mean_depth_m": 1.278,
      "volume_m3": 35059.85,
      "spill_elevation_m": 29.01,
      "centroid_rc": [
        704.0,
        115.4
      ],
      "bbox_rc": [
        697,
        108,
        712,
        "…（共 4 条，此处省略）"
      ]
    },
    "…（共 10 条，此处省略）"
  ],
  "whole_tile_sink": false,
  "applicability": {
    "level": "caution",
    "reasons": [
      "最深洼地 12.0 m：填洼会在这一片造出平地，HAND 与河网需抽查"
    ],
    "advice": "可填洼，但 HAND 与河网在深洼地附近要抽查；必要时用 `min_area_km2` 过滤假河道。",
    "affected_tools": [
      "ras.flow",
      "ras.hand",
      "ras.catchment",
      "…（共 4 条，此处省略）"
    ]
  },
  "warnings": [],
  "cell_size_m": {
    "x": 12.017180807112608,
    "y": 12.017180807112608,
    "note": null
  },
  "shape": [
    900,
    900
  ]
}
```

[![左：山影；右：填洼深度（越亮越深，黑 = 不需要填）](../../examples/30-地形与地表变化/ras.depressions/out.webp)](../../examples/30-地形与地表变化/ras.depressions/out.webp)

*左：山影；右：填洼深度（越亮越深，黑 = 不需要填）*（点击图片看原图）

> 834 个洼地、最深 12.001 m，但洼地只占 0.6% 面积。原始地形上有 92% 的水走不到图幅边界——不是大盆地，而是几百个小坑各自截住了一小片汇水；按深度过滤后只剩 0.6%，说明这些坑都很浅、填平即可。

耗时 6.32 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★★ —— 填洼深度与内流诊断：判断 flow/hand/catchment 能不能直接用这片 DEM
- **可迁移性**：A
- `fill_depth = 填洼后 − 原始`，量的是「为了排水要抬高多少」，不是「地表下凹多少」。它只回答一个问题：把这片 DEM 直接丢给 `ras.flow(fill=True)` 会造出多少假地形。内流比例在**原始 DEM** 上按 D8 能否走到图幅边界算，平地用填洼后的 ε 梯度打破平局——否则整片平原会报成 90% 内流（开发时就是这个坑）。

## 已知坑与建议

- **坑**：**图幅边界不是出水口时，整幅会被填成一个大坑**。实测 Landslide4Sense 的日本 DEM 切片（1384×1922、10 m）：最大洼地 127 km²、填深 114 m、98% 面积排不出图幅——这不是真内流盆地，是切片把河谷出口切掉了。看 `spill_elevation` 是否接近图幅最高点；`whole_tile_sink: true` 就是这个信号，先扩边或指定出水口再谈填洼。
- **建议**：判断能不能填洼看三个数：`max_depth_m` 配上 `depression_share`（>10 m 且成片占 5% 以上，基本不能直接用；单个深坑只算个案）、`endorheic_share_deep`（>20% 说明大片水本来就不出图幅）、`depression_share`（占比大说明填洼改动面大）。深洼地清单里的 `volume_m3` 是「填平要抹掉的蓄水量」，可直接与水库库容对比。

## 相关工具

- [`ras.flow`](ras.flow.md)
- [`ras.hand`](ras.hand.md)
- [`ras.catchment`](ras.catchment.md)
- [`ras.river_network`](ras.river_network.md)

---

[← 返回 30-地形与地表变化](README.md)　·　[工具总表](../../index/INDEX.md)
