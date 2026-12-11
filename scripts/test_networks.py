#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""路网三件（isolation_report / betweenness / service_area）的合成网回归测试。

    python scripts/test_networks.py

全部用可手算的 3x3 网格：节点间距 40 px，像素 1 m。
网格：(10,10) (10,50) (10,90) / (50,10) (50,50) (50,90) / (90,10) (90,50) (90,90)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TMP = Path(tempfile.mkdtemp(prefix="dora_net_"))
sys.argv = [sys.argv[0], "--temp_dir", str(TMP)]

PASS = FAIL = 0


def check(name: str, got, want) -> None:
    global PASS, FAIL
    ok = got == want
    if isinstance(want, float) and isinstance(got, (int, float)):
        ok = abs(float(got) - want) <= 1e-6 * max(1.0, abs(want))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  got={got!r} want={want!r}"))
    if ok:
        PASS += 1
    else:
        FAIL += 1


def build_grid(damaged: set) -> Path:
    """3x3 grid; ``damaged`` holds frozenset({u, v}) pairs to flag as blocked."""
    import networkx as nx

    from dora.tools.analysis import _save_graph_graphml

    coords = [(r, c) for r in (10, 50, 90) for c in (10, 50, 90)]
    G = nx.Graph(img_h=100, img_w=100)
    for i, xy in enumerate(coords):
        G.add_node(i, xy=xy)
    idx = {xy: i for i, xy in enumerate(coords)}

    def link(a, b):
        (r0, c0), (r1, c1) = a, b
        steps = max(abs(r1 - r0), abs(c1 - c0))
        pix = [(r0 + (r1 - r0) * k // steps, c0 + (c1 - c0) * k // steps) for k in range(steps + 1)]
        G.add_edge(idx[a], idx[b], pixels=pix, length=float(steps),
                   damaged=frozenset({idx[a], idx[b]}) in damaged)

    for r in (10, 50, 90):
        for c in (10, 50, 90):
            if c != 90:
                link((r, c), (r, c + 40))
            if r != 90:
                link((r, c), (r + 40, c))

    # 每个变体单独一个文件：build_grid 会覆盖同名文件，复用路径会让「完好图」读到
    # 后面构造的「切断图」。
    tag = "cut%d" % len(damaged) if damaged else "intact"
    path = TMP / f"grid_{tag}.graphml"
    _save_graph_graphml(G, path)
    return path


def main() -> int:
    try:
        from dora.tools.analysis import vec_betweenness, vec_isolation_report, vec_service_area
    except ImportError as e:
        print(f"缺少依赖：{e}")
        return 2

    center = 4          # node id of (50, 50)
    corner = 0          # node id of (10, 10)
    print("① vec.isolation_report：切断角点的两条边")

    g_intact = build_grid(set())
    r = json.loads(vec_isolation_report(str(g_intact), pixel_size_m=1.0))
    check("无损伤时连通分量 = 1", r["components_after"], 1)
    check("无损伤时孤岛 = 0", r["island_count"], 0)
    check("无损伤时 fragmentation = 0", r["fragmentation_after"], 0.0)
    check("无损伤时不落岛文件", r["island_geojson"], None)

    cut = {frozenset({corner, 1}), frozenset({corner, 3})}
    g_cut = build_grid(cut)
    r = json.loads(vec_isolation_report(str(g_cut), pixel_size_m=1.0))
    check("切断后移除 2 条边", r["damaged_edges_removed"], 2)
    check("切断后分量 = 2", r["components_after"], 2)
    check("孤岛数 = 1", r["island_count"], 1)
    check("主网节点 = 8", r["largest_component_nodes_after"], 8)
    check("fragmentation = 1/9", r["fragmentation_after"], round(1 - 8 / 9, 4))
    island = r["islands"][0]
    check("孤岛节点 = 1", island["node_count"], 1)
    check("孤岛边 = 0", island["edge_count"], 0)
    check("孤岛长度 = 0", island["length_m"], 0.0)
    check("孤岛位置 = (10,10)", island["centroid_rc"], [10.0, 10.0])

    r = json.loads(vec_isolation_report(str(g_cut), pixel_size_m=1.0, origin=[10, 10]))
    check("从孤岛出发可达 1 个节点", r["origin_reachable_nodes"], 1)
    check("从孤岛出发不可达 8 个", r["origin_unreachable_nodes"], 8)
    check("origin 吸附距离 = 0", r["origin_snap"]["snap_distance_px"], 0.0)

    r = json.loads(vec_isolation_report(str(g_cut), pixel_size_m=1.0, origin=[50, 50]))
    check("从中心出发可达 8 个节点", r["origin_reachable_nodes"], 8)

    print("② vec.betweenness：3x3 网格中心介数最高")

    b = json.loads(vec_betweenness(str(g_intact), top_k=3))
    check("节点总数 9", b["nodes_total"], 9)
    check("边总数 12", b["edges_total"], 12)
    check("精确计算（非近似）", b["approximate"], False)
    check("介数最高的是中心节点", b["top_nodes"][0]["node"], center)
    check("中心点度数 4", b["top_nodes"][0]["degree"], 4)
    check("返回 3 个节点", len(b["top_nodes"]), 3)
    check("返回 3 条边", len(b["top_edges"]), 3)
    check("边分数降序", b["top_edges"][0]["score"] >= b["top_edges"][1]["score"], True)
    check("关键边落盘", b["critical_edges_geojson"] is not None, True)

    b2 = json.loads(vec_betweenness(str(g_intact), top_k=2, sample_k=5))
    check("采样模式标记为近似", b2["approximate"], True)
    check("采样模式 sample_k = 5", b2["sample_k"], 5)

    b3 = json.loads(vec_betweenness(str(g_cut), top_k=5, drop_damaged=True))
    check("剔除损伤边后少 2 条边", b3["edges_total"], 10)

    print("③ vec_service_area：沿路网的距离预算")

    s = json.loads(vec_service_area(str(g_intact), [[50, 50]], radius_m=45, pixel_size_m=1.0))
    check("半径 45 m 可达 5 个节点", s["reachable_nodes"], 5)
    # 4 条完整边 160 m + 8 条跨界边各剩 5 m（45-40）
    check("4 整边 + 8 段跨界 = 200 m", s["reachable_length_m"], 200.0)
    check("凸包面积 = 3200 m²", s["hull_area_km2"], 0.0032)
    check("origin 未吸附失败", s["origins_used"], 1)

    s = json.loads(vec_service_area(str(g_intact), [[50, 50]], radius_m=20, pixel_size_m=1.0))
    check("半径 20 m 只到中心 1 个节点", s["reachable_nodes"], 1)
    check("四条边各走 20 m = 80 m", s["reachable_length_m"], 80.0)

    s = json.loads(vec_service_area(str(g_cut), [[10, 10]], radius_m=45, pixel_size_m=1.0))
    check("孤点上服务区只有自身", s["reachable_nodes"], 1)
    check("孤点服务长度 0", s["reachable_length_m"], 0.0)

    s = json.loads(vec_service_area(str(g_cut), [[10, 10]], radius_m=45, pixel_size_m=1.0,
                                    drop_damaged=False))
    check("不剔除损伤边时可达 3 个节点", s["reachable_nodes"], 3)

    s = json.loads(vec_service_area(str(g_intact), [[0, 0]], radius_m=45, pixel_size_m=1.0,
                                    max_snap_px=5))
    check("离路 14 px 且容差 5 px 时吸附失败", s["origins"][0]["snap_failed"], True)
    check("吸附失败时可用 origin = 0", s["origins_used"], 0)

    s = json.loads(vec_service_area(str(g_intact), [[50, 50]], radius_m=100, pixel_size_m=2.0))
    check("像素 2 m 时半径折半为 50 px", s["radius_px"], 50.0)
    # 半径 50 px：4 整边 160 px + 8 段跨界各 10 px = 240 px，按 2 m/px 折 480 m
    check("像素 2 m 时 = 480 m", s["reachable_length_m"], 480.0)

    print("\n" + "=" * 46)
    print(f"通过 {PASS}，失败 {FAIL}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
