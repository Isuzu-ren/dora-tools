# `vec.isolation_report`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/analysis.py`），实现依据见页末「已知坑」。

> 灾后路网断裂诊断：新增孤岛、碎片规模、基地可达性

| | |
|---|---|
| 模块 | `analysis` · `src/dora/tools/analysis.py:4526`（101 行） |
| 相关性 | ★★★ |
| 可迁移性 | A |
| 依赖 | networkx / geopandas |
| 异常处理 | 函数内 `try/except`：异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Report which parts of a road network get cut off after disaster blockages. Removes damaged edges, compares connectivity against the intact network, and lists every isolated island with its node count, road length and location. Give `origin` (a depot or rescue base) to answer "how much is still reachable from here" instead of "what is largest". Connectivity is node-based on an undirected graph: two parts that only touch at a damaged edge count as separated, which is what a field commander means by "the road is out". Islands are counted per pre-disaster component, so only fragments *created* by 

## 这个工具做什么

灾后把断掉的路从路网里去掉，看哪些地方跟主路网分开了：分成几块、每块多大、在什么位置。给一个指挥部坐标，还能算「从这里还能开到哪些地方」。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `graph_path` | str | 是 | — | 路网图文件路径 |
| `pixel_size_m` | float | 否 | `1.0` | 像元边长（米）。掩膜无地理参考时必须显式给出 |
| `origin` | ListInt | 否 | `None` | 救援基地/指挥部坐标 `[行, 列]`，会吸附到最近的路网 |
| `top_n` | int | 否 | `10` | 取前 n 项 |
| `max_snap_px` | int | 否 | `SNAP_BUFFER_PX` | 吸附容差（像素），超出即判吸附失败 |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `nodes_total` | int | Nodes in the graph |
| `edges_total` | int | Edges before any removal |
| `damaged_edges_removed` | int | How many blocked edges were dropped |
| `components_before` | int | Connected components with all edges present |
| `components_after` | int | Connected components after removing blocked edges |
| `fragmentation_before` | float | 1 - largest component's share of nodes, before |
| `fragmentation_after` | float | Same ratio, after removal |
| `largest_component_nodes_after` | int | Nodes in the largest surviving component |
| `island_count` | int | Fragments created by the blockages |
| `islands` | list | Each fragment's rank, node_count, edge_count, length_m, centroid_rc, bbox_rc |
| `origin_reachable_nodes` | int | Nodes still reachable from `origin`; only when given |
| `origin_unreachable_nodes` | int | Nodes cut off from `origin`; only when given |
| `origin_snap` | dict | snapped_rc, snap_distance_px, snap_failed |
| `island_geojson` | str|null | Edges of the listed islands, or null when nothing is cut off |

## 依赖与运行

- 依赖：networkx / geopandas
- 硬件：纯算法，CPU 毫秒级；无需 GPU
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.analysis import vec_isolation_report
import json

res = json.loads(vec_isolation_report(graph_path="input.tif"))
print(res)
```

```json
{
  "name": "vec.isolation_report",
  "arguments": {
    "graph_path": "input.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：Tokyo OSM 路网（300 节点 / 206 边），人为把 5% 的边标成损毁

```json
{
  "graph_path": "<work>/fixtures/graph_damaged.graphml",
  "pixel_size_m": 0.2,
  "top_n": 5,
  "origin": [
    -33956,
    -12520
  ]
}
```

### 示例输出

```json
{
  "tool": "vec.isolation_report",
  "nodes_total": 300,
  "edges_total": 206,
  "damaged_edges_removed": 10,
  "components_before": 102,
  "components_after": 110,
  "fragmentation_before": 0.8533,
  "fragmentation_after": 0.8633,
  "largest_component_nodes_after": 41,
  "island_count": 8,
  "islands": [
    {
      "rank": 0,
      "node_count": 2,
      "edge_count": 1,
      "length_m": 1.4,
      "centroid_rc": [
        -34166.0,
        -12474.0
      ],
      "bbox_rc": [
        -34167.0,
        -12548.0,
        -34165.0,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "rank": 1,
      "node_count": 2,
      "edge_count": 1,
      "length_m": 0.2,
      "centroid_rc": [
        -33986.5,
        -12428.0
      ],
      "bbox_rc": [
        -33996.0,
        -12456.0,
        -33977.0,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "rank": 2,
      "node_count": 1,
      "edge_count": 0,
      "length_m": 0.0,
      "centroid_rc": [
        -34134.0,
        -12532.0
      ],
      "bbox_rc": [
        -34134.0,
        -12532.0,
        -34134.0,
        "…（共 4 条，此处省略）"
      ]
    },
    "…（共 5 条，此处省略）"
  ],
  "island_geojson": "<temp_dir>/isolation_islands_d33b2c.geojson",
  "pixel_size_m": 0.2,
  "origin_snap": {
    "snapped_rc": [
      -33956,
      -12520
    ],
    "snap_distance_px": 0.0,
    "snap_failed": false
  },
  "origin_reachable_nodes": 41,
  "origin_unreachable_nodes": 259
}
```

[![灰：路网；红：断路后新增的孤立碎片](../../examples/50-矢量与空间关系/vec.isolation_report/out.webp)](../../examples/50-矢量与空间关系/vec.isolation_report/out.webp)

*灰：路网；红：断路后新增的孤立碎片*（点击图片看原图）

> 无损伤时 0 个孤岛；切 5% 后报出 8 个新增碎片。注意示例图的 `length` 是坐标步数而非米，`pixel_size_m` 只影响长度换算。

耗时 0.07 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★★ —— 灾后路网断裂诊断：新增孤岛、碎片规模、基地可达性
- **可迁移性**：A
- 只报告**因断路新增**的碎片：把每个灾前分量拆开，最大块之外的部分才算孤岛。输入图本身不连通（矢量路网常见，实测示例图 300 节点有 102 个分量）时 `islands` 为空是正常的——此时看 `components_before/after` 与 `fragmentation` 更有用。连通性只看拓扑、不看绕行距离：断一座桥后要绕 30 km 的两岸仍算两个孤岛，这是有意的。

## 已知坑与建议

- **坑**：`fragmentation` 是**节点口径**（1 − 最大分量节点数 / 总节点数）。节点在路口密集、在长直路段稀疏，所以它不等于面积或人口占比。要换算成「多少人被隔离」，得把孤岛GeoJSON 叠人口或居民点（`vec.intersect` + `poi.*`）。
- **建议**：给 `origin`（指挥部/仓库）时返回「从这里还能到多少节点」，比「最大碎片是谁」更接近实际调度问题。实测 300 节点 / 206 边的矢量路网：无损伤 0.02 s、切断 5% 的边 0.05 s（报出 8 个新增孤岛）。

## 相关工具

- [`vec.repair_min_edges`](vec.repair_min_edges.md)
- [`vec.betweenness`](vec.betweenness.md)
- [`vec.service_area`](vec.service_area.md)
- [`vec.intersect`](vec.intersect.md)

---

[← 返回 50-矢量与空间关系](README.md)　·　[工具总表](../../index/INDEX.md)
