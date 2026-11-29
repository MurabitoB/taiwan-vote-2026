<script lang="ts">
  import { geoIdentity, geoPath } from 'd3-geo'
  import { feature, mesh, merge } from 'topojson-client'
  import { fmt, pct, partyColor, partyShort, fullParty, type Race } from './data'

  let { county, mayor, districts, onDistrict }: {
    county: string; mayor: Race | undefined; districts: Race[]; onDistrict: (id: string) => void
  } = $props()

  type TownResult = { counted: number; stations: number; cands: { name: string; votes: number; pct: number; party: string }[] }
  let topo = $state.raw<any>(null)
  let townMayor = $state.raw<Record<string, Record<string, TownResult>>>({})
  let townsOf = $state.raw<Record<string, string[]>>({})
  Promise.all([
    import('taiwan-atlas/towns-mercator-10t.json'),
    fetch('data/town-mayor.json').then(r => r.json()),
    fetch('data/council-towns.json').then(r => r.json()),
  ]).then(([m, tm, ct]) => { topo = (m as any).default ?? m; townMayor = tm; townsOf = ct })

  let mode = $state<'mayor' | 'council'>('mayor')
  const W = 560, H = 440
  const norm = (s: string) => s.replace('台', '臺')
  const regional = $derived(districts.filter(d => d.id.startsWith('T1')))

  const geo = $derived.by(() => {
    if (!topo) return null
    const geoms = topo.objects.towns.geometries.filter((g: any) => norm(g.properties.COUNTYNAME) === county)
    if (!geoms.length) return null
    const towns = geoms.map((g: any) => feature(topo, g)) as any[]
    const proj = geoIdentity().fitExtent([[10, 10], [W - 10, H - 10]], { type: 'FeatureCollection', features: towns } as any)
    const path = geoPath(proj)
    const inCounty = (a: any) => norm(a.properties.COUNTYNAME) === county
    const townB = path(mesh(topo, topo.objects.towns, (a: any, b: any) => a !== b && inCounty(a) && inCounty(b)) as any) ?? ''
    // district of each town (first one when a town is split between two districts)
    const dOf = new Map<string, string>()
    for (const d of regional) for (const tn of townsOf[d.id] ?? []) if (!dOf.has(tn)) dOf.set(tn, d.id)
    const distB = path(mesh(topo, topo.objects.towns, (a: any, b: any) => inCounty(a) && (a === b || !inCounty(b) || dOf.get(a.properties.TOWNNAME) !== dOf.get(b.properties.TOWNNAME))) as any) ?? ''
    const labels = regional.map(d => {
      const gs = geoms.filter((g: any) => (townsOf[d.id] ?? []).includes(g.properties.TOWNNAME))
      if (!gs.length) return null
      const [x, y] = path.centroid(merge(topo, gs) as any)
      return { id: d.id, n: d.label.replace(/[^0-9]/g, ''), x, y }
    }).filter(Boolean) as { id: string; n: string; x: number; y: number }[]
    return { towns, path, townB, distB, labels }
  })

  const byTown = $derived.by(() => {
    const m = new Map<string, Race[]>()
    for (const d of regional) for (const tn of townsOf[d.id] ?? []) m.set(tn, [...(m.get(tn) ?? []), d])
    return m
  })
  function seats(rs: Race[]) {
    const m = new Map<string, number>()
    for (const r of rs) for (const c of r.cands) if (c.elected) m.set(partyShort(c.party), (m.get(partyShort(c.party)) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => b[1] - a[1])
  }
  function fill(town: string) {
    if (mode === 'mayor') {
      const t = townMayor[county]?.[town]
      if (!t?.cands.length) return { c: 'var(--hair)', o: 1 }
      const [a, b] = t.cands
      const margin = b ? a.pct - b.pct : 100
      return { c: partyColor(a.party), o: .3 + .7 * Math.min(margin, 20) / 20 }
    }
    const rs = byTown.get(town)
    if (!rs?.length) return { c: 'var(--hair)', o: 1 }
    const s = seats(rs), tot = s.reduce((x, [, n]) => x + n, 0)
    if (s.length > 1 && s[0][1] === s[1][1]) return { c: 'url(#tie-c)', o: 1 }
    return { c: partyColor(fullParty(s[0][0])), o: .35 + .65 * s[0][1] / tot }
  }

  let hover = $state<string | null>(null)
  let tip = $state({ x: 0, y: 0 })
  let box = $state<HTMLDivElement>()
  let touch = $state(false)
  function show(e: MouseEvent, t: string) { const b = box!.getBoundingClientRect(); hover = t; tip = { x: e.clientX - b.left, y: e.clientY - b.top } }
  function tap(e: MouseEvent, t: string) {
    if (touch && hover !== t) { show(e, t); return }
    if (mode === 'council') { const d = byTown.get(t)?.[0]; if (d) onDistrict(d.id) }
  }
  const hm = $derived(hover ? townMayor[county]?.[hover] : null)
  const hd = $derived(hover ? byTown.get(hover) ?? [] : [])
  const leaders = $derived(mayor?.cands.slice(0, 2) ?? [])
</script>

<div>
  <div class="mb-2 flex flex-wrap items-center gap-1 text-sm" role="tablist" aria-label="地圖">
    {#each [['mayor', `${mayor?.label.replace(county, '') ?? '首長'}（各鄉鎮市區）`], ['council', '議員（各選區）']] as [k, t]}
      <button role="tab" aria-selected={mode === k} onclick={() => { mode = k as typeof mode; hover = null }}
        class="min-h-9 px-3.5 py-1 border {mode === k ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{t}</button>
    {/each}
  </div>
  <div class="relative" bind:this={box} onpointerdown={(e) => (touch = e.pointerType !== 'mouse')} role="presentation">
    {#if !geo}
      <div class="grid aspect-[4/3] place-items-center text-sm text-ink-3">地圖載入中…</div>
    {:else}
      {@const g = geo}
      <svg viewBox="0 0 {W} {H}" class="h-auto w-full" role="img" aria-label="{county}{mode === 'mayor' ? '各鄉鎮市區首長得票領先者' : '議員各選區最多席次政黨'}">
        <defs>
          <pattern id="tie-c" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="5" height="5" fill="var(--paper-2)" /><line x1="0" y1="0" x2="0" y2="5" stroke="var(--ink-3)" stroke-width="1.2" />
          </pattern>
          <pattern id="dots-c" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".7" fill="var(--paper)" opacity=".35" /></pattern>
        </defs>
        {#each g.towns as f (f.properties.TOWNCODE)}
          {@const tn = f.properties.TOWNNAME}
          {@const fl = fill(tn)}
          <g role="button" tabindex="-1" class="cursor-pointer outline-none" onclick={(e) => tap(e, tn)} onkeydown={() => {}}
            onpointermove={(e) => e.pointerType === 'mouse' && show(e, tn)} onpointerleave={(e) => e.pointerType === 'mouse' && (hover = null)}>
            <path d={g.path(f)} fill="var(--paper)" />
            <path d={g.path(f)} fill={fl.c} opacity={hover && hover !== tn ? fl.o * .6 : fl.o} />
            <path d={g.path(f)} fill="url(#dots-c)" />
          </g>
        {/each}
        <path d={g.townB} fill="none" stroke="var(--paper)" stroke-width={mode === 'mayor' ? 1 : .5} />
        {#if mode === 'council'}
          <path d={g.distB} fill="none" stroke="var(--ink)" stroke-width="1.4" />
          {#each g.labels as l}
            <text x={l.x} y={l.y + 4} text-anchor="middle" font-size="13" font-weight="700" fill="var(--ink)" stroke="var(--paper)" stroke-width="3" paint-order="stroke" class="pointer-events-none num">{l.n}</text>
          {/each}
        {/if}
      </svg>
    {/if}
    {#if hover && (mode === 'mayor' ? hm : hd.length)}
      <div class="pointer-events-none absolute z-10 max-w-[260px] border border-rule bg-paper px-3 py-2 text-sm shadow-[3px_3px_0_var(--hair)]"
        style="left:{Math.max(0, Math.min(tip.x + 14, (box?.clientWidth ?? 300) - 250))}px; top:{tip.y + 14}px">
        <div class="font-bold">{hover}</div>
        {#if mode === 'mayor' && hm}
          {#each hm.cands.slice(0, 3) as c, i}
            <div class="num flex items-baseline gap-2 {i ? 'text-ink-2' : ''}">
              <span class="inline-block size-2.5 self-center" style="background:{partyColor(c.party)}"></span>
              <span class={i ? '' : 'font-bold'}>{c.name}</span><span class="ml-auto">{fmt(c.votes)}</span><span class="w-14 text-right">{pct(c.pct)}%</span>
            </div>
          {/each}
          <div class="num text-xs text-ink-3">投票所 {fmt(hm.counted)} / {fmt(hm.stations)}</div>
        {:else}
          <div class="text-xs text-ink-3">{hd.map(d => d.label).join('、')}</div>
          <div class="mt-1 flex flex-wrap gap-x-3">
            {#each seats(hd) as [p, n]}<span class="whitespace-nowrap"><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(fullParty(p))}"></span>{p} <b class="num">{n}</b></span>{/each}
          </div>
          <div class="text-xs text-ink-3">{touch ? '再點一次' : '點選'}看選區開票結果</div>
        {/if}
      </div>
    {/if}
  </div>
  <p class="mt-1 text-xs text-ink-3">
    {#if mode === 'mayor'}
      圖：各鄉鎮市區得票最多的候選人
      {#each leaders as c, i}{i ? '、' : '（'}<span class="whitespace-nowrap"><span class="mx-0.5 inline-block size-2 align-middle" style="background:{partyColor(c.party)}"></span>{c.name}</span>{/each}{leaders.length ? '）' : ''}，顏色越深差距越大（差 20 個百分點以上為最深）。
    {:else}
      圖：粗線為議員選區界線、數字為選區編號；顏色為該選區當選席次最多的政黨，越深占比越高，斜線為兩黨同席。原住民選區未畫出。點選區可跳到該選區開票結果。
    {/if}
  </p>
</div>
