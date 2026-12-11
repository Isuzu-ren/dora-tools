# `vec.betweenness`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/analysis.py`），实现依据见页末「已知坑」。

> 路网关键节点与路段排序（介数），找桥梁、咽喉与值守点

| | |
|---|---|
| 模块 | `analysis` · `src/dora/tools/analysis.py:4541`（84 行） |
| 相关性 | ★★★ |
| 可迁移性 | A |
| 依赖 | networkx |
| 异常处理 | 函数内 `try/except`：异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Rank nodes and edges of a road network by betweenness centrality: how many shortest paths run through them. High scores mark the bridges, chokepoints and junctions whose loss splits the network, so this is the "where to guard / where to pre-position" list. Exact centrality is O(V*E); pass `sample_k` to estimate it on large graphs (Brandes sampling).

## 这个工具做什么

给路网里每个路口和路段打分，分数越高说明越多条路线要经过它——也就是桥、咽喉、必经之路，用来决定先守哪里、物资放哪里。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `graph_path` | str | 是 | — | 路网图文件路径 |
| `top_k` | int | 否 | `10` | 取前 k 个 |
| `weight` | str | 否 | `'length'` | 权重 |
| `sample_k` | int | 否 | `0` | 采样源点数；>0 时用近似介数，结果标记 `approximate` |
| `drop_damaged` | bool | 否 | `False` | 是否剔除已标记受损的边 |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `nodes_total` | int | Nodes in the graph |
| `edges_total` | int | Edges after optional removal of damaged ones |
| `weight` | str | "length" or "none", echoing the cost used |
| `approximate` | bool | True when `sample_k` was used |
| `sample_k` | int | Source nodes sampled; 0 for an exact run |
| `top_nodes` | list | Each node's id, score, degree and xy_rc |
| `top_edges` | list | Each edge's u, v, score, length_px, damaged flag and endpoints |
| `critical_edges_geojson` | str|null | The returned top edges as GeoJSON, for mapping |

## 依赖与运行

- 依赖：networkx
- 硬件：纯算法，CPU 毫秒级；无需 GPU
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.analysis import vec_betweenness
import json

res = json.loads(vec_betweenness(graph_path="input.tif"))
print(res)
```

```json
{
  "name": "vec.betweenness",
  "arguments": {
    "graph_path": "input.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：Tokyo OSM 路网（300 节点 / 206 边）

```json
{
  "graph_path": "<work>/fixtures/graph.graphml",
  "top_k": 5
}
```

### 示例输出

```json
{
  "tool": "vec.betweenness",
  "nodes_total": 300,
  "edges_total": 206,
  "weight": "length",
  "approximate": false,
  "sample_k": 0,
  "top_nodes": [
    {
      "node": 76,
      "score": 0.011829,
      "degree": 4,
      "xy_rc": [
        -33971,
        -12524
      ]
    },
    {
      "node": 102,
      "score": 0.01046,
      "degree": 4,
      "xy_rc": [
        -33962,
        -12523
      ]
    },
    {
      "node": 69,
      "score": 0.006801,
      "degree": 4,
      "xy_rc": [
        -34034,
        -12551
      ]
    },
    "…（共 5 条，此处省略）"
  ],
  "top_edges": [
    {
      "u": 76,
      "v": 102,
      "score": 0.007893,
      "length_px": 1.0,
      "damaged": false,
      "xy_u": [
        -33971,
        -12524
      ],
      "xy_v": [
        -33962,
        -12523
      ]
    },
    {
      "u": 69,
      "v": 76,
      "score": 0.007113,
      "length_px": 3.0,
      "damaged": false,
      "xy_u": [
        -34034,
        -12551
      ],
      "xy_v": [
        -33971,
        -12524
      ]
    },
    {
      "u": 76,
      "v": 189,
      "score": 0.007023,
      "length_px": 5.0,
      "damaged": false,
      "xy_u": [
        -33971,
        -12524
      ],
      "xy_v": [
        -33913,
        -12687
      ]
    },
    "…（共 5 条，此处省略）"
  ],
  "critical_edges_geojson": "<temp_dir>/critical_edges_2bdaf8.geojson"
}
```

[![灰：路网；橙：介数最高的 5 条边](../../examples/50-矢量与空间关系/vec.betweenness/out.webp)](../../examples/50-矢量与空间关系/vec.betweenness/out.webp)

*灰：路网；橙：介数最高的 5 条边*（点击图片看原图）

> 介数最高的节点是 76 号（度 4，score 0.011829）——路口越「必经」，分数越高。

耗时 0.07 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★★ —— 路网关键节点与路段排序（介数），找桥梁、咽喉与值守点
- **可迁移性**：A
- 介数衡量的是**最短路径经过它的次数**，不是「这条路多重要」的全部。一条绕得很远的备用路介数可能很低，灾时却是唯一通道——要和 `vec.isolation_report` 一起看：先看断开后是否新增孤岛，再看介数排序。

## 已知坑与建议

- **坑**：`weight="length"` 按边长加权，而边长的单位取决于图的来源：从影像骨架建的图是**像素**，从矢量路网建的图是**坐标单位**。排序通常一致，但归一化后的数值不可跨数据集比较。
- **建议**：精确介数 O(V·E)：300 节点 / 206 边 0.16 s。上万节点要用 `sample_k`（如 200）近似，返回 `approximate: true` 时只用于排序、不要报绝对值。桥上设防、物资前置点、通信中继都按这个排序挑。

## 相关工具

- [`vec.isolation_report`](vec.isolation_report.md)
- [`vec.repair_min_edges`](vec.repair_min_edges.md)
- [`vec.build_graph`](vec.build_graph.md)
- [`vec.graph_shortest_path`](vec.graph_shortest_path.md)

---

[← 返回 50-矢量与空间关系](README.md)　·　[工具总表](../../index/INDEX.md)
