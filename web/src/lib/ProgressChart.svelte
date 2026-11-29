<script lang="ts">
  import { SRC_COLOR, nightMin, type Report } from './data'
  let { co, title, sources, from = '17:45', to = '23:15' }: { co: Report['counties'][string]; title: string; sources: string[]; from?: string; to?: string } = $props()
  const W = 300, H = 170, L = 30, R = 8, T = 8, B = 20
  const x0 = $derived(nightMin(from)!), x1 = $derived(nightMin(to)!)
  const X = (m: number) => L + (m - x0) / (x1 - x0) * (W - L - R)
  const Y = (p: number) => T + (110 - Math.min(p, 110)) / 110 * (H - T - B)
  const pts = (s: string) => (co.src[s]?.curve ?? []).map(([t, p]) => [nightMin(t)!, p] as const).filter(([m]) => m >= x0 && m <= x1)
  const d = (s: string) => pts(s).map(([m, p], i) => `${i ? 'L' : 'M'}${X(m).toFixed(1)},${Y(p).toFixed(1)}`).join('')
  const ticks = ['18:00', '20:00', '22:00']
  let hover = $state<number | null>(null)
  function move(e: PointerEvent) {
    const r = (e.currentTarget as SVGElement).closest('svg')!.getBoundingClientRect()
    const m = x0 + ((e.clientX - r.left) * (W / r.width) - L) / (W - L - R) * (x1 - x0)
    hover = Math.max(x0, Math.min(x1, Math.round(m / 5) * 5))
  }
  const valAt = (s: string, m: number) => { let v: number | null = null; for (const [mm, p] of pts(s)) { if (mm > m) break; v = p } return v }
  const hhmm = (m: number) => { const t = m + 12 * 60; return `${String(Math.floor(t / 60) % 24).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}` }
</script>

<figure class="min-w-0">
  <figcaption class="flex items-baseline justify-between border-b border-rule pb-0.5">
    <span class="font-bold">{title}</span>
    {#if co.cecDone}<span class="num text-[11px] text-ink-3">中選會開完 {co.cecDone}</span>{/if}
  </figcaption>
  <div class="relative">
    <svg viewBox="0 0 {W} {H}" class="mt-1 block h-auto w-full" role="img" aria-label="{title}各來源開出比例">
      {#each [0, 50, 100] as v}
        <line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke="var(--hair)" stroke-dasharray={v === 100 ? '' : '2 3'} />
        <text x={L - 4} y={Y(v) + 3.5} text-anchor="end" font-size="9" fill="var(--ink-3)" class="num">{v}%</text>
      {/each}
      {#each ticks as t}
        <text x={X(nightMin(t)!)} y={H - 6} text-anchor="middle" font-size="9" fill="var(--ink-3)" class="num">{t}</text>
      {/each}
      {#each [...sources].reverse() as s}
        <path d={d(s)} fill="none" stroke={SRC_COLOR[s]} stroke-width={s === '中選會' ? 2.25 : 1.5} stroke-linejoin="round" opacity={s === '中選會' ? 1 : .9} />
      {/each}
      {#if hover !== null}<line x1={X(hover)} x2={X(hover)} y1={T} y2={H - B} stroke="var(--ink-3)" stroke-dasharray="2 2" />{/if}
      <rect x={L} y={T} width={W - L - R} height={H - T - B} fill="transparent" role="presentation" onpointermove={move} onpointerdown={move} onpointerleave={() => (hover = null)} />
    </svg>
    {#if hover !== null}
      <div class="pointer-events-none absolute top-1 z-10 border border-rule bg-paper px-2 py-1 text-[11px] shadow-[3px_3px_0_var(--hair)] whitespace-nowrap"
        style={X(hover) > W / 2 ? 'left:2.2rem' : 'right:.5rem'}>
        <div class="num font-bold">{hhmm(hover)}</div>
        {#each sources as s}
          {@const v = valAt(s, hover)}
          <div class="num"><span class="mr-1 inline-block h-[3px] w-3 align-middle" style="background:{SRC_COLOR[s]}"></span>{s} {v === null ? '–' : v.toFixed(1) + '%'}</div>
        {/each}
      </div>
    {/if}
  </div>
</figure>
