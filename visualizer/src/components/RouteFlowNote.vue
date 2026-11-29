<script setup lang="ts">
import { computed } from 'vue'
import type { RouteDef, Topology, Trace } from '../core/types'

/** Arus tiap ruas pada rute yang disorot, dan alasan ruas yang arusnya 0. */
const props = defineProps<{
  topology: Topology
  trace: Trace
  route: RouteDef
  edgeFlows: Record<number, number>
  stepIndex: number
  isFinal: boolean
}>()

const roadOf = (id: number) => props.topology.edges.find((e) => e.id === id)?.road ?? `Ruas #${id}`
const capOf = (id: number) => props.trace.effectiveCapacity[id] ?? props.topology.edges.find((e) => e.id === id)?.capacity ?? 0
const daftar = (ids: number[]) => ids.map(roadOf).join(', ')

const rows = computed(() =>
  props.route.edgeIds.map((id) => ({ id, road: roadOf(id), flow: props.edgeFlows[id] ?? 0, cap: capOf(id) }))
)
const kosong = computed(() => rows.value.filter((r) => r.flow === 0).map((r) => r.id))
const cut = computed(() => props.trace.result.minCut)
const cutDiRute = computed(() => cut.value.filter((id) => props.route.edgeIds.includes(id)))

const alasan = computed(() => {
  if (kosong.value.length === 0) return `Semua ruas rute ini dialiri.`
  if (!props.isFinal) return `Langkah belum selesai. Ruas abu-abu belum dialiri, tekan Putar atau Maju untuk melanjutkan.`
  if (cutDiRute.value.length)
    return `${daftar(cutDiRute.value)} adalah ruas potong (min-cut) dan juga bagian rute ini. Ruas itu sudah penuh oleh jalur yang ditemukan algoritma, jadi tidak ada sisa arus untuk ${daftar(kosong.value)}. Arusnya 0 karena tidak dipakai, bukan karena salah hitung.`
  return `Algoritma berhenti karena ruas potong (min-cut) ${daftar(cut.value)} sudah penuh. Setelah itu tidak ada lagi jalur dengan sisa kapasitas, jadi ${daftar(kosong.value)} tetap 0.`
})
</script>

<template>
  <div class="rounded-xl border border-stone-200 bg-stone-50 p-3 space-y-2">
    <div class="text-[11px] font-bold uppercase tracking-wide text-stone-500">
      Arus di rute ini {{ stepIndex === 0 ? '(awal)' : isFinal ? '(hasil akhir)' : `(langkah ${stepIndex})` }}
    </div>
    <ul class="space-y-0.5">
      <li v-for="r in rows" :key="r.id" class="flex items-center justify-between gap-2 text-[12px]">
        <span class="flex items-center gap-1.5 min-w-0">
          <span class="h-2 w-2 shrink-0 rounded-full" :class="r.flow > 0 ? 'bg-emerald-500' : 'bg-slate-400'"></span>
          <span class="truncate">{{ r.road }}</span>
        </span>
        <span class="shrink-0 font-mono" :class="r.flow > 0 ? 'text-stone-900 font-bold' : 'text-stone-400'">{{ r.flow }} / {{ r.cap }}</span>
      </li>
    </ul>
    <p class="text-[12px] leading-snug text-stone-700">{{ alasan }}</p>
  </div>
</template>
