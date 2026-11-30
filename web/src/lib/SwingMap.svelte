<script lang="ts">
  import { geoIdentity, geoPath } from 'd3-geo'
  import { feature, mesh } from 'topojson-client'
  import { swingFill, type TownSwing } from './compare'

  /** 全台各鄉鎮市區的縣市長「藍綠差距」變化（2022 → 2026）。county 有值時只畫該縣市。 */
  let { towns, county = '', onpick }: {
    towns: Record<string, Record<string, TownSwing>>; county?: string; onpick?: (county: string) => void
  } = $props()

  let topo = $state.raw<any>(null)
  import('taiwan-atlas/towns-mercator-10t.json').then(m => (topo = (m as any).default ?? m))

  const norm = (s: string) => s.replace('台', '臺')
  const W = $derived(county ? 560 : 420), H = $derived(county ? 440 : 560)
  const geo = $derived.by(() => {
    if (!topo) return null
    const inC = (g: any) => !county || norm(g.properties.COUNTYNAME) === county
    const geoms = topo.objects.towns.geometries.filter(inC)
    const fs = geoms.map((g: any) => feature(topo, g)) as any[]
    const proj = geoIdentity().fitExtent([[8, 8], [W - 8, H - 8]], { type: 'FeatureCollection', features: fs } as any)
    const path = geoPath(proj)
    const cb = county ? '' : path(mesh(topo, topo.objects.counties, (a: any, b: any) => a !== b) as any) ?? ''
    const comp = !county && topo.objects.compBorders ? path(mesh(topo, topo.objects.compBorders) as any) ?? '' : ''
    const tb = path(mesh(topo, topo.objects.towns, (a: any, b: any) => a !== b && inC(a) && inC(b)) as any) ?? ''
    return { fs, path, cb, comp, tb }
  })

  let hover = $state<{ c: string; t: string } | null>(null)
  let tip = $state({ x: 0, y: 0 })
  let box = $state<HTMLDivElement>()
  let touch = $state(false)
  function show(e: MouseEvent, c: string, t: string) { const b = box!.getBoundingClientRect(); hover = { c, t }; tip = { x: e.clientX - b.left, y: e.clientY - b.top } }
  function tap(e: MouseEvent, c: string, t: string) {
    if (touch && (hover?.t !== t || hover?.c !== c)) { show(e, c, t); return }
    onpick?.(c)
  }
  const hs = $derived(hover ? towns[hover.c]?.[hover.t] : null)
  const sgn = (n: number) => (n > 0 ? '+' : n < 0 ? '−' : '±') + Math.abs(n).toFixed(1)
</script>

<div class="relative" bind:this={box} onpointerdown={(e) => (touch = e.pointerType !== 'mouse')} role="presentation">
  {#if !geo}
    <div class="grid aspect-[3/4] place-items-center text-sm text-ink-3">地圖載入中…</div>
  {:else}
    {@const g = geo}
    <svg viewBox="0 0 {W} {H}" class="h-auto w-full" role="img" aria-label="{county || '全台'}各鄉鎮市區縣市長藍綠差距變化">
      <defs>
        <pattern id="na-s" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="5" height="5" fill="var(--paper-2)" /><line x1="0" y1="0" x2="0" y2="5" stroke="var(--hair)" stroke-width="1.4" />
        </pattern>
      </defs>
      {#each g.fs as f (f.properties.TOWNCODE)}
        {@const c = norm(f.properties.COUNTYNAME)}
        {@const t = f.properties.TOWNNAME}
        {@const s = towns[c]?.[t]}
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <path d={g.path(f)} class="cursor-pointer" role="button" tabindex="-1"
          fill={s && s.swing != null ? swingFill(s.swing) : 'url(#na-s)'}
          opacity={hover && (hover.t !== t || hover.c !== c) ? .75 : 1}
          onclick={(e) => tap(e, c, t)}
          onpointermove={(e) => e.pointerType === 'mouse' && show(e, c, t)} onpointerleave={(e) => e.pointerType === 'mouse' && (hover = null)} />
      {/each}
      <path d={g.tb} fill="none" stroke="var(--paper)" stroke-width={county ? .8 : .25} class="pointer-events-none" />
      {#if g.cb}<path d={g.cb} fill="none" stroke="var(--ink-2)" stroke-width=".7" class="pointer-events-none" />{/if}
      {#if g.comp}<path d={g.comp} fill="none" stroke="var(--ink-3)" stroke-width=".8" stroke-dasharray="3 2" class="pointer-events-none" />{/if}
    </svg>
  {/if}
  {#if hover}
    <div class="pointer-events-none absolute z-10 w-[230px] border border-rule bg-paper px-3 py-2 text-sm shadow-[3px_3px_0_var(--hair)]"
      style="left:{Math.max(0, Math.min(tip.x + 14, (box?.clientWidth ?? 300) - 232))}px; top:{tip.y + 14}px">
      <div class="font-bold">{county ? '' : hover.c}{hover.t}</div>
      {#if hs}
        <table class="num mt-1 w-full text-xs">
          <thead><tr class="text-ink-3"><th class="text-left font-normal"></th><th class="text-right font-normal">2022</th><th class="text-right font-normal">2026</th></tr></thead>
          <tbody>
            <tr><td><span class="mr-1 inline-block size-2 align-middle" style="background:var(--kmt)"></span>國民黨</td><td class="text-right">{hs.k22.toFixed(1)}%</td><td class="text-right">{hs.k26.toFixed(1)}%</td></tr>
            <tr><td><span class="mr-1 inline-block size-2 align-middle" style="background:var(--dpp)"></span>民進黨</td><td class="text-right">{hs.d22.toFixed(1)}%</td><td class="text-right">{hs.d26.toFixed(1)}%</td></tr>
          </tbody>
        </table>
        {#if hs.swing != null}
          <div class="mt-1 text-xs">藍綠差距變化 <b class="num">{sgn(hs.swing)}</b> 個百分點，{hs.swing > 0 ? '偏向國民黨' : hs.swing < 0 ? '偏向民進黨' : '持平'}</div>
        {:else}
          <div class="mt-1 text-xs text-ink-3">此縣市不計算擺盪（未都由國、民兩黨對決，或當選人換黨籍）</div>
        {/if}
      {/if}
      {#if onpick}<div class="text-xs text-ink-3">{touch ? '再點一次' : '點選'}開啟縣市頁</div>{/if}
    </div>
  {/if}
</div>
