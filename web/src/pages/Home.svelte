<script lang="ts">
  import TaiwanMap from '$lib/TaiwanMap.svelte'
  import CouncilMap from '$lib/CouncilMap.svelte'
  import SeatBar from '$lib/SeatBar.svelte'
  import { COUNTY_ORDER, SIX, fmt, pct, partyColor, partyShort, tally, margin, type Results } from '$lib/data'

  let { data, go }: { data: Results; go: (c: string) => void } = $props()
  const mayors = $derived(COUNTY_ORDER.map(c => data.results.find(r => r.kind === 'mayor' && r.county === c)!).filter(Boolean))
  const council = $derived(data.results.filter(r => r.kind === 'council'))
  const mt = $derived(tally(mayors))
  const ct = $derived(tally(council))
  const closest = $derived([...mayors].sort((a, b) => margin(a) - margin(b))[0])
  let mapMode = $state<'mayor' | 'council'>('mayor')
  const regional = $derived(council.filter(r => r.id.startsWith('T1')))
</script>

<article>
  <!-- 頭條 -->
  <section class="grid gap-x-10 gap-y-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
    <div class="lg:border-r lg:border-hair lg:pr-10">
      <div class="kicker">縣市長選舉・頭條</div>
      <h2 class="mt-1 text-[28px] leading-tight font-black sm:text-4xl">{#each mt as [p, n], i}<span class="whitespace-nowrap">{p}&nbsp;{n}&nbsp;席{i < mt.length - 1 ? '、' : ''}</span>{/each}</h2>
      <p class="mt-3 text-[17px] text-ink-2 leading-8">
        22 個縣市長全數開出。{#if closest}最激烈的是{closest.county}，{closest.cands[0].name}僅以
        <b class="num text-ink">{pct(margin(closest))}</b> 個百分點、<b class="num text-ink">{fmt(closest.cands[0].votes - closest.cands[1].votes)}</b> 票之差勝出。{/if}
        縣市議員 {council.length} 個選區共選出 <b class="num text-ink">{ct.reduce((a, [, n]) => a + n, 0)}</b> 席。
      </p>
      <figure class="mt-5">
        <div class="mb-2 flex gap-1 text-sm" role="tablist" aria-label="地圖">
          {#each [['mayor', '縣市長'], ['council', '縣市議員']] as [k, t]}
            <button role="tab" aria-selected={mapMode === k} onclick={() => (mapMode = k as typeof mapMode)}
              class="min-h-9 px-3.5 py-1 border {mapMode === k ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{t}</button>
          {/each}
        </div>
        {#if mapMode === 'mayor'}
          <TaiwanMap mayors={mayors} onpick={go} />
          <figcaption class="mt-1 text-xs text-ink-3">圖：各縣市首長當選人所屬政黨。點選縣市查看完整開票結果。金門、連江以框線示意位置。</figcaption>
        {:else}
          <CouncilMap races={regional} onpick={go} />
          <figcaption class="mt-1 text-xs text-ink-3">圖：{regional.length} 個區域議員選區中，當選席次最多的政黨；顏色越深代表該黨占該選區席次比例越高，斜線為兩黨席次相同。原住民選區與一般選區範圍重疊，未畫在圖上。竹北市、新竹市東區與北區由兩個選區共用，以兩區合計。</figcaption>
        {/if}
      </figure>
    </div>

    <div>
      <div class="space-y-6">
        <SeatBar title="縣市長" rows={mt} total={mayors.length} />
        <SeatBar title="縣市議員" rows={ct} total={ct.reduce((a, [, n]) => a + n, 0)} />
      </div>

      <h3 class="rule-2 mt-8 pt-2 text-base font-bold">22 縣市長當選名單</h3>
      <ol class="mt-1 sm:columns-2 sm:gap-8">
        {#each mayors as r (r.id)}
          {@const w = r.cands.find(c => c.elected) ?? r.cands[0]}
          <li class="break-inside-avoid border-b border-hair">
            <button class="flex w-full items-baseline gap-2 py-1.5 text-left hover:bg-paper-2" onclick={() => go(r.county)}>
              <span class="w-14 shrink-0 text-sm text-ink-3">{r.county}</span>
              <span class="inline-block size-2.5 shrink-0 self-center" style="background:{partyColor(w.party)}"></span>
              <span class="font-bold">{w.name}</span>
              <span class="text-xs text-ink-3">{partyShort(w.party)}</span>
              <span class="num ml-auto text-sm">{pct(w.pct, 1)}%</span>
            </button>
          </li>
        {/each}
      </ol>
    </div>
  </section>

  <!-- 六都 -->
  <section class="rule-2 mt-10 pt-3">
    <div class="kicker">六都</div>
    <div class="mt-3 grid gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">
      {#each SIX as c}
        {@const r = mayors.find(x => x.county === c)}
        {#if r}
          <button class="group block text-left" onclick={() => go(c)}>
            <h4 class="flex items-baseline justify-between border-b border-rule pb-1">
              <span class="text-xl font-black group-hover:underline decoration-1 underline-offset-4">{r.label}</span>
              <span class="num text-xs text-ink-3">差距 {pct(margin(r), 1)} 個百分點</span>
            </h4>
            {#each r.cands.slice(0, 2) as k}
              <div class="mt-2">
                <div class="flex items-baseline gap-2">
                  <span class={k.elected ? 'font-bold' : 'text-ink-2'}>{k.name}</span>
                  <span class="text-xs text-ink-3">{partyShort(k.party)}</span>
                  {#if k.elected}<span class="bg-accent px-1.5 py-[2px] text-[11px] leading-none text-paper">當選</span>{/if}
                  <span class="num ml-auto {k.elected ? 'font-bold' : 'text-ink-2'}">{fmt(k.votes)}</span>
                </div>
                <div class="mt-1 h-2 bg-paper-2"><div class="h-full" style="width:{k.pct}%;background:{partyColor(k.party)};opacity:{k.elected ? 1 : .55}"></div></div>
              </div>
            {/each}
          </button>
        {/if}
      {/each}
    </div>
  </section>
</article>
