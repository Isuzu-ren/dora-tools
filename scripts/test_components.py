#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""vec.connected_components 矢量分支的回归测试。

    python scripts/test_components.py

构造的几何都能手算：两个共边的 10×10 方块应为 1 个分量（不是 2 个要素），
端点相接的两条线为 1 个分量，距离阈值决定点是否合并。
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TMP = Path(tempfile.mkdtemp(prefix="dora_cc_"))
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


def main() -> int:
    try:
        import geopandas as gpd
        import numpy as np
        from shapely.geometry import LineString, Point, box

        from dora.tools.analysis import vec_connected_components
    except ImportError as e:
        print(f"缺少依赖：{e}")
        return 2

    def call(path, **kw):
        res = vec_connected_components(str(path), **kw)
        return json.loads(res) if isinstance(res, str) else res

    crs = "EPSG:32650"

    print("① 面：共边的两个方块属于同一分量")

    gdf = gpd.GeoDataFrame(
        {"name": ["a", "b", "c"]},
        geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10), box(100, 100, 110, 110)],
        crs=crs)
    p = TMP / "poly.geojson"
    gdf.to_file(p, driver="GeoJSON")

    r = call(p)
    check("分量数 = 2", r["count"], 2)
    check("要素数 = 3", r["feature_count"], 3)
    check("模式 = vector", r["mode"], "vector")
    check("最大分量含 2 个要素", r["components"][0]["feature_count"], 2)
    check("最大分量类型 = Polygon", r["components"][0]["geometry_types"], ["Polygon"])
    check("共边分量面积 = 200 m²", r["components"][0]["area_m2"], 200.0, tol=0.01)
    check("次大分量面积 = 100 m²", r["components"][1]["area_m2"], 100.0, tol=0.01)
    check("给出 bbox", len(r["components"][0]["bbox"]), 4)

    print("② 线：仅端点相接也算连通")

    lines = gpd.GeoDataFrame(
        {"name": ["l1", "l2", "l3"]},
        geometry=[LineString([(0, 0), (5, 0)]), LineString([(5, 0), (10, 0)]),
                  LineString([(0, 50), (5, 50)])],
        crs=crs)
    p = TMP / "line.geojson"
    lines.to_file(p, driver="GeoJSON")
    r = call(p)
    check("分量数 = 2", r["count"], 2)
    check("共端点分量含 2 条线", r["components"][0]["feature_count"], 2)
    check("共端点分量总长 = 10 m", r["components"][0]["length_m"], 10.0, tol=0.01)
    check("线分量的面积为 0", r["components"][0]["area_m2"], 0.0, tol=0.01)

    print("③ 点：tol=0 不合并，tol 大于间距才合并")

    pts = gpd.GeoDataFrame({"name": ["p1", "p2", "p3"]},
                           geometry=[Point(0, 0), Point(5, 0), Point(100, 0)], crs=crs)
    p = TMP / "point.geojson"
    pts.to_file(p, driver="GeoJSON")
    check("tol=0 时 3 个分量", call(p, tolerance_m=0)["count"], 3)
    check("tol=6 时 2 个分量", call(p, tolerance_m=6)["count"], 2)
    check("tol=4.9 时仍 3 个分量", call(p, tolerance_m=4.9)["count"], 3)
    r = call(p, tolerance_m=6)
    check("合并后的分量为 2 个点", r["components"][0]["feature_count"], 2)

    print("④ 距离容差必须按坐标系单位解释（EPSG:4326 的度 vs 米）")

    # 经纬度下两点相距 0.001°，当 tolerance_m=200 时应视为连通（约 111 m）
    pts_geo = gpd.GeoDataFrame({"name": ["g1", "g2"]},
                               geometry=[Point(120.0, 30.0), Point(120.001, 30.0)],
                               crs="EPSG:4326")
    p = TMP / "point4326.geojson"
    pts_geo.to_file(p, driver="GeoJSON")
    check("经纬度 tol=0 时 2 个分量", call(p, tolerance_m=0)["count"], 2)
    check("经纬度 tol=200 时仍 2 个分量（单位是米，不是度）",
          call(p, tolerance_m=200)["count"], 1)
    check("点分量面积为 0", call(p, tolerance_m=0)["components"][0]["area_m2"], 0.0)

    print("⑤ 空几何与属性输出")

    from shapely.geometry import Polygon  # noqa: PLC0415

    mixed = gpd.GeoDataFrame(
        {"name": ["a", "empty", "c"]},
        geometry=[box(0, 0, 10, 10), Polygon(), box(100, 100, 110, 110)], crs=crs)
    p = TMP / "mixed.geojson"
    mixed.to_file(p, driver="GeoJSON")
    r = call(p)
    check("空几何后分量数 = 2", r["count"], 2)
    check("要素数仍为 3", r["feature_count"], 3)
    check("空几何被单独计数", r["empty_features"], 1)

    print("⑥ labels 落盘：component 列与分量数一致")

    r = call(TMP / "poly.geojson")
    check("labels_path 非空", bool(r["labels_path"]), True)
    lab = gpd.read_file(r["labels_path"])
    check("labels 行数 = 要素数", int(len(lab)), 3)
    check("有 component 列", "component" in lab.columns, True)
    check("component 取值个数 = 2", int(lab["component"].nunique()), 2)
    check("共边的 a、b 同号", bool(lab.loc[0, "component"] == lab.loc[1, "component"]), True)
    check("c 与 a 不同号", bool(lab.loc[0, "component"] != lab.loc[2, "component"]), True)

    print("⑦ return_labels=False 时不落盘")

    r = call(TMP / "poly.geojson", return_labels=False)
    check("labels_path 为空", r["labels_path"], None)

    print("⑧ 栅格回退：读不了矢量时按掩膜数连通块")

    from PIL import Image  # noqa: PLC0415

    m = np.zeros((40, 40), dtype=np.uint8)
    m[5:15, 5:15] = 255
    m[25:35, 25:35] = 255
    p = TMP / "mask.png"
    Image.fromarray(m).save(p)
    r = call(p)
    check("模式 = raster", r["mode"], "raster")
    check("两片白块 = 2 个分量", r["count"], 2)

    print("⑨ 边界输入")

    r = call(TMP / "nope.geojson")
    check("不存在的文件返回 0", r["count"], 0)

    print("\n" + "=" * 46)
    print(f"通过 {PASS}，失败 {FAIL}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
