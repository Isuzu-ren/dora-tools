# `vec.connected_components`

> 数淹没片数、损毁建筑栋数

| | |
|---|---|
| 模块 | `analysis` · `src/dora/tools/analysis.py:1903`（39 行） |
| 相关性 | ★★ |
| 可迁移性 | A |
| 依赖 | geo |
| 异常处理 | 有 `_tool_guard`：输入文件缺失时返回空结果，其他异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Summarize the connected components based on vector GeoJSON or a raster mask.

## 这个工具做什么

数一数范围图里有多少个互不相连的块。有几片独立积水、几处独立损毁，靠它数——只对栅格掩膜可靠，矢量输入返回的是图斑个数。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `vector_path` | str | 是 | — | 矢量路径（GeoJSON） |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `count` | int | Number of polygons/components |

## 依赖与运行

- 依赖：geo
- 硬件：纯算法，CPU 毫秒级；无需 GPU
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.analysis import vec_connected_components
import json

res = json.loads(vec_connected_components(vector_path="admin.geojson"))
print(res)
```

```json
{
  "name": "vec.connected_components",
  "arguments": {
    "vector_path": "admin.geojson"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：images/heatisland/09LD1638/osm/buildings.geojson（79 个建筑面，已转 EPSG:6677）

```json
{
  "vector_path": "<work>/fixtures/buildings.geojson"
}
```

### 示例输出

```json
{
  "tool": "vec.connected_components",
  "count": 79,
  "vector_path": "<work>/fixtures/buildings.geojson",
  "mode": "vector"
}
```

耗时 0.01 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★ —— 数淹没片数、损毁建筑栋数
- **可迁移性**：A
- **只对栅格输入真的数连通块**（8 连通标号）。矢量输入时直接返回要素条数 `len(gdf)`，不是连通分量——200 个互相挨着的碎片会报成 200 个。

## 已知坑与建议

- **坑**：矢量的「连通」在拓扑上有歧义（共享边算不算连通、点接触算不算），所以实现干脆没做。真需要时把矢量栅格化后再调，或先在 GIS 里做 dissolve。
- **建议**：数「几片独立积水」这类问题，喂栅格掩膜最可靠；喂 GeoJSON 得到的是图斑个数。

## 相关工具

- [`vec.build_graph`](vec.build_graph.md)
- [`ras.vectorize`](../40-栅格分析/ras.vectorize.md)
- [`mask.compose_multiclass`](../40-栅格分析/mask.compose_multiclass.md)

---

[← 返回 50-矢量与空间关系](README.md)　·　[工具总表](../../index/INDEX.md)
