import type { DinicPhase, DinicTrace } from './types'

/** Satu titik di pemutar Dinic: BFS awal fase, satu jalur blocking flow, atau BFS terakhir yang tidak sampai T. */
export type DinicEntry =
  | { kind: 'bfs'; phase: DinicPhase }
  | { kind: 'path'; phase: DinicPhase; step: number } // step berbasis 1, indeks ke trace.steps
  | { kind: 'done'; phase: DinicPhase }

export function dinicTimeline(trace: DinicTrace): DinicEntry[] {
  const out: DinicEntry[] = []
  for (const phase of trace.phases) {
    if (phase.sinkLevel === null) {
      out.push({ kind: 'done', phase })
      continue
    }
    out.push({ kind: 'bfs', phase })
    trace.steps.forEach((s, i) => {
      if (s.phase === phase.phase) out.push({ kind: 'path', phase, step: i + 1 })
    })
  }
  return out
}

/** Indeks (berbasis 1) langkah terakhir yang sudah dialirkan pada titik ini; 0 = belum ada arus. */
export function stepsDone(trace: DinicTrace, entry: DinicEntry | null): number {
  if (!entry) return 0
  if (entry.kind === 'path') return entry.step
  if (entry.kind === 'done') return trace.steps.length
  return trace.steps.filter((s) => s.phase < entry.phase.phase).length
}

export function flowsAt(trace: DinicTrace, entry: DinicEntry | null): Record<number, number> {
  const k = stepsDone(trace, entry)
  return k > 0 ? trace.steps[k - 1].edgeFlows : {}
}

export function totalAt(trace: DinicTrace, entry: DinicEntry | null): number {
  const k = stepsDone(trace, entry)
  return k > 0 ? trace.steps[k - 1].totalFlow : 0
}
