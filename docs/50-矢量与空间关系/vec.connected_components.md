# `vec.connected_components`

> 数淹没片数、损毁建筑栋数

| | |
|---|---|
| 模块 | `analysis` · `src/dora/tools/analysis.py:1918`（36 行） |
| 相关性 | ★★ |
| 可迁移性 | A |
| 依赖 | geo |
| 异常处理 | 有 `_tool_guard`：输入文件缺失时返回空结果，其他异常转成 `{"error": ...}` 返回 |

## 源码中的原话

> Count connected components of a vector layer (features that touch, overlap, or lie within `tolerance_m` of each other), or of a raster mask. For vectors the components are built on geometry contact: polygons sharing an edge, lines sharing an endpoint, or any pair closer than `tolerance_m` fall into the same component. This counts components, not features — 200 touching building footprints are one component. Empty geometries are excluded and counted separately.

## 这个工具做什么

把地图上的图形按「挨不挨着」分组，数出一共有几片——200 栋连成一片的房子算 1 片，不是 200 片。栅格掩膜和矢量图层都能用。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `vector_path` | str | 是 | — | 矢量路径（GeoJSON） |
| `tolerance_m` | float | 否 | `0.0` | 距离容差（米）：两要素近于此值就算连通。经纬度图层会先投影再量 |
| `pixel_size_m` | float? | 否 | `None` | 像元边长（米）。掩膜无地理参考时必须显式给出 |
| `return_labels` | bool | 否 | `True` | 是否额外输出带 `component` 列的图层（便于接 dissolve 或出图） |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `count` | int | Number of connected components |
| `feature_count` | int | Number of input features |
| `mode` | str | "vector" or "raster" |
| `tolerance_m` | float | Distance threshold actually applied |
| `empty_features` | int | Features skipped because their geometry is empty |
| `components` | list | Ten largest components with feature count, geometry types, area, length and bbox |
| `labels_path` | str|null | Layer with a `component` column, when requested and vector input |
| `vector_path` | str | Echo of the input path |

**落盘产物**：`labels_path`、`vector_path`（位于 `--temp_dir` 下，文件名带 6 位哈希）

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

数据：Tokyo OSM 建筑面 79 个（EPSG:6677，坐标单位为米）

```json
{
  "vector_path": "<work>/fixtures/buildings.geojson",
  "tolerance_m": 1.0
}
```

### 示例输出

```json
{
  "tool": "vec.connected_components",
  "count": 61,
  "feature_count": 79,
  "mode": "vector",
  "tolerance_m": 1.0,
  "empty_features": 0,
  "components": [
    {
      "component": 1,
      "feature_count": 9,
      "geometry_types": [
        "Polygon"
      ],
      "area_m2": 662.15,
      "length_m": 309.78,
      "bbox": [
        -12431.699,
        -33943.943,
        -12400.0,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "component": 2,
      "feature_count": 5,
      "geometry_types": [
        "Polygon"
      ],
      "area_m2": 1050.13,
      "length_m": 349.77,
      "bbox": [
        -12624.423,
        -34003.851,
        -12580.786,
        "…（共 4 条，此处省略）"
      ]
    },
    {
      "component": 3,
      "feature_count": 2,
      "geometry_types": [
        "Polygon"
      ],
      "area_m2": 334.51,
      "length_m": 107.72,
      "bbox": [
        -12434.461,
        -33982.665,
        -12407.03,
        "…（共 4 条，此处省略）"
      ]
    },
    "…（共 10 条，此处省略）"
  ],
  "labels_path": "<temp_dir>/components_ca5d09.geojson",
  "vector_path": "<work>/fixtures/buildings.geojson",
  "units": "metres"
}
```

[![同色 = 同一个连通分量（1 m 容差）](../../examples/50-矢量与空间关系/vec.connected_components/out.webp)](../../examples/50-矢量与空间关系/vec.connected_components/out.webp)

*同色 = 同一个连通分量（1 m 容差）*（点击图片看原图）

> 79 个面并成 61 片；tol=0 时是 78 片——只有一对共边。矢量分支按几何接触建图，不是数要素条数。

耗时 0.13 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★ —— 数淹没片数、损毁建筑栋数
- **可迁移性**：A
- 矢量分支按**几何接触**建图：共享边、共享端点、重叠、或距离 ≤ `tolerance_m` 都算连通。这是 GIS 里「多边形连通」的常规口径，但不等于「同一片」——两个只在角上碰到的面也算一个分量（`intersects` 语义，不是 `overlaps`）。栅格分支仍是 8 连通标号。

## 已知坑与建议

- **坑**：`tolerance_m` 按**米**算：经纬度图层会先投影到本地 UTM 再量距离（0.001° 约 111 m，不是 0.001）。无 CRS 的像素坐标图层要显式给 `pixel_size_m`，否则容差就是坐标单位、`area_m2`/`length_m` 返回 `null`。
- **建议**：实测 Tokyo OSM：79 个建筑面在 tol=0 时是 78 个分量（只有一对共边），tol=1 m 时并成 61 个；210 条道路是 14 个分量、最大一块 196 条。数「几片独立积水」仍建议喂栅格掩膜（无拓扑歧义），矢量的价值在于 `labels_path` 的 `component` 列——可以直接接 `vec.dissolve`。

## 相关工具

- [`vec.build_graph`](vec.build_graph.md)
- [`vec.dissolve`](vec.dissolve.md)
- [`ras.vectorize`](../40-栅格分析/ras.vectorize.md)
- [`mask.compose_multiclass`](../40-栅格分析/mask.compose_multiclass.md)

---

[← 返回 50-矢量与空间关系](README.md)　·　[工具总表](../../index/INDEX.md)
