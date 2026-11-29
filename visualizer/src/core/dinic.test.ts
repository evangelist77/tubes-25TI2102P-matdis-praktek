import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { dinicTimeline, flowsAt, totalAt } from './dinic'
import type { DinicTrace } from './types'

const baca = (f: string) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../public/data', f), 'utf-8'))

describe('timeline Dinic', () => {
  it('S2 → T1 tanpa pasar: tiap fase diawali BFS, diakhiri BFS yang tidak sampai T', () => {
    const tr = baca('dinic_S2_T1_a0.json') as DinicTrace
    const tl = dinicTimeline(tr)
    expect(tl.map((e) => e.kind)).toEqual(['bfs', 'path', 'bfs', 'path', 'done'])
    expect(totalAt(tr, tl[0])).toBe(0)
    expect(flowsAt(tr, tl[2])).toEqual(tr.steps[0].edgeFlows) // BFS fase 2 memakai arus setelah fase 1
    expect(totalAt(tr, tl[tl.length - 1])).toBe(tr.result.maxFlow)
  })

  it('max flow Dinic sama dengan Ford-Fulkerson di semua berkas', () => {
    for (const f of fs.readdirSync(path.resolve(__dirname, '../../public/data')).filter((x) => x.startsWith('dinic_'))) {
      expect(baca(f).result.maxFlow, f).toBe(baca(f.replace('dinic_', 'trace_')).result.maxFlow)
    }
  })
})
