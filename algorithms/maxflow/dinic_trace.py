"""Trace Dinic untuk visualizer: level graph tiap fase BFS dan jalur blocking flow tiap langkah.

Algoritmanya tetap kelas Dinic di dinic.py. Kelas di sini hanya mencatat apa yang terjadi di _bfs_level dan _dorong,
lalu ditulis ke visualizer/public/data/dinic_<S>_<T>_a<alpha>.json untuk 4 pasangan x semua alpha di manifest.json.

Pemakaian: python3 -m algorithms.maxflow.dinic_trace   (dari root repo)
"""
import json
from pathlib import Path
from typing import Any, Dict, List

from algorithms.maxflow.dinic import EPS, Dinic
from algorithms.maxflow.ford_fulkerson import PAIRS, SCENARIO_YAML_FILE, VISUALIZER_DATA_DIR


class DinicTrace(Dinic):
    def run(self, start_node, goal_node, alpha=0.0, **kwargs):
        self._fase: List[Dict[str, Any]] = []
        self._langkah: List[Dict[str, Any]] = []
        self._ruas = {int(e["id"]): e for e in (self.topology or {}).get("edges", [])}
        return super().run(start_node, goal_node, alpha=alpha, **kwargs)

    def _bfs_level(self, s, t):
        level = super()._bfs_level(s, t)
        # ruas level graph: sisa kapasitas > 0 dan naik tepat satu level (sisi balik ditandai backward)
        ruas = []
        for u, daftar in self._adj.items():
            if u not in level:
                continue
            for e in daftar:
                if level.get(e.to) == level[u] + 1 and e.capacity - e.flow > EPS:
                    ruas.append({"edgeId": e.edge_id, "backward": e.is_reverse})
        self._fase.append({
            "phase": self.bfs_phases,
            "levels": {str(n): d for n, d in sorted(level.items())},
            "sinkLevel": level.get(t),
            "levelEdges": sorted(ruas, key=lambda r: (r["edgeId"], r["backward"])),
        })
        return level

    def _arus_ruas(self) -> Dict[str, float]:
        return {str(eid): round(maju.flow, 2) for daftar in self._sisi.values() for eid, *_, maju in daftar}

    def _dorong(self, jalur, simpul):
        sisa = [e.capacity - e.flow for e in jalur]
        super()._dorong(jalur, simpul)
        bottleneck = min(sisa)
        nama = " → ".join(self._ruas.get(e.edge_id, {}).get("road", f"Ruas #{e.edge_id}") for e in jalur)
        fase = self._fase[-1]["phase"]
        self._langkah.append({
            "step": len(self._langkah) + 1,
            "phase": fase,
            "path": [e.edge_id for e in jalur],
            "backward": [e.edge_id for e in jalur if e.is_reverse],
            "bottleneck": round(bottleneck, 2),
            "totalFlow": round(self.total_flow, 2),
            "edgeFlows": self._arus_ruas(),
            "narrative": (
                f"Fase {fase}, jalur ke-{sum(1 for x in self._langkah if x['phase'] == fase) + 1}: DFS di level graph "
                f"lewat {nama}. Sisa tersempit {bottleneck:.1f} skr/jam, total arus {self.total_flow:.1f} skr/jam."
            ),
        })

    def trace(self) -> Dict[str, Any]:
        hasil = next(l for l in reversed(self.delta_logs) if l["event_type"] == "MAX_FLOW_REACHED")["mutations"]
        kapasitas = {}
        for daftar in self._sisi.values():
            for eid, *_, maju in daftar:
                kapasitas[str(eid)] = round(maju.capacity, 2)
        return {
            "meta": {
                "caseId": "case_04_pasar_tumpah",
                "algorithm": "dinic",
                "source": self._last_source,
                "sink": self._last_sink,
                "alpha": self._last_alpha,
                "pasarActive": self._last_alpha > 0,
            },
            "effectiveCapacity": kapasitas,
            "phases": self._fase,
            "steps": self._langkah,
            "result": {
                "maxFlow": round(hasil["max_flow"], 2),
                "minCut": hasil["min_cut"],
                "sourceSide": hasil["source_side"],
            },
            "stats": {"bfsPhases": self.bfs_phases, "augmentingPaths": self.augmenting_paths},
        }


def tulis_semua(out_dir: Path = VISUALIZER_DATA_DIR) -> List[Path]:
    """Satu berkas dinic_*.json untuk setiap trace Ford-Fulkerson yang terdaftar di manifest.json."""
    from cases.scenario_loader import ScenarioLoader

    loader = ScenarioLoader(SCENARIO_YAML_FILE)
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    kode = {p["sCode"]: p["source"] for p in PAIRS} | {p["tCode"]: p["sink"] for p in PAIRS}
    ditulis = []
    for run in manifest["runs"]:
        solver = DinicTrace(loader.build_graph_model())
        solver.run(kode[run["sourceCode"]], kode[run["sinkCode"]], alpha=run["alpha"])
        path = out_dir / run["filename"].replace("trace_", "dinic_", 1)
        path.write_text(json.dumps(solver.trace(), indent=2, ensure_ascii=False), encoding="utf-8")
        ditulis.append(path)
    return ditulis


if __name__ == "__main__":
    berkas = tulis_semua()
    print(f"{len(berkas)} trace Dinic ditulis ke {VISUALIZER_DATA_DIR}")
