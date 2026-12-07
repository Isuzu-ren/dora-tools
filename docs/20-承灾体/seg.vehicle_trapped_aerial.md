# `seg.vehicle_trapped_aerial`

> 应急救援：受困目标

| | |
|---|---|
| 模块 | `perception` · `src/dora/tools/perception.py:1014`（3 行） |
| 相关性 | ★★ |
| 可迁移性 | C（0.03 m 航拍） |
| 依赖 | 模型 DPT-aerial |
| 异常处理 | **无统一包装**：异常会直接抛出（MCP 层表现为 tool error） |

## 源码中的原话

> Segment trapped vehicle areas from post-disaster optical airborne image. Spatial resolution: 0.03m.

## 这个工具做什么

在航拍图上找出被困的车辆，辅助救援定位。

## 输入

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|:-:|---|---|
| `post_image_path` | str | 是 | — | 灾后影像路径 |

## 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `mask_path` | str | Path to vehicle_trapped mask (255 = vehicle_trapped) |
| `classes` | dict | {10: "vehicle_trapped"} |

**落盘产物**：`mask_path`（位于 `--temp_dir` 下，文件名带 6 位哈希）

## 依赖与运行

- 依赖：模型 DPT-aerial
- 硬件：需模型权重；CPU 可跑但慢（秒级/MP），建议 GPU（未实测）
- 输入：栅格 GeoTIFF/PNG；矢量 GeoJSON

## 调用

```python
from dora.tools.perception import seg_vehicle_trapped_aerial
import json

res = json.loads(seg_vehicle_trapped_aerial(post_image_path="post.tif"))
print(res)
```

```json
{
  "name": "seg.vehicle_trapped_aerial",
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

[![示例输入](../../examples/20-承灾体/seg.vehicle_trapped_aerial/in.webp)](../../examples/20-承灾体/seg.vehicle_trapped_aerial/in.webp)

### 示例输出

```json
{
  "mask_path": "<temp_dir>/seg_vehicle_trapped_aerial_mask_df7a47.png",
  "classes": {
    "10": "vehicle_trapped"
  },
  "mask_value": 255,
  "_meta": {
    "forward_ms": 17682.47
  },
  "tool": "seg.vehicle_trapped_aerial"
}
```

[![示例输出](../../examples/20-承灾体/seg.vehicle_trapped_aerial/out.webp)](../../examples/20-承灾体/seg.vehicle_trapped_aerial/out.webp)

*示例输出*（点击图片看原图）

耗时 22.96 s（本机 8 核 CPU，无 GPU）。

## 适用边界

- **相关性**：★★ —— 应急救援：受困目标
- **可迁移性**：C（0.03 m 航拍）
- 输入契约与新数据不兼容，直接推会静默失效；本件未做专项实测，判断依据是代码契约（波段 / 视角 / 分辨率）。
- 本域统一的输入口径（分辨率 / 时相 / 是否实测）见 [README 的「实测口径」表](README.md#实测口径)

---

[← 返回 20-承灾体](README.md)　·　[工具总表](../../index/INDEX.md)
