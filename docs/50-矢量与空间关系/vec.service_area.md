# `vec.service_area`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/analysis.py`），实现依据见页末「已知坑」。

> 沿路网的等距/等时服务区，设施覆盖与盲区评估

| | |
|---|---|
| 模块 | `analysis` · `src/dora/tools/analysis.py:4659`（137 行） |
| 相关性 | ★★★ |
| 可迁移性 | A |
| 依赖 | networkx / shapely |
| 异常处理 | 函数内 `try/except`：异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Compute the area reachable from one or more facilities along the road network within a distance budget (an isochrone-style service area). Damaged edges are excluded by default, so the result reflects the post-disaster network rather than the pre-disaster map. Reach is measured along the road centreline, not as a straight-line buffer. An edge that is only partly inside the budget contributes its in-budget share, linearly interpolated.

## 这个工具做什么

从一个仓库或救援点出发，沿路走 N 米能覆盖到哪些路，画出服务范围，看哪里是盲区。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `graph_path` | str | 是 | — | 路网图文件路径 |
| `origins` | list[list[int]] | 是 | — | 设施坐标列表 `[[行, 列], ...]`，每个都会吸附到最近的路口 |
| `radius_m` | float | 否 | `1000.0` | 半径（米） |
| `pixel_size_m` | float | 否 | `1.0` | 像元边长（米）。掩膜无地理参考时必须显式给出 |
| `drop_damaged` | bool | 否 | `True` | 是否剔除已标记受损的边 |
| `max_snap_px` | int | 否 | `SNAP_BUFFER_PX` | 吸附容差（像素），超出即判吸附失败 |
| `hull` | bool | 否 | `True` | 是否输出可达路网的凸包（面积是上界） |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `radius_m` | float | Travel budget echoed back |
| `radius_px` | float | The same budget converted to pixels |
| `pixel_size_m` | float | Pixel size used for the conversion |
| `drop_damaged` | bool | Whether damaged edges were excluded |
| `origins` | list | Per-origin input_rc, snapped_rc, snap_distance_px, snap_failed, reachable_nodes, reachable_length_m |
| `origins_used` | int | Origins that snapped successfully |
| `reachable_nodes` | int | Union of reachable nodes over all origins |
| `reachable_length_m` | float | Road length reachable across all origins |
| `hull_area_km2` | float|null | Convex hull area; an upper bound, not the true served area |
| `hull_note` | str | Reminder that the hull overestimates coverage |
| `service_edges_geojson` | str|null | Fully reachable edges |
| `service_hull_geojson` | str|null | Hull polygon |

## 依赖与运行

- 依赖：networkx / shapely
- 硬件：纯算法，CPU 毫秒级；无需 GPU
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.analysis import vec_service_area
import json

res = json.loads(vec_service_area(graph_path="input.tif", origins="input.tif"))
print(res)
```

```json
{
  "name": "vec.service_area",
  "arguments": {
    "graph_path": "input.tif",
    "origins": "input.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：Tokyo OSM 路网（300 节点 / 206 边），起点取最大分量的枢纽节点

```json
{
  "graph_path": "<work>/fixtures/graph.graphml",
  "origins": [
    [
      -33956,
      -12520
    ]
  ],
  "radius_m": 500,
  "pixel_size_m": 0.2
}
```

### 示例输出

```json
{
  "tool": "vec.service_area",
  "radius_m": 500.0,
  "radius_px": 2500.0,
  "pixel_size_m": 0.2,
  "drop_damaged": true,
  "origins": [
    {
      "origin_index": 0,
      "input_rc": [
        -33956,
        -12520
      ],
      "snapped_rc": [
        -33956,
        -12520
      ],
      "snap_distance_px": 0.0,
      "snap_failed": false,
      "reachable_nodes": 44,
      "reachable_length_m": 23.48
    }
  ],
  "origins_used": 1,
  "reachable_nodes": 44,
  "reachable_length_m": 23.48,
  "hull_area_km2": 0.004082,
  "hull_note": "凸包上界：路网稀疏时远大于实际沿路覆盖的面积",
  "service_edges_geojson": "<temp_dir>/service_edges_378bb7.geojson",
  "service_hull_geojson": "<temp_dir>/service_hull_48d416.geojson"
}
```

[![灰：路网；蓝：500 m 预算内可达的路段](../../examples/50-矢量与空间关系/vec.service_area/out.webp)](../../examples/50-矢量与空间关系/vec.service_area/out.webp)

*灰：路网；蓝：500 m 预算内可达的路段*（点击图片看原图）

> 可达 44 个节点 / 23.48 m；凸包 0.004082 km²（上界）。示例图的边长是坐标步数，半径因此偏大——真实业务要先确认 `length` 的单位。

耗时 0.29 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★★ —— 沿路网的等距/等时服务区，设施覆盖与盲区评估
- **可迁移性**：A
- 距离沿**路网中心线**算，不是直线缓冲。**不区分方向与通行能力**：单行道、限重桥、拥堵都不建模，`radius_m` 是「沿路走多远」，不是「开车几分钟」。要做等时圈，先按路段限速把 `length` 换成时间再调。

## 已知坑与建议

- **坑**：`origins` 吸附到最近的**路口/端点**而不是边中点（多设施合并需要稳定的节点编号），`snap_distance_px` 就是这次吸附的偏差，超过 `max_snap_px` 判失败。`hull_area_km2` 是凸包，**是上界不是覆盖面积**——路网放射状时能差好几倍。
- **建议**：跨界的边按剩余预算线性折算（走 60% 就计 60%），所以 `reachable_length_m` 是连续值、不是整边之和；多设施时 `reachable_nodes` 取并集、边长取每条边的最大贡献，不重复计。实测 300 节点图 0.03–0.04 s。

## 相关工具

- [`vec.isolation_report`](vec.isolation_report.md)
- [`vec.graph_shortest_path`](vec.graph_shortest_path.md)
- [`vec.buffer`](vec.buffer.md)
- [`poi.filter_by_damage`](../80-POI-点位/poi.filter_by_damage.md)

---

[← 返回 50-矢量与空间关系](README.md)　·　[工具总表](../../index/INDEX.md)
