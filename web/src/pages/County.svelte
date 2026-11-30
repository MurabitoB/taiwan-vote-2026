<script lang="ts">
  import CandTable from '$lib/CandTable.svelte'
  import MediaTable from '$lib/MediaTable.svelte'
  import TrendChart from '$lib/TrendChart.svelte'
  import SeatBar from '$lib/SeatBar.svelte'
  import CountyMap from '$lib/CountyMap.svelte'
  import CountyCompare from '$lib/CountyCompare.svelte'
  import { tick } from 'svelte'
  import { SOURCES, fmt, pct, partyShort, tally, councilKind, type Results } from '$lib/data'

  let { data, county }: { data: Results; county: string } = $props()
  const mayor = $derived(data.results.find(r => r.kind === 'mayor' && r.county === county))
  const districts = $derived(data.results.filter(r => r.kind === 'council' && r.county === county))
  const ct = $derived(tally(districts))
  const w = $derived(mayor?.cands.find(c => c.elected))
  const title = $derived(mayor?.label.replace(county, '') ?? '')
  const mediaSrcs = $derived(SOURCES.filter(s => s === '中選會' || data.media?.[county]?.cands.some(c => c.votes[s] !== undefined)))
  let kind = $state<'全部' | '區域' | '平地原住民' | '山地原住民'>('全部')
  const kinds = $derived(['全部', ...new Set(districts.map(d => councilKind(d.id)))] as typeof kind[])
  async function toDistrict(id: string) {
    kind = '全部'
    await tick()
    document.getElementById(`d-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
  const shown = $derived(kind === '全部' ? districts : districts.filter(d => councilKind(d.id) === kind))
</script>

{#if mayor}
  <article>
    <div class="kicker">{county}・{title}選舉</div>
    {#if w}
      <h2 class="mt-1 text-[28px] leading-tight font-black sm:text-[40px]">{w.name}當選{county}{title}</h2>
      <p class="mt-2 text-[17px] text-ink-2">
        {partyShort(w.party)}籍的{w.name}拿下 <b class="num text-ink">{fmt(w.votes)}</b> 票、得票率 <b class="num text-ink">{pct(w.pct)}%</b>{#if mayor.cands[1]}，領先{mayor.cands[1].name} <b class="num text-ink">{fmt(w.votes - mayor.cands[1].votes)}</b> 票{/if}。
        全縣市 <span class="num">{fmt(mayor.stations)}</span> 個投票所全數開出。
      </p>
    {/if}

    <section class="mt-6">
      <h3 class="rule-1 pt-1.5 text-sm font-bold">地圖</h3>
      <div class="mt-2 max-w-3xl"><CountyMap {county} {mayor} {districts} onDistrict={toDistrict} /></div>
    </section>

    <div class="mt-8 grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <section>
        <h3 class="rule-1 pt-1.5 text-sm font-bold">中選會最終結果</h3>
        <div class="mt-2"><CandTable race={mayor} /></div>
        <p class="mt-2 text-xs text-ink-3">資料時間 {mayor.updated}・投票所 {fmt(mayor.counted)} / {fmt(mayor.stations)}</p>
      </section>
      <section>
        <h3 class="rule-1 pt-1.5 text-sm font-bold">各電視台最後公布的票數</h3>
        <div class="mt-2"><MediaTable race={mayor} {data} /></div>
      </section>
    </div>

    <section class="mt-8">
      <h3 class="rule-1 pt-1.5 text-sm font-bold">開票過程：得票率走勢</h3>
      <div class="mt-2"><TrendChart race={mayor} sources={mediaSrcs} /></div>
    </section>

    <CountyCompare {county} />

    {#if districts.length}
      <section class="rule-2 mt-10 pt-3">
        <div class="kicker">{county}議員選舉</div>
        <div class="mt-2 max-w-xl"><SeatBar title="當選席次" rows={ct} total={ct.reduce((a, [, n]) => a + n, 0)} /></div>
        {#if kinds.length > 2}
          <div class="mt-4 flex flex-wrap gap-1 text-sm">
            {#each kinds as k}
              <button onclick={() => (kind = k)} class="px-2.5 py-0.5 border {k === kind ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{k}</button>
            {/each}
          </div>
        {/if}
        <div class="mt-4 grid gap-x-8 gap-y-8 md:grid-cols-2 xl:grid-cols-3">
          {#each shown as d (d.id)}
            <div class="min-w-0 scroll-mt-4" id="d-{d.id}">
              <h4 class="flex items-baseline justify-between gap-2 border-b border-rule pb-1">
                <span class="text-lg font-bold">{d.label}</span>
                <span class="text-xs text-ink-3 whitespace-nowrap">應選 {d.seats}{d.women ? `（婦女 ${d.women}）` : ''}</span>
              </h4>
              {#if d.towns}<p class="mt-1 text-xs text-ink-3">{d.towns}</p>{/if}
              <div class="mt-1"><CandTable race={d} limit={d.seats + 2} /></div>
            </div>
          {/each}
        </div>
      </section>
    {/if}
  </article>
{:else}
  <p>找不到「{county}」。</p>
{/if}
