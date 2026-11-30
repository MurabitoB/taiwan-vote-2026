<script lang="ts">
  import { geoIdentity, geoPath } from 'd3-geo'
  import { feature, mesh } from 'topojson-client'
  import topo from 'taiwan-atlas/counties-mercator-10t.json'
  import { partyColor } from './data'

  /** 各縣市首長政黨的小地圖；flips 內的縣市加粗外框。 */
  let { party, flips = [], label }: { party: Record<string, string>; flips?: string[]; label: string } = $props()

  const W = 300, H = 400
  const t = topo as any
  const fs = (feature(t, t.objects.counties) as any).features as any[]
  const path = geoPath(geoIdentity().fitExtent([[6, 6], [W - 6, H - 6]], { type: 'FeatureCollection', features: fs } as any))
  const borders = path(mesh(t, t.objects.counties, (a: any, b: any) => a !== b) as any) ?? ''
  const comp = t.objects.compBorders ? path(mesh(t, t.objects.compBorders) as any) ?? '' : ''
  const norm = (s: string) => s.replace('台', '臺')
</script>

<svg viewBox="0 0 {W} {H}" class="h-auto w-full" role="img" aria-label={label}>
  <defs>
    <pattern id="dots-m" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".7" fill="var(--paper)" opacity=".35" /></pattern>
  </defs>
  {#each fs as f (f.properties.COUNTYNAME)}
    {@const n = norm(f.properties.COUNTYNAME)}
    <path d={path(f)} fill={party[n] ? partyColor(party[n]) : 'var(--hair)'} />
    <path d={path(f)} fill="url(#dots-m)" />
  {/each}
  <path d={borders} fill="none" stroke="var(--paper)" stroke-width="1" />
  {#each fs.filter(f => flips.includes(norm(f.properties.COUNTYNAME))) as f}
    <path d={path(f)} fill="none" stroke="var(--ink)" stroke-width="1.4" stroke-linejoin="round" />
  {/each}
  {#if comp}<path d={comp} fill="none" stroke="var(--ink-3)" stroke-width=".8" stroke-dasharray="3 2" />{/if}
</svg>
