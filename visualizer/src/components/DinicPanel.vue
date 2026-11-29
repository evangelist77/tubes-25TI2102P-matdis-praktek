<script setup lang="ts">
import { computed } from 'vue'
import type { DinicEntry } from '../core/dinic'
import { describeStep } from '../core/selectors'
import type { DinicTrace, Topology, Trace } from '../core/types'

const props = defineProps<{
  topology: Topology
  trace: DinicTrace
  entry: DinicEntry | null // null = awal
  ffSteps: number // jumlah jalur Ford-Fulkerson pada pasangan dan kondisi yang sama
}>()

const codeOf = (id: number) => props.topology.nodes.find((n) => n.id === id)?.code ?? String(id)
const sCode = computed(() => codeOf(props.trace.meta.source))
const tCode = computed(() => codeOf(props.trace.meta.sink))
const bfsSampai = computed(() => props.trace.phases.filter((p) => p.sinkLevel !== null).length)

// nama simpul pendek untuk daftar level: S1/T1 pakai kode, simpang pakai nama jalan
function namaSimpul(id: number) {
  const n = props.topology.nodes.find((x) => x.id === id)
  if (!n) return String(id)
  if (n.type === 'source' || n.type === 'sink') return n.code
  return n.label.replace(/^Simpang /, '')
}

const levelRows = computed(() => {
  const e = props.entry
  if (!e || e.kind === 'done' || e.phase.sinkLevel === null) return []
  const maks = e.phase.sinkLevel
  const per: Record<number, string[]> = {}
  for (const [id, lv] of Object.entries(e.phase.levels)) {
    const node = props.topology.nodes.find((n) => n.id === Number(id))
    if (lv > maks || !node || node.type === 'supersource' || node.type === 'supersink') continue
    ;(per[lv] ??= []).push(namaSimpul(Number(id)))
  }
  return Object.entries(per)
    .map(([lv, names]) => ({ level: Number(lv), names }))
    .sort((a, b) => a.level - b.level)
})
const levelEdgeCount = computed(() => {
  const e = props.entry
  if (!e) return 0
  const real = new Set(props.topology.edges.filter((x) => !x.isVirtual).map((x) => x.id))
  return e.phase.levelEdges.filter((r) => real.has(r.edgeId)).length
})

const jalurKe = computed(() => {
  const e = props.entry
  if (!e || e.kind !== 'path') return 0
  return props.trace.steps.slice(0, e.step).filter((s) => s.phase === e.phase.phase).length
})
const detail = computed(() =>
  props.entry?.kind === 'path' ? describeStep(props.topology, props.trace as unknown as Trace, props.entry.step) : null
)
const rows = computed(() => detail.value?.rows ?? [])
</script>

<template>
  <section class="rounded-2xl border border-stone-200 bg-white shadow-sm overflow-hidden">
    <details class="group px-5 py-3.5 bg-stone-50 border-b border-stone-200" :open="!entry">
      <summary class="cursor-pointer list-none flex items-center justify-between">
        <div>
          <h2 class="text-base font-bold text-stone-900">Algoritma Dinic</h2>
          <p class="text-[13px] text-stone-600">
            Arus terbesar dari <b>{{ sCode }}</b> ke <b>{{ tCode }}</b>, dicari per fase
          </p>
        </div>
        <span class="text-xs text-stone-400 group-open:rotate-90 transition-transform">▶</span>
      </summary>
      <ol class="mt-2 text-[13px] text-stone-700 space-y-1 list-decimal list-inside">
        <li><b>BFS</b> dari {{ sCode }} memberi setiap simpul <b>level</b> = jumlah ruas terpendek dari {{ sCode }}.</li>
        <li><b>Level graph</b>: hanya ruas yang naik tepat satu level dan masih punya sisa kapasitas.</li>
        <li><b>DFS</b> mencari jalur di level graph dan mengalirkan ruas tersempitnya, diulang sampai tidak ada jalur lagi (blocking flow).</li>
        <li>Ulangi BFS. Berhenti bila {{ tCode }} tidak terjangkau.</li>
      </ol>
    </details>

    <div class="p-5">
      <div v-if="!entry" class="space-y-2">
        <div class="text-sm font-bold text-stone-900">Awal: belum ada arus</div>
        <p class="text-[13px] text-stone-600 leading-relaxed">
          Dinic butuh <b>{{ trace.stats.bfsPhases }} kali BFS</b> ({{ bfsSampai }} fase sampai ke {{ tCode }}, 1 BFS terakhir
          yang tidak sampai) dan <b>{{ trace.stats.augmentingPaths }} jalur</b>. Tekan <b>Maju</b> atau <b>Putar</b>.
        </p>
      </div>

      <div v-else-if="entry.kind === 'bfs'" class="space-y-3">
        <div class="flex items-baseline justify-between">
          <div class="text-sm font-bold text-stone-900">Fase {{ entry.phase.phase }}: BFS level graph</div>
          <div class="text-xs font-semibold text-cyan-700">level graph</div>
        </div>
        <p class="text-[13px] text-stone-600 leading-relaxed">
          {{ tCode }} ada di <b>level {{ entry.phase.sinkLevel }}</b>, jadi setiap jalur di fase ini panjangnya tepat
          {{ entry.phase.sinkLevel }} ruas. Level graph berisi <b>{{ levelEdgeCount }} ruas</b> (garis putus biru muda di peta),
          ruas lain tidak boleh dipakai di fase ini.
        </p>
        <ul class="space-y-1">
          <li v-for="r in levelRows" :key="r.level" class="flex gap-2 text-[12px]">
            <span class="shrink-0 rounded bg-cyan-600 px-1.5 font-extrabold text-white h-fit">L{{ r.level }}</span>
            <span class="text-stone-700 leading-snug">{{ r.names.join(' · ') }}</span>
          </li>
        </ul>
      </div>

      <div v-else-if="entry.kind === 'path' && detail" class="space-y-3.5">
        <div class="flex items-baseline justify-between">
          <div class="text-sm font-bold text-stone-900">Fase {{ entry.phase.phase }} · jalur ke-{{ jalurKe }}</div>
          <div class="text-xs font-semibold text-amber-700">blocking flow</div>
        </div>
        <p class="text-[13px] text-stone-600">
          DFS menemukan jalur yang selalu naik satu level dari <b>{{ sCode }}</b> (L0) ke <b>{{ tCode }}</b>
          (L{{ entry.phase.sinkLevel }}). Sisa kapasitas tiap ruas:
        </p>
        <ol class="space-y-1.5">
          <li
            v-for="(r, i) in rows"
            :key="r.edgeId"
            class="flex items-center gap-2.5 rounded-lg border px-3 py-2"
            :class="r.isBottleneck ? 'border-orange-400 bg-orange-50' : 'border-stone-200 bg-white'"
          >
            <span class="h-6 w-6 shrink-0 rounded-full bg-stone-800 text-white text-xs font-bold flex items-center justify-center">{{ i + 1 }}</span>
            <div class="min-w-0 flex-1">
              <div class="text-[13px] font-semibold text-stone-900 leading-snug">
                {{ r.road }}<span v-if="r.kind === 'balik'" class="text-violet-700"> (sisi balik)</span>
              </div>
              <div class="text-[12px] font-mono text-stone-600">
                {{ r.kind === 'maju' ? `${r.capacity} − ${r.flowBefore}` : `arus ${r.flowBefore} dibatalkan` }} =
                <b class="text-stone-900">{{ r.residualBefore }}</b>
              </div>
            </div>
            <span v-if="r.isBottleneck" class="shrink-0 rounded-full bg-orange-600 px-2 py-0.5 text-[11px] font-bold text-white">tersempit</span>
          </li>
        </ol>
        <div class="rounded-xl bg-stone-900 text-stone-50 px-4 py-3 space-y-1.5">
          <div class="text-[13px]">
            Alirkan <b class="text-amber-300 font-mono">{{ detail.bottleneck }}</b> skr/jam di setiap ruas jalur.
          </div>
          <div class="text-sm font-mono border-t border-stone-700 pt-1.5">
            Total arus: {{ detail.totalBefore }} + {{ detail.bottleneck }} =
            <b class="text-emerald-300 text-base">{{ detail.totalAfter }}</b>
          </div>
        </div>
      </div>

      <div v-else-if="entry.kind === 'done'" class="space-y-2.5">
        <div class="text-sm font-bold text-stone-900">Fase {{ entry.phase.phase }}: BFS tidak sampai ke {{ tCode }}</div>
        <p class="text-[13px] text-stone-600 leading-relaxed">
          Tidak ada lagi jalur dengan sisa kapasitas, jadi Dinic berhenti. Arus maksimum =
          <b>{{ trace.result.maxFlow }}</b> skr/jam, sama dengan Ford-Fulkerson.
        </p>
        <p class="text-[13px] text-stone-700 bg-cyan-50 border border-cyan-200 rounded-lg px-3 py-2 leading-relaxed">
          Dinic: <b>{{ trace.stats.bfsPhases }} BFS</b>, {{ trace.stats.augmentingPaths }} jalur. Ford-Fulkerson (Edmonds-Karp):
          {{ ffSteps }} jalur, satu BFS per jalur ditambah satu BFS terakhir = <b>{{ ffSteps + 1 }} BFS</b>. Di jaringan
          sekecil ini jumlah BFS keduanya sama atau hampir sama; keunggulan Dinic terasa di graf besar karena satu BFS bisa dipakai untuk banyak jalur
          sekaligus (lihat banding di halaman Analisis).
        </p>
      </div>
    </div>
  </section>
</template>
