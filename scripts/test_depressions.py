#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ras.depressions 的合成 DEM 回归测试。

    python scripts/test_depressions.py

三个场景都有解析解：
- 平地 + 高斯碗：体积 = ∫ 3·exp(-r²/50) dA ≈ 47124 m³（10 m 像元）
- 全封闭盆地：z = 0.05·r²，最深填洼 ≈ 18 m，内流接近全幅
- 纯平地：无洼地、内流 0（平地不能被当成内流区）
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TMP = Path(tempfile.mkdtemp(prefix="dora_dep_"))
sys.argv = [sys.argv[0], "--temp_dir", str(TMP)]

PASS = FAIL = 0


def check(name: str, got, want, tol: float = 0.0) -> None:
    global PASS, FAIL
    if tol and isinstance(got, (int, float)) and isinstance(want, (int, float)):
        ok = abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  got={got!r} want={want!r}"))
    if ok:
        PASS += 1
    else:
        FAIL += 1


def check_true(name: str, cond: bool) -> None:
    check(name, bool(cond), True)


def write_dem(arr, name: str, res: float = 10.0, crs: str = "EPSG:32650") -> str:
    import numpy as np  # noqa: PLC0415
    import rasterio  # noqa: PLC0415
    from rasterio.transform import Affine  # noqa: PLC0415

    p = str(TMP / name)
    with rasterio.open(p, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype="float32", crs=crs, transform=Affine(res, 0, 500000, 0, -res, 3000000)) as ds:
        ds.write(arr.astype("float32"), 1)
    return p


def main() -> int:
    try:
        import numpy as np
        import rasterio
        from scipy import ndimage

        from dora.tools.terrain import ras_depressions
    except ImportError as e:
        print(f"缺少依赖：{e}")
        return 2

    h = w = 40
    rr, cc = np.mgrid[0:h, 0:w]

    print("① 平地 + 高斯碗：单洼地，体积有解析解")

    z_bowl = 100.0 - 3.0 * np.exp(-((rr - 20) ** 2 + (cc - 20) ** 2) / (2 * 5.0 ** 2))
    p = write_dem(z_bowl, "bowl.tif")
    r = json.loads(ras_depressions(p, out_dir=str(TMP / "o1")))
    st = r["stats"]
    check("洼地数 = 1", st["depression_count"], 1)
    check("最大深度 = 3.0 m", st["max_depth_m"], 3.0, tol=0.05)
    check("溢出高程 = 100 m", r["largest_sinks"][0]["spill_elevation_m"], 100.0, tol=0.01)
    check("面积在 500–560 格", 500 <= r["largest_sinks"][0]["cells"] <= 560, True)
    # 工具只统计 depth > min_depth(0.1) 的部分：积分截到 exp(-r²/50) = 1/30 处
    # ∫ 3·exp(-r²/50)·2πr dr·100 m² = 3·100·π·50·(1 - 1/30) ≈ 45486
    expect_vol = 3 * 100 * math.pi * 50 * (1 - 1 / 30.0)
    check("体积 ≈ 45486 m³（截断到 0.1 m）", st["volume_m3"], expect_vol, tol=120)
    check_true("洼地内全部内流", abs(st["endorheic_share"] - st["depression_share"]) < 0.02)
    check("判定为 caution", r["applicability"]["level"], "caution")
    check_true("列出 1 个洼地", len(r["largest_sinks"]) == 1)
    check("洼地中心 (20,20)", r["largest_sinks"][0]["centroid_rc"], [20.0, 20.0], tol=0.2)

    print("② 全封闭盆地：内流接近全幅，判定 unsuitable")

    z_basin = ((rr - 20.0) ** 2 + (cc - 20.0) ** 2) * 0.05
    p = write_dem(z_basin, "basin.tif")
    r = json.loads(ras_depressions(p, out_dir=str(TMP / "o2")))
    st = r["stats"]
    check_true("最深填洼 > 15 m", st["max_depth_m"] > 15)
    check_true("内流占比 > 0.85", st["endorheic_share"] > 0.85)
    check_true("深内流占比 > 0.5", st["endorheic_share_deep"] > 0.5)
    check("判定为 unsuitable", r["applicability"]["level"], "unsuitable")
    check_true("给出理由", len(r["applicability"]["reasons"]) >= 1)

    print("③ 纯平地：无洼地，内流必须是 0（平地不能被误判成盆地）")

    p = write_dem(np.full((h, w), 50.0), "flat.tif")
    r = json.loads(ras_depressions(p, out_dir=str(TMP / "o3")))
    st = r["stats"]
    check("洼地数 = 0", st["depression_count"], 0)
    check("内流占比 = 0", st["endorheic_share"], 0.0)
    check("深内流占比 = 0", st["endorheic_share_deep"], 0.0)
    check("判定为 ok", r["applicability"]["level"], "ok")
    check_true("平地格被单独计数", st["flat_cells"] > 0)

    print("④ 双洼地：按面积排名")

    z2 = 100.0 - 3.0 * np.exp(-((rr - 12) ** 2 + (cc - 12) ** 2) / (2 * 4.0 ** 2))
    z2 -= 2.0 * np.exp(-((rr - 30) ** 2 + (cc - 30) ** 2) / (2 * 2.0 ** 2))
    p = write_dem(z2, "two.tif")
    r = json.loads(ras_depressions(p, out_dir=str(TMP / "o4")))
    check("洼地数 = 2", r["stats"]["depression_count"], 2)
    check_true("rank 1 面积 >= rank 2",
               r["largest_sinks"][0]["cells"] >= r["largest_sinks"][1]["cells"])
    check_true("rank 1 更深", r["largest_sinks"][0]["max_depth_m"] > r["largest_sinks"][1]["max_depth_m"])

    print("⑤ 阈值过滤：min_depth 与 min_area_cells")

    z_shallow = 100.0 - 0.05 * np.exp(-((rr - 20) ** 2 + (cc - 20) ** 2) / (2 * 5.0 ** 2))
    p = write_dem(z_shallow, "shallow.tif")
    r = json.loads(ras_depressions(p, min_depth=0.1, out_dir=str(TMP / "o5a")))
    check("0.05 m 浅坑在 0.1 m 阈值下被忽略", r["stats"]["depression_count"], 0)
    r = json.loads(ras_depressions(p, min_depth=0.01, out_dir=str(TMP / "o5b")))
    check_true("阈值降到 0.01 m 后被识别", r["stats"]["depression_count"] >= 1)

    p = write_dem(z_bowl, "bowl2.tif")
    r = json.loads(ras_depressions(p, min_area_cells=1000, out_dir=str(TMP / "o5c")))
    check("min_area_cells=1000 时被过滤", r["stats"]["depression_count"], 0)
    r = json.loads(ras_depressions(p, min_area_cells=500, out_dir=str(TMP / "o5d")))
    check("min_area_cells=500 时保留", r["stats"]["depression_count"], 1)

    print("⑥ 落盘产物")

    r = json.loads(ras_depressions(p, out_dir=str(TMP / "o6")))
    depth_p = r["paths"]["fill_depth"]
    sink_p = r["paths"]["sink_id"]
    with rasterio.open(depth_p) as s:
        depth_arr = s.read(1)
        check("fill_depth 是单波段", s.count, 1)
        check_true("fill_depth 有 CRS", s.crs is not None)
    with rasterio.open(sink_p) as s:
        sink_arr = s.read(1)
        check("sink_id 为 int32", str(s.dtypes[0]), "int32")
    check("sink_id 最大值 = 洼地数", int(sink_arr.max()), r["stats"]["depression_count"])
    check("depth 最大值与 stats 一致", round(float(depth_arr.max()), 3), r["stats"]["max_depth_m"])
    check_true("sink_id 与 depth 掩膜一致",
               bool(((sink_arr > 0) == (depth_arr > 0.1)).all()))
    check_true("depth 非负", bool((depth_arr >= 0).all()))

    print("⑦ 参数校验")

    for kwargs, label in (({"min_depth": -1}, "min_depth 为负"),
                          ({"epsilon": 0}, "epsilon 为 0"),
                          ({"min_area_cells": 0}, "min_area_cells 为 0")):
        res = json.loads(ras_depressions(p, out_dir=str(TMP / "o7"), **kwargs))
        check_true(f"{label} 报错", "error" in res)

    print("⑧ 经纬度 DEM：像元按纬度换算成米")

    z_geo = 100.0 - 3.0 * np.exp(-((rr - 20) ** 2 + (cc - 20) ** 2) / (2 * 5.0 ** 2))
    p_geo = str(TMP / "geo.tif")
    from rasterio.transform import Affine  # noqa: PLC0415

    with rasterio.open(p_geo, "w", driver="GTiff", height=h, width=w, count=1, dtype="float32",
                       crs="EPSG:4326",
                       transform=Affine(0.0001, 0, 120.0, 0, -0.0001, 30.0)) as ds:
        ds.write(z_geo.astype("float32"), 1)
    r = json.loads(ras_depressions(p_geo, out_dir=str(TMP / "o8")))
    cs = r["cell_size_m"]
    check_true("纬向像元约 11.1 m", 10.5 < cs["y"] < 11.5)
    check_true("经向像元约 9.6 m", 9.0 < cs["x"] < 10.2)

    print("\n" + "=" * 46)
    print(f"通过 {PASS}，失败 {FAIL}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
