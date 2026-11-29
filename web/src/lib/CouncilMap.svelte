<script lang="ts">
  import { geoIdentity, geoPath } from 'd3-geo'
  import { feature, mesh } from 'topojson-client'
  import { partyColor, partyShort, fullParty, type Race } from './data'

  let { races, onpick }: { races: Race[]; onpick: (county: string) => void } = $props()

  const W = 420, H = 560
  let geo = $state.raw<{ towns: any[]; path: any; countyB: string; townB: string; comp: string } | null>(null)
  let townsOf = $state.raw<Record<string, string[]>>({})
  Promise.all([
    import('taiwan-atlas/towns-mercator-10t.json'),
    fetch('data/council-towns.json').then(r => r.json()),
  ]).then(([m, ct]) => {
    const t = (m as any).default ?? m
    const towns = (feature(t, t.objects.towns) as any).features as any[]
    const proj = geoIdentity().fitExtent([[8, 8], [W - 8, H - 8]], (feature(t, t.objects.counties) as any))
    const path = geoPath(proj)
    geo = {
      towns, path,
      countyB: path(mesh(t, t.objects.counties, (a: any, b: any) => a !== b) as any) ?? '',
      townB: path(mesh(t, t.objects.towns, (a: any, b: any) => a !== b && a.properties.COUNTYNAME === b.properties.COUNTYNAME) as any) ?? '',
      comp: t.objects.compBorders ? path(mesh(t, t.objects.compBorders) as any) ?? '' : '',
    }
    townsOf = ct
  })

  // county|town -> districts covering it (3 towns are split between two districts)
  const byTown = $derived.by(() => {
    const m = new Map<string, Race[]>()
    for (const r of races) for (const tn of townsOf[r.id] ?? []) {
      const k = `${r.county}|${tn}`
      m.set(k, [...(m.get(k) ?? []), r])
    }
    return m
  })
  function seats(rs: Race[]) {
    const m = new Map<string, number>()
    for (const r of rs) for (const c of r.cands) if (c.elected) m.set(partyShort(c.party), (m.get(partyShort(c.party)) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => b[1] - a[1])
  }
  function fill(rs: Race[] | undefined) {
    if (!rs?.length) return { color: 'var(--hair)', op: 1, tie: false }
    const s = seats(rs), tot = s.reduce((a, [, n]) => a + n, 0)
    if (s.length > 1 && s[0][1] === s[1][1]) return { color: 'url(#tie)', op: 1, tie: true }
    return { color: partyColor(fullParty(s[0][0])), op: .35 + .65 * s[0][1] / tot, tie: false }
  }

  let hover = $state<string | null>(null)
  let tip = $state({ x: 0, y: 0 })
  let box = $state<HTMLDivElement>()
  let touch = false
  function show(e: MouseEvent, k: string) { const b = box!.getBoundingClientRect(); hover = k; tip = { x: e.clientX - b.left, y: e.clientY - b.top } }
  const hr = $derived(hover ? byTown.get(hover) ?? [] : [])
</script>

<div class="relative" bind:this={box} onpointerdown={(e) => (touch = e.pointerType !== 'mouse')} role="presentation">
  {#if !geo}
    <div class="grid aspect-[3/4] place-items-center text-sm text-ink-3">地圖載入中…</div>
  {:else}
    {@const g = geo}
    <svg viewBox="0 0 {W} {H}" class="h-auto w-full" role="img" aria-label="縣市議員各選區最多席次政黨地圖">
      <defs>
        <pattern id="tie" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="5" height="5" fill="var(--paper-2)" /><line x1="0" y1="0" x2="0" y2="5" stroke="var(--ink-3)" stroke-width="1.2" />
        </pattern>
        <pattern id="dots2" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".7" fill="var(--paper)" opacity=".35" /></pattern>
      </defs>
      {#each g.towns as f}
        {@const county = f.properties.COUNTYNAME.replace('台', '臺')}
        {@const k = `${county}|${f.properties.TOWNNAME}`}
        {@const rs = byTown.get(k)}
        {@const fl = fill(rs)}
        <g role="button" tabindex="-1" class="cursor-pointer outline-none" onclick={(e) => { if (touch && hover !== k) { show(e, k); return } onpick(county) }} onkeydown={() => {}}
          onpointermove={(e) => e.pointerType === 'mouse' && show(e, k)}
          onpointerleave={(e) => e.pointerType === 'mouse' && (hover = null)}>
          <path d={g.path(f)} fill="var(--paper)" />
          <path d={g.path(f)} fill={fl.color} opacity={hover && hr.length && rs && !rs.some(r => hr.includes(r)) ? fl.op * .5 : fl.op} />
          <path d={g.path(f)} fill="url(#dots2)" />
        </g>
      {/each}
      <path d={g.townB} fill="none" stroke="var(--paper)" stroke-width=".35" opacity=".7" />
      <path d={g.countyB} fill="none" stroke="var(--paper)" stroke-width="1.2" />
      {#if g.comp}<path d={g.comp} fill="none" stroke="var(--ink-3)" stroke-width=".8" stroke-dasharray="3 2" />{/if}
    </svg>
  {/if}
  {#if hover && hr.length}
    {@const s = seats(hr)}
    <div class="pointer-events-none absolute z-10 max-w-[260px] border border-rule bg-paper px-3 py-2 text-sm shadow-[3px_3px_0_var(--hair)]"
      style="left:{Math.min(tip.x + 14, (box?.clientWidth ?? 300) - 250)}px; top:{tip.y + 14}px">
      <div class="font-bold">{hr[0].county}・{hr.map(r => r.label).join('、')}</div>
      <div class="text-xs text-ink-3">{hr.flatMap(r => townsOf[r.id] ?? []).filter((x, i, a) => a.indexOf(x) === i).join('、')}</div>
      <div class="mt-1 flex flex-wrap gap-x-3">
        {#each s as [p, n]}<span class="whitespace-nowrap"><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(fullParty(p))}"></span>{p} <b class="num">{n}</b></span>{/each}
      </div>
      <div class="num text-xs text-ink-3">應選 {hr.reduce((a, r) => a + r.seats, 0)} 席</div>
    </div>
  {/if}
</div>
