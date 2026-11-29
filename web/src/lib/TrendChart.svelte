<script lang="ts">
  import { loadHistory, partyColor, fmt, type Race, type Snap } from './data'
  let { race, sources }: { race: Race; sources: string[] } = $props()

  let src = $state('中選會')
  let rows = $state<Snap[]>([])
  let w = $state(560)
  $effect(() => { loadHistory(race.id).then(r => (rows = r)) })

  const ALT = ['#b5542d', '#b38a12', '#8a4f7d', '#4b5fa8', '#a33a3a']
  const H = 220, L = 36, R = 104, T = 10, B = 24

  const pts = $derived(rows.filter(x => x.source === src).map(x => {
    const tot = x.cands.reduce((a, c) => a + c.votes, 0)
    return { t: new Date(x.time.replace(' ', 'T') + '+08:00').getTime(), tot, x }
  }).filter(p => p.tot > 0))

  const model = $derived.by(() => {
    if (pts.length < 2) return null
    const last = pts[pts.length - 1].x.cands
    const lastTot = last.reduce((a, c) => a + c.votes, 0) || 1
    const ranked = [...last].sort((a, b) => b.votes - a.votes)
    const names = ranked.filter((c, i) => i < 2 || c.votes / lastTot >= 0.03).slice(0, 4).map(c => c.name)
    const party = Object.fromEntries(race.cands.map(c => [c.name, c.party]))
    const used: Record<string, number> = {}
    names.forEach(n => { const c = partyColor(party[n] ?? ''); used[c] = (used[c] ?? 0) + 1 })
    let alt = 0
    const color = Object.fromEntries(names.map(n => {
      const c = partyColor(party[n] ?? '')
      return [n, used[c] === 1 && !c.includes('oth') && !c.includes('ind') ? c : ALT[alt++ % ALT.length]]
    }))
    const share = (p: typeof pts[number], n: string) => { const c = p.x.cands.find(c => c.name === n); return c ? c.votes / p.tot * 100 : null }
    const t0 = pts[0].t, t1 = pts[pts.length - 1].t
    let lo = 100, hi = 0
    pts.forEach(p => names.forEach(n => { const v = share(p, n); if (v !== null) { lo = Math.min(lo, v); hi = Math.max(hi, v) } }))
    lo = Math.max(0, Math.floor((lo - 2) / 5) * 5); hi = Math.min(100, Math.ceil((hi + 2) / 5) * 5); if (hi - lo < 10) hi = Math.min(100, lo + 10)
    const W = Math.max(280, w)
    const X = (t: number) => L + (t - t0) / Math.max(1, t1 - t0) * (W - L - R)
    const Y = (v: number) => T + (hi - v) / (hi - lo) * (H - T - B)
    const step = hi - lo > 40 ? 20 : hi - lo > 20 ? 10 : 5
    const grid: number[] = []; for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) grid.push(v)
    const lines = names.map(n => ({ n, d: pts.map(p => { const v = share(p, n); return v === null ? null : `${X(p.t).toFixed(1)},${Y(v).toFixed(1)}` }).filter(Boolean).join(' ') }))
    const ends = names.map(n => ({ n, v: share(pts[pts.length - 1], n) })).filter(e => e.v !== null).map(e => ({ ...e, y: Y(e.v!), cy: Y(e.v!) })).sort((a, b) => a.y - b.y)
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14
    return { names, color, share, t0, t1, X, Y, grid, lines, ends, W, omitted: ranked.length - names.length }
  })
  const tf = (t: number) => new Date(t).toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit', hour12: false })

  let hi = $state<number | null>(null)
  function move(e: PointerEvent) {
    if (!model) return
    const rect = (e.currentTarget as SVGElement).closest('svg')!.getBoundingClientRect()
    const mx = (e.clientX - rect.left) * (model.W / rect.width)
    let best = 0
    pts.forEach((p, i) => { if (Math.abs(model.X(p.t) - mx) < Math.abs(model.X(pts[best].t) - mx)) best = i })
    hi = best
  }
</script>

<div bind:clientWidth={w}>
  {#if sources.length > 1}
    <div class="mb-2 flex flex-wrap gap-1 text-sm" role="tablist" aria-label="資料來源">
      {#each sources as s}
        <button role="tab" aria-selected={s === src} onclick={() => { src = s; hi = null }}
          class="px-2.5 py-0.5 border {s === src ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{s}</button>
      {/each}
    </div>
  {/if}
  {#if !model}
    <p class="text-sm text-ink-3">{rows.length ? `「${src}」的紀錄不足，無法畫出走勢。` : '載入中…'}</p>
  {:else}
    {@const m = model}
    <ul class="mb-1 flex flex-wrap gap-x-4 text-xs text-ink-2">
      {#each m.names as n}<li class="flex items-center gap-1.5"><span class="inline-block h-[3px] w-4" style="background:{m.color[n]}"></span>{n}</li>{/each}
    </ul>
    <div class="relative">
      <svg viewBox="0 0 {m.W} {H}" width={m.W} height={H} class="block max-w-full" role="img" aria-label="{race.label}得票率走勢（{src}）">
        {#each m.grid as v}
          <line x1={L} x2={m.W - R} y1={m.Y(v)} y2={m.Y(v)} stroke="var(--hair)" stroke-width="1" />
          <text x={L - 5} y={m.Y(v) + 4} text-anchor="end" class="num" font-size="10" fill="var(--ink-3)">{v}%</text>
        {/each}
        <line x1={L} x2={m.W - R} y1={H - B} y2={H - B} stroke="var(--rule)" stroke-width="1" />
        {#each [0, .5, 1] as f}
          <text x={m.X(m.t0 + (m.t1 - m.t0) * f)} y={H - 7} font-size="10" fill="var(--ink-3)" class="num"
            text-anchor={f === 0 ? 'start' : f === 1 ? 'end' : 'middle'}>{tf(m.t0 + (m.t1 - m.t0) * f)}</text>
        {/each}
        {#each m.lines as l}<polyline points={l.d} fill="none" stroke={m.color[l.n]} stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />{/each}
        {#each m.ends as e}
          <circle cx={m.X(m.t1)} cy={e.cy} r="4" fill={m.color[e.n]} stroke="var(--paper)" stroke-width="2" />
          <text x={m.X(m.t1) + 9} y={e.y + 4} font-size="12" fill="var(--ink)" class="num">{e.n} {e.v!.toFixed(1)}%</text>
        {/each}
        {#if hi !== null}
          <line x1={m.X(pts[hi].t)} x2={m.X(pts[hi].t)} y1={T} y2={H - B} stroke="var(--ink-3)" stroke-dasharray="3 3" />
        {/if}
        <rect x={L} y={T} width={m.W - L - R} height={H - T - B} fill="transparent" role="presentation"
          onpointermove={move} onpointerdown={move} onpointerleave={() => (hi = null)} />
      </svg>
      {#if hi !== null}
        {@const p = pts[hi]}
        {@const px = m.X(p.t)}
        <div class="pointer-events-none absolute top-0 z-10 border border-rule bg-paper px-2.5 py-1.5 text-xs shadow-[3px_3px_0_var(--hair)] whitespace-nowrap"
          style={px > m.W / 2 ? `right:${m.W - px + 10}px` : `left:${px + 10}px`}>
          <div class="font-bold num">{tf(p.t)}{#if p.x.counted != null}<span class="font-normal text-ink-3">・已開 {fmt(p.x.counted)}/{fmt(p.x.stations ?? 0)} 所</span>{/if}</div>
          {#each m.names as n}
            {@const c = p.x.cands.find(c => c.name === n)}
            {#if c}<div class="num"><span class="mr-1 inline-block size-2" style="background:{m.color[n]}"></span>{n} <b>{(c.votes / p.tot * 100).toFixed(2)}%</b> {fmt(c.votes)}</div>{/if}
          {/each}
        </div>
      {/if}
    </div>
    <p class="mt-1 text-xs text-ink-3">{src}・{pts.length} 筆紀錄・得票率以{src === '中選會' ? '全部候選人' : '該台列出的候選人'}計算{m.omitted > 0 ? `；未滿 3% 的 ${m.omitted} 人未畫出` : ''}</p>
  {/if}
</div>
