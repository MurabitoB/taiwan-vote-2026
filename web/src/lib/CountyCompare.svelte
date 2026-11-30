<script lang="ts">
  import SwingMap from './SwingMap.svelte'
  import { partyColor, partyShort, fmt } from './data'
  import { freshOf, loadCompare, ranAgain, signed, swingFill, type Compare } from './compare'

  let { county }: { county: string } = $props()
  let c = $state.raw<Compare | null>(null)
  loadCompare().then(x => (c = x)).catch(() => {})

  const m = $derived(c?.mayors.find(x => x.county === county))
  const seats = $derived(Object.entries(c?.seats[county] ?? {}).sort((a, b) => b[1][1] - a[1][1] || b[1][0] - a[1][0]))
  const tot = $derived(seats.reduce((x, [, v]) => [x[0] + v[0], x[1] + v[1]], [0, 0]))
  const people = $derived(c?.people.filter(p => p.county === county) ?? [])
  const ran = $derived(people.filter(p => ranAgain(p.status)))
  const won = $derived(ran.filter(p => p.status === '連任'))
  const lost = $derived(ran.filter(p => p.status === '落選'))
  const fresh = $derived(c ? [...freshOf(c, county).values()].reduce((a, b) => a + b, 0) : 0)
  const rate = (a: number, b: number) => (b ? `${(a / b * 100).toFixed(0)}%` : '–')
  const short = (s: string) => partyShort(s)
</script>

{#if c && m}
  <section class="rule-2 mt-10 pt-3" id="vs2022">
    <div class="kicker">與 2022 年比較</div>
    <h3 class="mt-1 text-xl font-black">
      {#if m.flip && m.same}{m.w26.name}連任，黨籍由{short(m.w22.party)}改為{short(m.w26.party)}{:else if m.flip}{short(m.w22.party)}→{short(m.w26.party)}，{county}政黨輪替{:else if m.same}{m.w26.name}連任{:else}{short(m.w26.party)}續任執政，{m.w26.name}接棒{/if}
    </h3>
    <div class="mt-3 grid gap-x-10 gap-y-6 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div>
        <table class="num w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium"></th><th class="text-left font-medium">當選人</th><th class="text-right font-medium">得票率</th><th class="text-right font-medium">領先</th></tr></thead>
          <tbody>
            {#each [['2022', m.w22], ['2026', m.w26]] as [y, w]}
              {@const ww = w as typeof m.w22}
              <tr class="border-b border-hair">
                <td class="py-1.5 text-ink-3">{y}</td>
                <td><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(ww.party)}"></span>{ww.name}<span class="ml-1 text-xs text-ink-3">{short(ww.party)}</span></td>
                <td class="text-right">{ww.pct.toFixed(2)}%</td><td class="text-right">{ww.margin.toFixed(1)}</td>
              </tr>
            {/each}
          </tbody>
        </table>
        <p class="mt-2 text-sm leading-7 text-ink-2">
          國民黨得票率 {m.k22.toFixed(1)}% → {m.k26.toFixed(1)}%，民進黨 {m.d22.toFixed(1)}% → {m.d26.toFixed(1)}%。
          {#if m.swing != null}藍綠差距變化 <b class="num text-ink">{signed(m.swing)}</b> 個百分點（{m.swing > 0 ? '往國民黨移動' : '往民進黨移動'}）。{:else}{m.same && m.flip ? '當選人是同一人換了黨籍，' : '兩屆不是都由國、民兩黨對決，'}不計算擺盪。{/if}
          有效票 {fmt(m.valid22)} → {fmt(m.valid26)}。
        </p>

        <h4 class="rule-1 mt-6 pt-1.5 text-sm font-bold">議員席次</h4>
        <table class="num mt-1 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">政黨</th><th class="text-right font-medium">2022</th><th class="text-right font-medium">2026</th><th class="text-right font-medium">增減</th></tr></thead>
          <tbody>
            {#each seats as [p, [a, b]]}
              <tr class="border-b border-hair">
                <td class="py-1"><span class="mr-1.5 inline-block size-2.5 align-middle" style="background:{partyColor(p)}"></span>{short(p)}</td>
                <td class="text-right">{a}</td><td class="text-right font-bold">{b}</td><td class="text-right">{signed(b - a, 0)}</td>
              </tr>
            {/each}
            <tr class="text-ink-3"><td class="py-1">合計</td><td class="text-right">{tot[0]}</td><td class="text-right">{tot[1]}</td><td class="text-right">{signed(tot[1] - tot[0], 0)}</td></tr>
          </tbody>
        </table>
        <p class="mt-3 text-sm leading-7 text-ink-2">
          2022 年當選的 {people.length} 位議員，{ran.length} 人再選議員，<b class="text-ink">{won.length} 人連任（{rate(won.length, ran.length)}）</b>、{lost.length} 人落選；
          這屆 {tot[1]} 席中有 {fresh} 席是新面孔。
          {#if lost.length}落選的現任：{lost.map(p => `${p.name}（${short(p.p22)}）`).join('、')}。{/if}
        </p>
        <p class="mt-1 text-xs text-ink-3">全國對照與名單見「<a href="#/四年對照">四年對照</a>」。</p>
      </div>
      <figure>
        <SwingMap towns={c.towns} {county} />
        <div class="mt-2 flex items-center gap-2 text-xs text-ink-3">
          <span>偏民進黨</span>
          <span class="flex h-3 flex-1">{#each [-20, -15, -10, -5, -1, 1, 5, 10, 15, 20] as s}<span class="flex-1" style="background:{swingFill(s)}"></span>{/each}</span>
          <span>偏國民黨</span>
        </div>
        <figcaption class="mt-1 text-xs leading-6 text-ink-3">圖：各鄉鎮市區縣市長「藍綠差距」（國民黨得票率減民進黨）2022 → 2026 的變化，越深移動越多，20 個百分點以上最深。</figcaption>
      </figure>
    </div>
  </section>
{/if}
