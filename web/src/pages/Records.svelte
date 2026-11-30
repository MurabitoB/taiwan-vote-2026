<script lang="ts">
  import { COUNTY_ORDER, fmt, fullParty, partyColor, partyShort, type Results } from '$lib/data'

  let { data, go }: { data: Results; go: (c: string) => void } = $props()

  type Rec = { type: string; offense: string; status: string; statusText: string; case: string; url: string }
  type Person = {
    name: string; county: string; race: string; label: string; kind: 'mayor' | 'council'; party: string
    elected: boolean; votes: number; incumbent: boolean; cat: string; tags: string[]
    records: Rec[]; invalid: number; family: number; link: string
  }
  type RecordsFile = { source: string; license: string; author: string; fetched: string; people: Person[] }
  let rf = $state<RecordsFile | null>(null)
  fetch('data/records.json').then(r => r.json()).then(x => (rf = x))
  // 全體 2022 當選、2026 再選議員者的連任數 / 人數（四年對照）
  let base = $state<[number, number] | null>(null)
  fetch('data/compare.json').then(r => r.json()).then((c: { people: { status: string }[] }) => {
    const r = c.people.filter(p => p.status === '連任' || p.status === '落選')
    base = [r.filter(p => p.status === '連任').length, r.length]
  }).catch(() => {})

  const CATS = [
    ['有罪', '刑事有罪判決', '法院曾判決有罪（含未定讞或狀態未確認）'],
    ['起訴中', '起訴中', '已被起訴或自訴，法院尚未判決有罪'],
    ['當選無效', '當選無效', '曾被民事判決當選無效，不是刑事紀錄'],
    ['行政罰', '行政罰', '例如酒駕行政罰，不是刑事紀錄'],
    ['家族', '家族接棒', '本人沒有紀錄，是親屬有紀錄'],
  ] as const
  const catName = (c: string) => CATS.find(x => x[0] === c)?.[1] ?? c
  const TYPES = [
    ['有罪', '法院判決有罪。'],
    ['起訴中', '檢察官已起訴，或被他人提起自訴，法院還沒判決；罪名是起訴書或自訴狀寫的，不是法院認定的。'],
    ['行政罰', '例如酒駕被開罰單，屬行政處分，不是刑事處罰。'],
  ] as const
  const STATUS = [
    ['定讞', '判決確定，已經不能再上訴。'],
    ['未定讞', '已判有罪，但還在上訴中，之後可能改判，包括改判無罪。'],
    ['狀態未確認', '原網站查不到判決是否已確定，例如判決後可以上訴，但判決庫找不到上級審紀錄；有可能其實已經確定。'],
  ] as const
  const tip = (r: { type: string; status: string }) =>
    `${TYPES.find(t => t[0] === r.type)?.[1] ?? ''}${STATUS.find(t => t[0] === r.status)?.[1] ?? ''}`
  const people = $derived(rf?.people ?? [])
  const rate = (a: number, b: number) => b ? `${Math.round(a / b * 100)}%` : '–'

  const council = $derived(data.results.filter(r => r.kind !== 'mayor').flatMap(r => r.cands))
  const seats = $derived(council.filter(c => c.elected).length)
  const conv = $derived(people.filter(p => p.cat === '有罪'))
  const convC = $derived(conv.filter(p => p.kind === 'council'))
  const serious = $derived(people.filter(p => p.elected && p.kind === 'council' && (p.cat === '有罪' || p.cat === '起訴中')).length)
  const mayors = $derived(people.filter(p => p.kind === 'mayor' && p.elected && (p.cat === '有罪' || p.cat === '起訴中')))

  const byParty = $derived.by(() => {
    const m = new Map<string, { n: number; e: number }>()
    for (const p of conv) { const k = partyShort(p.party); const o = m.get(k) ?? { n: 0, e: 0 }; o.n++; o.e += +p.elected; m.set(k, o) }
    return [...m.entries()].sort((a, b) => b[1].e - a[1].e || b[1].n - a[1].n)
  })
  const byCounty = $derived.by(() => {
    const m = new Map<string, number>()
    for (const p of people) if (p.elected && (p.cat === '有罪' || p.cat === '起訴中')) m.set(p.county, (m.get(p.county) ?? 0) + 1)
    return COUNTY_ORDER.map(c => [c, m.get(c) ?? 0] as const).filter(([, n]) => n).sort((a, b) => b[1] - a[1])
  })
  const maxCounty = $derived(Math.max(1, ...byCounty.map(([, n]) => n)))

  // list filters
  let fCat = $state<string>('有罪')
  let fRes = $state<'all' | 'won' | 'lost'>('won')
  let fCounty = $state('')
  const list = $derived(people
    .filter(p => (!fCat || p.cat === fCat) && (fRes === 'all' || (fRes === 'won') === p.elected) && (!fCounty || p.county === fCounty))
    .sort((a, b) => +(b.kind === 'mayor') - +(a.kind === 'mayor') || COUNTY_ORDER.indexOf(a.county) - COUNTY_ORDER.indexOf(b.county) || a.label.localeCompare(b.label, 'zh-Hant', { numeric: true })))
</script>

{#if !rf}
  <p class="text-ink-3">載入中…</p>
{:else}
  <article class="max-w-4xl">
    <p class="kicker">事後對照・參選人刑事紀錄</p>
    <h2 class="mt-1 text-[28px] leading-tight font-black sm:text-[38px]">
      <span class="whitespace-nowrap">有罪判決參選人 </span><span class="whitespace-nowrap">{conv.filter(p => p.elected).length} 人當選，</span><span class="whitespace-nowrap">現任議員多數連任</span>
    </h2>
    <p class="mt-3 text-[17px] leading-8 text-ink-2">
      把台灣前進整理的「<a href={rf.source} target="_blank" rel="noopener">2026 台灣政治人物刑事紀錄圖鑑</a>」與中選會最終結果逐一對照：
      網站列出的 {people.length} 位參選人中，有 {conv.length} 人曾被法院判決有罪，其中 <b class="text-ink">{conv.filter(p => p.elected).length} 人當選</b>。
      全台 {fmt(seats)} 席議員，有 <b class="text-ink">{serious} 席</b>（{(serious / seats * 100).toFixed(1)}%）由有罪判決或起訴中的參選人拿下；縣市長當選人中也有 {mayors.length} 位被列入。
    </p>

    <section class="mt-8">
      <h3 class="rule-2 pt-2 text-xl font-black">一、各類紀錄的當選情況</h3>
      <div class="overflow-x-auto">
        <table class="num mt-3 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">網站分類</th><th class="text-right font-medium">參選</th><th class="text-right font-medium">當選</th><th class="text-right font-medium">當選率</th>
          </tr></thead>
          <tbody>
            {#each CATS as [k, n, d]}
              {@const g = people.filter(p => p.cat === k)}
              <tr class="border-b border-hair">
                <td class="py-1.5"><b>{n}</b><span class="ml-2 hidden text-xs text-ink-3 sm:inline">{d}</span></td>
                <td class="text-right">{g.length}</td><td class="text-right">{g.filter(p => p.elected).length}</td>
                <td class="text-right">{rate(g.filter(p => p.elected).length, g.length)}</td>
              </tr>
            {/each}
            <tr class="text-ink-3">
              <td class="py-1.5">對照：全體議員參選人</td><td class="text-right">{fmt(council.length)}</td><td class="text-right">{fmt(seats)}</td><td class="text-right">{rate(seats, council.length)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs text-ink-3"><span class="sm:hidden">當選無效是民事判決、行政罰不是刑事處罰，兩者都不是前科；家族接棒是親屬有紀錄、本人沒有。</span>每人只歸一類，依「有罪 → 起訴中 → 當選無效 → 行政罰 → 家族接棒」的順序。</p>

      <h4 class="mt-6 font-bold">有罪判決的議員參選人：現任與新人差很多</h4>
      <div class="mt-2 grid grid-cols-3 border-y border-rule text-center">
        {#each [['全部', convC], ['現任', convC.filter(p => p.incumbent)], ['非現任', convC.filter(p => !p.incumbent)]] as [t, g]}
          {@const gg = g as Person[]}
          <div class="border-r border-hair py-3 last:border-r-0">
            <div class="text-xs text-ink-3">{t}</div>
            <div class="num text-[28px] font-black leading-tight">{rate(gg.filter(p => p.elected).length, gg.length)}</div>
            <div class="num text-xs text-ink-3">{gg.filter(p => p.elected).length} / {gg.length} 人當選</div>
          </div>
        {/each}
      </div>
      <p class="mt-1 text-xs leading-6 text-ink-3">
        現任者本來就比較容易當選。{#if base}對照：2022 年當選、這次再選議員的全體 {base[1]} 人，連任率 {rate(base[0], base[1])}（見「<a href="#/四年對照">四年對照</a>」）。{/if}
        兩邊「現任」的定義略有不同（這裡依原網站標示），而且連任與否還受選區、政黨等因素影響，不能據此直接推論選民是否在意前科。
      </p>
    </section>

    <section class="mt-10 grid gap-x-10 gap-y-8 sm:grid-cols-2">
      <div>
        <h3 class="rule-1 pt-1.5 text-sm font-bold">有罪判決參選人，依政黨</h3>
        <table class="num mt-2 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">政黨</th><th class="text-right font-medium">當選 / 參選</th></tr></thead>
          <tbody>
            {#each byParty as [p, o]}
              <tr class="border-b border-hair">
                <td class="py-1.5"><span class="mr-1.5 inline-block size-2.5 align-middle" style="background:{partyColor(fullParty(p))}"></span>{p}</td>
                <td class="text-right"><b>{o.e}</b> / {o.n}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <div>
        <h3 class="rule-1 pt-1.5 text-sm font-bold">有罪或起訴中的當選人，依縣市</h3>
        <div class="mt-2">
          {#each byCounty as [c, n]}
            <button class="flex w-full items-center gap-2 py-0.5 text-left text-sm hover:bg-paper-2" onclick={() => { fCounty = c; fCat = ''; fRes = 'won'; document.getElementById('list')?.scrollIntoView({ behavior: 'smooth' }) }}>
              <span class="w-14 shrink-0">{c}</span>
              <span class="h-3 bg-ink" style="width:{n / maxCounty * 70}%"></span>
              <span class="num text-xs">{n}</span>
            </button>
          {/each}
        </div>
        <p class="mt-1 text-xs text-ink-3">點縣市可在下方名單篩選。</p>
      </div>
    </section>

    <section class="mt-10" id="list">
      <h3 class="rule-2 pt-2 text-xl font-black">二、名單</h3>
      <div class="mt-3 flex flex-wrap items-center gap-1 text-sm">
        {#each [['', '全部'], ...CATS.map(([k, n]) => [k, n])] as [k, n]}
          <button onclick={() => (fCat = k)} class="min-h-9 border px-3 {fCat === k ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{n}</button>
        {/each}
      </div>
      <div class="mt-1 flex flex-wrap items-center gap-1 text-sm">
        {#each [['won', '當選'], ['lost', '落選'], ['all', '全部']] as [k, n]}
          <button onclick={() => (fRes = k as typeof fRes)} class="min-h-9 border px-3 {fRes === k ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{n}</button>
        {/each}
        <select class="ml-1 min-h-9 border border-hair bg-paper px-2 text-ink" bind:value={fCounty}>
          <option value="">全部縣市</option>
          {#each COUNTY_ORDER as c}<option value={c}>{c}</option>{/each}
        </select>
        <span class="num ml-auto text-xs text-ink-3">{list.length} 人</span>
      </div>

      <dl class="mt-4 grid gap-x-8 gap-y-3 border-y border-rule py-3 text-sm sm:grid-cols-2">
        <div>
          <dt class="text-xs font-bold tracking-wider text-ink-3">案件類型</dt>
          {#each TYPES as [k, d]}<dd class="mt-1 leading-6"><b class="mr-1">［{k}］</b><span class="text-ink-2">{d}</span></dd>{/each}
        </div>
        <div>
          <dt class="text-xs font-bold tracking-wider text-ink-3">判決狀態</dt>
          {#each STATUS as [k, d]}<dd class="mt-1 leading-6"><b class="mr-1">［{k}］</b><span class="text-ink-2">{d}</span></dd>{/each}
        </div>
        <p class="text-xs leading-6 text-ink-3 sm:col-span-2">每筆案件標示為［類型・狀態］，例如［有罪・未定讞］＝法院已判有罪，但還在上訴中。起訴中的案件還沒有判決，所以不標狀態。定讞也不一定等於「前科」（例如緩刑期滿未撤銷，刑的宣告失效），個案請點「判決」看判決書。</p>
      </dl>

      <ul class="mt-3">
        {#each list as p (p.race + p.name)}
          <li class="border-b border-hair py-3">
            <div class="flex flex-wrap items-baseline gap-x-2">
              <span class="inline-block size-2.5 self-center" style="background:{partyColor(p.party)}"></span>
              <b class="text-[17px]">{p.name}</b>
              <span class="text-sm text-ink-2">{partyShort(p.party)}</span>
              <button class="text-sm text-ink-2 underline decoration-hair underline-offset-4" onclick={() => go(p.county)}>{p.county}{p.kind === 'mayor' ? (p.county.endsWith('市') ? '市長' : '縣長') : ` 議員${p.label}`}</button>
              {#if p.incumbent}<span class="text-xs text-ink-3">現任</span>{/if}
              <span class="ml-auto text-sm {p.elected ? 'font-bold text-accent' : 'text-ink-3'}">{p.elected ? '當選' : '落選'}<span class="num ml-1 font-normal text-ink-3">{fmt(p.votes)} 票</span></span>
            </div>
            <div class="mt-1 text-xs text-ink-3">{catName(p.cat)}{#if p.invalid}・當選無效判決 {p.invalid} 件{/if}{#if p.family}・家族紀錄 {p.family} 筆{/if}</div>
            {#if p.records.length}
              <ul class="mt-1 space-y-0.5 text-sm">
                {#each p.records as r}
                  <li class="flex gap-2 leading-6">
                    <span class="shrink-0 cursor-help text-xs leading-6 {r.type === '有罪' ? 'text-ink' : 'text-ink-3'}" title={tip(r)}>［{r.type}{r.type === '起訴中' || r.status === r.type ? '' : `・${r.status}`}］</span>
                    <span class="min-w-0 text-ink-2">{r.offense}{#if r.url}　<a href={r.url} target="_blank" rel="noopener" class="text-xs">判決</a>{/if}</span>
                  </li>
                {/each}
              </ul>
            {/if}
            <a href={p.link} target="_blank" rel="noopener" class="mt-1 inline-block text-xs">在原網站查看完整紀錄與來源 →</a>
          </li>
        {:else}
          <li class="py-6 text-sm text-ink-3">沒有符合條件的參選人。</li>
        {/each}
      </ul>
    </section>

    <section class="rule-1 mt-10 pt-2 text-xs leading-6 text-ink-3">
      <h3 class="text-sm font-bold text-ink-2">資料與限制</h3>
      <ul class="mt-1 list-disc pl-5">
        <li>參選人紀錄取自<a href={rf.source} target="_blank" rel="noopener">台灣前進「2026 台灣政治人物刑事紀錄圖鑑」</a>（{rf.license} 授權），抓取時間 {rf.fetched}；當選結果為中選會最終公告。</li>
        <li>原網站由政黨聯盟（時代力量、台灣基進、綠黨、小歐盟）依公開判決書與具名報導整理。<b>沒被列入不代表沒有紀錄</b>，收錄範圍以原網站為準。</li>
        <li>原網站註明：列名不代表有前科，親人紀錄不等於本人紀錄。判決狀態：「定讞」是判決確定、已無法再上訴；「未定讞」是已判有罪但還在上訴中；「狀態未確認」是原網站查不到是否已確定（例如可上訴但判決庫查無上級審），可能其實已經確定。請以判決書為準。</li>
        <li>「當選無效」為民事判決，「行政罰」不是刑事處罰，兩者都不是前科。</li>
        <li>對照程式：<a href="https://github.com/MurabitoB/taiwan-vote-2026/blob/main/scripts/records.py">scripts/records.py</a>・<a href="data/records.json">對照結果 JSON</a>。</li>
      </ul>
    </section>
  </article>
{/if}
