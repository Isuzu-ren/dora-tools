# `seg.helicopter`

> ★ **本地扩展**：本件不在上游 DORA 的 108 件之内，由本仓库新增（`src/dora/tools/perception.py`），实现依据见页末「已知坑」。

> **与本项目无关**：本件不在水旱预警链路上，保留仅为台账完整（上游 108 件逐一对得上）。

> 直升机目标提取，起降点与空中力量核对

| | |
|---|---|
| 模块 | `perception` · `src/dora/tools/perception.py:672`（2 行） |
| 相关性 | ○ |
| 可迁移性 | D（业务无关） |
| 依赖 | 模型 DPT-isaid |
| 异常处理 | **无统一包装**：异常会直接抛出（MCP 层表现为 tool error） |

## 源码中的原话

> Segment helicopters from post-disaster optical satellite image. Spatial resolution: 0.5m-1.0m.

## 这个工具做什么

在影像上找直升机，用来定位空中救援力量，或核对停机坪、临时起降点有没有飞机。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `post_image_path` | str | 是 | — | 灾后影像路径 |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `mask_path` | str | Path to binary helicopter mask (255 = helicopter) |
| `classes` | dict | {10: helicopter} |

**落盘产物**：`mask_path`（位于 `--temp_dir` 下，文件名带 6 位哈希）

## 依赖与运行

- 依赖：模型 DPT-isaid
- 硬件：需模型权重；CPU 可跑但慢（秒级/MP），建议 GPU（未实测）
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.perception import seg_helicopter
import json

res = json.loads(seg_helicopter(post_image_path="post.tif"))
print(res)
```

```json
{
  "name": "seg.helicopter",
  "arguments": {
    "post_image_path": "post.tif"
  }
}
```

## 示例

> 下面这组是**真跑出来的**：输入取自 DORA 数据根里的真实影像，输出是工具原样返回。路径用 `<DORA_DATA>` / `<temp_dir>` 占位，换机器照抄即可。

### 示例输入

数据：xbd guatemala_volcano_00000004 灾后影像（0.8 m，1024²，RGB）

```json
{
  "post_image_path": "<DORA_DATA>/images/xbd_agent_benchv1/post/guatemala_volcano_00000004_post.png"
}
```

[![示例输入](../../examples/90-其他感知/seg.helicopter/in.webp)](../../examples/90-其他感知/seg.helicopter/in.webp)

### 示例输出

```json
{
  "mask_path": "<temp_dir>/seg_helicopter_mask_df7a47.png",
  "mask_value": 255,
  "_meta": {
    "forward_ms": 17425.06
  },
  "tool": "seg.helicopter"
}
```

[![影像｜直升机掩膜｜叠加（本景无直升机，掩膜为空）](../../examples/90-其他感知/seg.helicopter/out.webp)](../../examples/90-其他感知/seg.helicopter/out.webp)

*影像｜直升机掩膜｜叠加（本景无直升机，掩膜为空）*（点击图片看原图）

> 本景命中 0 像元。本地没有含直升机的影像，**未做正样本验证**——这条只证明链路通、无目标时输出空掩膜，不证明类别 id 落在直升机上。

耗时 21.47 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：○ —— 直升机目标提取，起降点与空中力量核对
- **可迁移性**：D（业务无关）
- iSAID 16 类里的第 10 类，0.5–1 m 正射影像。**本地没有含直升机的影像，未做正样本验证**——只能查到「链路通、无目标时输出 0 像元」。用法限定为筛候选、由人工确认，不要直接报数。

## 已知坑与建议

- **建议**：与 `seg.plane`、`seg.ship` 共用同一份 iSAID 权重；三者一起跑不会额外占显存。小目标统计建议把掩膜转点（`vec.centroid`）再计数，避免一块目标被算成多个图斑。

## 相关工具

- [`seg.plane`](seg.plane.md)
- [`seg.ship`](seg.ship.md)
- [`vec.centroid`](../50-矢量与空间关系/vec.centroid.md)
- [`poi.to_vector`](../80-POI-点位/poi.to_vector.md)

---

[← 返回 90-其他感知](README.md)　·　[工具总表](../../index/INDEX.md)
