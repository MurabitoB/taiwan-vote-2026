<script lang="ts">
  import { SRC_COLOR, nightMin, type Report } from './data'
  let { report, counties, sources }: { report: Report; counties: string[]; sources: string[] } = $props()
  const W = 720, rowH = 22, L = 62, R = 12, T = 22
  const x0 = nightMin('17:30')!, x1 = nightMin('00:30')!
  const X = (m: number) => L + (m - x0) / (x1 - x0) * (W - L - R)
  const H = $derived(T + counties.length * rowH + 6)
  const ticks = ['18:00', '19:00', '20:00', '21:00', '22:00', '23:00', '00:00']
  let tip = $state<{ x: number; y: number; text: string } | null>(null)
</script>

<div class="relative overflow-x-auto">
  <svg viewBox="0 0 {W} {H}" class="block h-auto w-full min-w-[560px]" role="img" aria-label="各縣市各來源最後一次更新時間">
    {#each ticks as t}
      <line x1={X(nightMin(t)!)} x2={X(nightMin(t)!)} y1={T - 6} y2={H} stroke="var(--hair)" stroke-dasharray="2 3" />
      <text x={X(nightMin(t)!)} y={T - 10} text-anchor="middle" font-size="10" fill="var(--ink-3)" class="num">{t}</text>
    {/each}
    {#each counties as c, i}
      {@const co = report.counties[c]}
      {@const y = T + i * rowH + rowH / 2}
      <text x={L - 8} y={y + 4} text-anchor="end" font-size="12" fill="var(--ink)">{c}</text>
      <line x1={L} x2={W - R} y1={y} y2={y} stroke="var(--hair)" stroke-width=".5" />
      {#if co.cecDone}
        {@const m = nightMin(co.cecDone)!}
        <line x1={X(m)} x2={X(m)} y1={y - 8} y2={y + 8} stroke="var(--ink)" stroke-width="2" />
      {/if}
      {#each sources as s}
        {@const st = co.src[s]}
        {#if st && s !== '中選會'}
          <circle cx={X(nightMin(st.last)!)} cy={y} r="5" fill={SRC_COLOR[s]} stroke="var(--paper)" stroke-width="1.5" role="presentation"
            onpointerenter={() => (tip = { x: X(nightMin(st.last)!), y, text: `${c}・${s} 最後更新 ${st.last}` })} onpointerleave={() => (tip = null)} />
        {/if}
      {/each}
    {/each}
  </svg>
  {#if tip}
    <div class="pointer-events-none absolute z-10 border border-rule bg-paper px-2 py-1 text-xs shadow-[3px_3px_0_var(--hair)] whitespace-nowrap"
      style="left:{tip.x / W * 100}%; top:{(tip.y / H) * 100}%; transform:translate(-50%,-130%)">{tip.text}</div>
  {/if}
</div>
