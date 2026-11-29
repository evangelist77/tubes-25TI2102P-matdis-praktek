import json

from algorithms.maxflow.dinic_trace import DinicTrace
from algorithms.maxflow.ford_fulkerson import PAIRS, SCENARIO_YAML_FILE, FordFulkerson, OBSERVED_ALPHA
from cases.scenario_loader import ScenarioLoader

LOADER = ScenarioLoader(SCENARIO_YAML_FILE)


def test_trace_dinic_sah():
    for p in PAIRS:
        for alpha in (0.0, OBSERVED_ALPHA, 1.0):
            s, t = p["source"], p["sink"]
            solver = DinicTrace(LOADER.build_graph_model())
            solver.run(s, t, alpha=alpha)
            tr = json.loads(json.dumps(solver.trace()))
            ff = FordFulkerson(LOADER.build_graph_model()).run(s, t, alpha=alpha)
            assert tr["result"]["maxFlow"] == round(float(ff), 2)

            fase = {f["phase"]: f for f in tr["phases"]}
            # fase terakhir = BFS yang tidak sampai ke T
            assert tr["phases"][-1]["sinkLevel"] is None
            edges = {e["id"]: e for e in solver.topology["edges"]}
            for langkah in tr["steps"]:
                f = fase[langkah["phase"]]
                lv = {int(k): v for k, v in f["levels"].items()}
                level_edges = {(r["edgeId"], r["backward"]) for r in f["levelEdges"]}
                for eid in langkah["path"]:
                    mundur = eid in langkah["backward"]
                    assert (eid, mundur) in level_edges
                    u, v = edges[eid]["from"], edges[eid]["to"]
                    if mundur:
                        u, v = v, u
                    assert lv[v] == lv[u] + 1

            # arus akhir: tidak melebihi kapasitas dan kekal di simpul selain s, t
            arus = {int(k): v for k, v in (tr["steps"][-1]["edgeFlows"] if tr["steps"] else {}).items()}
            kap = {int(k): v for k, v in tr["effectiveCapacity"].items()}
            for eid, f in arus.items():
                assert -1e-6 <= f <= kap[eid] + 1e-6
            simpul = {e["from"] for e in edges.values()} | {e["to"] for e in edges.values()}
            for n in simpul - {s, t}:
                masuk = sum(arus.get(i, 0) for i, e in edges.items() if e["to"] == n)
                keluar = sum(arus.get(i, 0) for i, e in edges.items() if e["from"] == n)
                assert abs(masuk - keluar) < 1e-6
