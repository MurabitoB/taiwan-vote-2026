<script lang="ts">
  import { geoIdentity, geoPath } from 'd3-geo'
  import { feature, mesh } from 'topojson-client'
  import topo from 'taiwan-atlas/counties-mercator-10t.json'
  import { partyColor, partyShort, fmt, pct, type Race } from './data'

  let { mayors, onpick }: { mayors: Race[]; onpick: (county: string) => void } = $props()

  const W = 420, H = 560
  const t = topo as any
  const counties = (feature(t, t.objects.counties) as any).features as any[]
  const proj = geoIdentity().fitExtent([[8, 8], [W - 8, H - 8]], { type: 'FeatureCollection', features: counties } as any)
  const path = geoPath(proj)
  const borders = path(mesh(t, t.objects.counties, (a: any, b: any) => a !== b) as any) ?? ''
  const comp = t.objects.compBorders ? path(mesh(t, t.objects.compBorders) as any) ?? '' : ''

  const byCounty = $derived(Object.fromEntries(mayors.map(r => [r.county, r])))
  let hover = $state<string | null>(null)
  let tip = $state({ x: 0, y: 0 })
  let box: HTMLDivElement

  function move(e: PointerEvent, name: string) {
    const b = box.getBoundingClientRect()
    hover = name; tip = { x: e.clientX - b.left, y: e.clientY - b.top }
  }
  let touch = false
  function tap(e: MouseEvent, name: string) {
    // 觸控：第一次點顯示說明，再點一次才開啟縣市頁
    if (touch && hover !== name) { move(e as PointerEvent, name); return }
    onpick(name)
  }
  const hr = $derived(hover ? byCounty[hover] : null)
  const hw = $derived(hr ? hr.cands.find(c => c.elected) ?? hr.cands[0] : null)
</script>

<div class="relative" bind:this={box} onpointerdown={(e) => (touch = e.pointerType !== 'mouse')} role="presentation">
  <svg viewBox="0 0 {W} {H}" class="w-full h-auto" role="img" aria-label="各縣市首長當選人政黨地圖">
    <defs>
      <!-- 網點：模擬報紙印刷的半色調 -->
      <pattern id="dots" width="4" height="4" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r=".7" fill="var(--paper)" opacity=".35" />
      </pattern>
    </defs>
    {#each counties as f (f.properties.COUNTYNAME)}
      {@const name = f.properties.COUNTYNAME.replace('台', '臺')}
      {@const r = byCounty[name]}
      {@const w = r ? r.cands.find(c => c.elected) ?? r.cands[0] : null}
      <!-- svelte-ignore a11y_click_events_have_key_events -->
      <g role="button" tabindex="0" aria-label="{name}：{w ? `${w.name}（${partyShort(w.party)}）當選` : ''}"
        class="cursor-pointer outline-none"
        onclick={(e) => tap(e, name)}
        onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && onpick(name)}
        onpointermove={(e) => e.pointerType === 'mouse' && move(e, name)} onpointerleave={(e) => e.pointerType === 'mouse' && (hover = null)}>
        <path d={path(f)} fill={w ? partyColor(w.party) : 'var(--hair)'} opacity={hover && hover !== name ? .55 : 1} />
        <path d={path(f)} fill="url(#dots)" />
      </g>
    {/each}
    <path d={borders} fill="none" stroke="var(--paper)" stroke-width="1" />
    {#if comp}<path d={comp} fill="none" stroke="var(--ink-3)" stroke-width=".8" stroke-dasharray="3 2" />{/if}
  </svg>
  {#if hr && hw}
    <div class="pointer-events-none absolute z-10 border border-rule bg-paper px-3 py-2 text-sm shadow-[3px_3px_0_var(--hair)] whitespace-nowrap"
      style="left:{Math.min(tip.x + 14, W - 40)}px; top:{tip.y + 14}px">
      <div class="font-bold">{hr.county}</div>
      <div><span class="inline-block size-2.5 mr-1.5 align-middle" style="background:{partyColor(hw.party)}"></span>{hw.name}（{partyShort(hw.party)}）</div>
      <div class="num text-ink-3">{fmt(hw.votes)} 票・{pct(hw.pct)}%</div>
    </div>
  {/if}
</div>
