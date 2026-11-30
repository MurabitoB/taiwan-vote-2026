<script lang="ts">
  import SwingMap from '$lib/SwingMap.svelte'
  import MayorMiniMap from '$lib/MayorMiniMap.svelte'
  import { COUNTY_ORDER, fmt, partyColor, partyShort } from '$lib/data'
  import { freshOf, loadCompare, ranAgain, signed, swingFill, type Compare, type PersonCmp } from '$lib/compare'

  let { go }: { go: (c: string) => void } = $props()
  let c = $state.raw<Compare | null>(null)
  let err = $state('')
  loadCompare().then(x => (c = x)).catch(e => (err = String(e)))
  // 前科對照頁：有罪判決的現任議員參選人連任率
  let convInc = $state<[number, number] | null>(null)
  fetch('data/records.json').then(r => r.json()).then((rf: { people: { cat: string; kind: string; incumbent: boolean; elected: boolean }[] }) => {
    const g = rf.people.filter(p => p.cat === '有罪' && p.kind === 'council' && p.incumbent)
    convInc = [g.filter(p => p.elected).length, g.length]
  }).catch(() => {})

  const MAIN = ['中國國民黨', '民主進步黨', '台灣民眾黨', '無黨籍及未經政黨推薦']
  const group = (p: string) => (MAIN.includes(p) ? p : '其他政黨')
  const short = (p: string) => (p === '其他政黨' ? '其他' : partyShort(p))
  const color = (p: string) => (p === '其他政黨' ? 'var(--oth)' : partyColor(p))
  const rate = (a: number, b: number) => (b ? `${(a / b * 100).toFixed(1)}%` : '–')
  const byOrder = <T extends { county: string }>(xs: T[]) => [...xs].sort((a, b) => COUNTY_ORDER.indexOf(a.county) - COUNTY_ORDER.indexOf(b.county))

  const mayors = $derived(c ? byOrder(c.mayors) : [])
  const flips = $derived(mayors.filter(m => m.flip && !m.same))
  const relabel = $derived(mayors.filter(m => m.flip && m.same))
  const CN = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二']
  const count = (k: 'w22' | 'w26') => {
    const m = new Map<string, number>()
    for (const x of mayors) m.set(x[k].party, (m.get(x[k].party) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => b[1] - a[1])
  }
  const m22 = $derived(count('w22')), m26 = $derived(count('w26'))
  const nOf = (rows: [string, number][], p: string) => rows.find(r => r[0] === p)?.[1] ?? 0
  const swings = $derived(mayors.filter(m => m.swing != null).sort((a, b) => a.swing! - b.swing!))
  const maxSwing = $derived(Math.max(20, ...swings.map(m => Math.abs(m.swing!))))

  // 議員席次（主要政黨 + 其他）
  function seatsOf(county: string) {
    const m = new Map<string, [number, number]>()
    for (const [p, [a, b]] of Object.entries(c?.seats[county] ?? {})) {
      const g = group(p), o = m.get(g) ?? [0, 0]; m.set(g, [o[0] + a, o[1] + b])
    }
    return m
  }
  const nat = $derived(c ? [...seatsOf('全國').entries()].sort((a, b) => b[1][1] - a[1][1]) : [])
  const shareOf = (p: string) => {
    const vs = c?.voteShare['全國'] ?? {}
    if (p !== '其他政黨') return vs[p] ?? [0, 0]
    return Object.entries(vs).filter(([k]) => !MAIN.includes(k)).reduce((s, [, v]) => [s[0] + v[0], s[1] + v[1]], [0, 0])
  }
  const COLS = [...MAIN, '其他政黨']

  // 2022 當選人去留
  const people = $derived(c?.people ?? [])
  const ran = $derived(people.filter(p => ranAgain(p.status)))
  const won = $derived(ran.filter(p => p.status === '連任'))
  const toMayor = $derived(people.filter(p => p.status.startsWith('轉戰')))
  const fresh = $derived(c ? [...freshOf(c).values()].reduce((a, b) => a + b, 0) : 0)
  const byParty = $derived.by(() => {
    const m = new Map<string, { n: number; r: number; w: number }>()
    for (const p of people) {
      const g = group(p.p22), o = m.get(g) ?? { n: 0, r: 0, w: 0 }
      o.n++; if (ranAgain(p.status)) o.r++; if (p.status === '連任') o.w++; m.set(g, o)
    }
    return COLS.map(k => [k, m.get(k) ?? { n: 0, r: 0, w: 0 }] as const)
  })
  const freshBy = $derived.by(() => {
    const m = new Map<string, number>()
    if (c) for (const [p, n] of freshOf(c)) m.set(group(p), (m.get(group(p)) ?? 0) + n)
    return m
  })
  const seats26By = (g: string) => nat.find(r => r[0] === g)?.[1][1] ?? 0

  let fSt = $state<'落選' | '換黨' | '未參選' | '連任'>('落選')
  let fCounty = $state('')
  const switched = (p: PersonCmp) => p.p26 != null && p.p26 !== p.p22
  const list = $derived(byOrder(people.filter(p =>
    (fSt === '換黨' ? switched(p) : fSt === '未參選' ? !ranAgain(p.status) : p.status === fSt) && (!fCounty || p.county === fCounty))))

  const changed = $derived(c ? byOrder(c.districts.filter(d => d.seats22 !== d.seats26)) : [])
  const stLabel = (s: string) => s.replace('轉戰縣市長', '轉戰縣市長・')
</script>

{#if err}
  <p>資料載入失敗：{err}</p>
{:else if !c}
  <p class="text-ink-3">載入中…</p>
{:else}
  <article class="max-w-4xl">
    <p class="kicker">四年對照・2022 → 2026</p>
    <h2 class="mt-1 text-[28px] leading-tight font-black sm:text-[38px]">
      <span class="whitespace-nowrap">民進黨縣市長&nbsp;{nOf(m22, '民主進步黨')}&nbsp;席</span><span class="whitespace-nowrap">變&nbsp;{nOf(m26, '民主進步黨')}&nbsp;席，</span><span class="whitespace-nowrap">{flips.length} 縣市政黨輪替</span>
    </h2>
    <p class="mt-3 text-[17px] leading-8 text-ink-2">
      把 2022 年九合一的正式結果和這次逐一對照：22 個縣市中有 <b class="text-ink">{flips.length} 個政黨輪替</b>{#if relabel.length}（另有{relabel.map(m => m.county).join('、')}是同一人換黨籍連任）{/if}，國民黨從 {nOf(m22, '中國國民黨')} 席降為 {nOf(m26, '中國國民黨')} 席，民進黨從 {nOf(m22, '民主進步黨')} 席增為 {nOf(m26, '民主進步黨')} 席。
      議員方面，民進黨多拿 {seats26By('民主進步黨') - (nat.find(r => r[0] === '民主進步黨')?.[1][0] ?? 0)} 席、國民黨少 {(nat.find(r => r[0] === '中國國民黨')?.[1][0] ?? 0) - seats26By('中國國民黨')} 席，民眾黨從 {nat.find(r => r[0] === '台灣民眾黨')?.[1][0]} 席增加到 {seats26By('台灣民眾黨')} 席。
      2022 年當選的 {fmt(people.length)} 位議員，有 {fmt(ran.length)} 人再選議員、<b class="text-ink">{fmt(won.length)} 人連任（{rate(won.length, ran.length)}）</b>；這屆 {fmt(c.totals.seats26)} 席中有 {fresh} 席（{rate(fresh, c.totals.seats26)}）是新面孔。
    </p>

    <!-- 一、縣市長 -->
    <section class="mt-8">
      <h3 class="rule-2 pt-2 text-xl font-black">一、縣市長：{CN[flips.length] ?? flips.length}個縣市政黨輪替</h3>
      <div class="mt-3 grid grid-cols-2 gap-x-6 sm:max-w-xl">
        {#each [['2022', 'w22', m22], ['2026', 'w26', m26]] as [y, k, rows]}
          {@const rr = rows as [string, number][]}
          <figure>
            <figcaption class="border-b border-rule pb-1 text-sm font-bold">{y} 年</figcaption>
            <MayorMiniMap label="{y} 年各縣市首長政黨" party={Object.fromEntries(mayors.map(m => [m.county, m[k as 'w22' | 'w26'].party]))}
              flips={k === 'w26' ? flips.map(m => m.county) : []} />
            <ul class="num text-xs leading-6">
              {#each rr as [p, n]}<li><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(p)}"></span>{partyShort(p)} <b>{n}</b></li>{/each}
            </ul>
          </figure>
        {/each}
      </div>
      <p class="mt-1 text-xs text-ink-3">圖：顏色為當選人政黨；2026 年圖中粗框為政黨輪替的縣市。2022 年嘉義市長因候選人過世延到 12 月 18 日投票。</p>

      <div class="overflow-x-auto">
        <table class="num mt-5 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">縣市</th><th class="text-left font-medium">2022 當選</th><th class="text-left font-medium">2026 當選</th>
            <th class="text-left font-medium">變化</th><th class="text-right font-medium" title="國民黨得票率減民進黨得票率，兩屆相比的變化">藍綠差距變化</th>
          </tr></thead>
          <tbody>
            {#each mayors as m}
              <tr class="border-b border-hair">
                <td class="py-1.5 pr-2 whitespace-nowrap"><button class="underline decoration-hair underline-offset-4" onclick={() => go(m.county)}>{m.county}</button></td>
                {#each [m.w22, m.w26] as w}
                  <td class="whitespace-nowrap pr-2"><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(w.party)}"></span>{w.name}<span class="ml-1 text-xs text-ink-3"><span class="hidden sm:inline">{partyShort(w.party)}&nbsp;</span>{w.pct.toFixed(1)}%</span></td>
                {/each}
                <td class="whitespace-nowrap pr-2 text-xs">
                  {#if m.flip && !m.same}<b class="text-accent">政黨輪替</b>{:else if m.same}連任{:else}同黨換人{/if}
                  {#if m.same && m.flip}<span class="text-ink-3">（改以{partyShort(m.w26.party)}參選）</span>{:else if !m.same}<span class="hidden text-ink-3 sm:inline">・{m.inc === '任期屆滿' ? '前任任期屆滿' : m.inc === '未參選' ? '前任未參選' : `前任${m.inc}`}</span>{/if}
                </td>
                <td class="text-right">{#if m.swing != null}<span class="mr-1 inline-block h-2.5 w-5 align-middle" style="background:{swingFill(m.swing)}"></span>{signed(m.swing)}{:else}<span class="text-ink-3">–</span>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs leading-6 text-ink-3">藍綠差距＝國民黨得票率減民進黨得票率（百分點），表中為 2026 減 2022；正值是往國民黨移動，負值是往民進黨移動。兩屆只要有一屆國、民兩黨沒有都推人，或當選人是同一人換了黨籍，就不計算（標「–」）。</p>
    </section>

    <!-- 二、擺盪地圖 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">二、擺盪地圖：各鄉鎮市區往哪邊移動</h3>
      <div class="mt-3 grid gap-x-10 gap-y-6 sm:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <figure>
          <SwingMap towns={c.towns} onpick={go} />
          <div class="mt-2 flex items-center gap-2 text-xs text-ink-3">
            <span>偏民進黨</span>
            <span class="flex h-3 flex-1">
              {#each [-20, -15, -10, -5, -1, 1, 5, 10, 15, 20] as s}<span class="flex-1" style="background:{swingFill(s)}"></span>{/each}
            </span>
            <span>偏國民黨</span>
          </div>
          <div class="num flex justify-between px-12 text-[11px] text-ink-3"><span>−20</span><span>0</span><span>+20</span></div>
          <figcaption class="mt-1 text-xs leading-6 text-ink-3">圖：縣市長選舉各鄉鎮市區「藍綠差距」的變化（百分點），顏色越深移動越多，20 以上為最深。斜線為不計算的縣市。點地圖可開啟縣市頁。</figcaption>
        </figure>
        <div>
          <h4 class="rule-1 pt-1.5 text-sm font-bold">各縣市藍綠差距變化</h4>
          <div class="mt-2">
            {#each swings as m}
              <button class="grid w-full grid-cols-[3.5rem_1fr_3rem] items-center gap-2 py-0.5 text-left text-sm hover:bg-paper-2" onclick={() => go(m.county)}>
                <span>{m.county}</span>
                <span class="relative h-3">
                  <span class="absolute inset-y-[-2px] left-1/2 w-px bg-rule"></span>
                  <span class="absolute inset-y-0" style="background:{swingFill(m.swing!)};{m.swing! < 0 ? `right:50%;width:${-m.swing! / maxSwing * 50}%` : `left:50%;width:${m.swing! / maxSwing * 50}%`}"></span>
                </span>
                <span class="num text-right text-xs">{signed(m.swing!)}</span>
              </button>
            {/each}
          </div>
          <p class="mt-2 text-xs leading-6 text-ink-3">
            多數縣市往民進黨移動。縣市長選舉很受候選人影響（例如現任者卸任、換人參選），擺盪不完全代表政黨支持度變化。
            未列入：{mayors.filter(m => m.swing == null).map(m => m.county).join('、')}。
          </p>
        </div>
      </div>
    </section>

    <!-- 三、議員席次 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">三、議員席次：民進黨、民眾黨增加</h3>
      <div class="overflow-x-auto">
        <table class="num mt-3 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">政黨</th><th class="text-right font-medium">2022</th><th class="text-right font-medium">2026</th><th class="text-right font-medium">增減</th>
            <th class="text-right font-medium">得票率 2022</th><th class="text-right font-medium">2026</th>
          </tr></thead>
          <tbody>
            {#each nat as [p, [a, b]]}
              {@const s = shareOf(p)}
              <tr class="border-b border-hair">
                <td class="py-1.5"><span class="mr-1.5 inline-block size-2.5 align-middle" style="background:{color(p)}"></span>{short(p)}</td>
                <td class="text-right">{a}</td><td class="text-right font-bold">{b}</td><td class="text-right">{signed(b - a, 0)}</td>
                <td class="text-right text-ink-2">{s[0].toFixed(1)}%</td><td class="text-right">{s[1].toFixed(1)}%</td>
              </tr>
            {/each}
            <tr class="text-ink-3"><td class="py-1.5">合計</td><td class="text-right">{c.totals.seats22}</td><td class="text-right">{c.totals.seats26}</td><td class="text-right">{signed(c.totals.seats26 - c.totals.seats22, 0)}</td><td></td><td></td></tr>
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs leading-6 text-ink-3">含區域與原住民議員。總席次增加 {c.totals.seats26 - c.totals.seats22} 席，是因為部分縣市人口變動調整應選名額。得票率為各黨候選人得票加總占全部有效票的比例。「其他」含時代力量、台聯黨、親民黨、無黨團結聯盟等。</p>

      <h4 class="mt-6 font-bold">各縣市席次增減</h4>
      <div class="overflow-x-auto">
        <table class="num mt-2 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">縣市</th>
            {#each COLS as p}<th class="text-right font-medium whitespace-nowrap"><span class="mr-1 inline-block size-2 align-middle" style="background:{color(p)}"></span>{short(p)}</th>{/each}
            <th class="text-right font-medium">總席次</th>
          </tr></thead>
          <tbody>
            {#each COUNTY_ORDER as cn}
              {@const s = seatsOf(cn)}
              {@const tot = [...s.values()].reduce((x, v) => [x[0] + v[0], x[1] + v[1]], [0, 0])}
              <tr class="border-b border-hair">
                <td class="py-1.5"><button class="underline decoration-hair underline-offset-4" onclick={() => go(cn)}>{cn}</button></td>
                {#each COLS as p}
                  {@const v = s.get(p) ?? [0, 0]}
                  <td class="pl-2 text-right whitespace-nowrap">{#if v[0] || v[1]}{v[1]}<span class="block text-[11px] leading-4 sm:ml-1 sm:inline-block sm:w-7 sm:text-xs {v[1] - v[0] ? 'text-ink-2' : 'text-ink-3'}">{v[1] - v[0] ? signed(v[1] - v[0], 0) : '±0'}</span>{:else}<span class="text-ink-3">–</span><span class="hidden sm:ml-1 sm:inline-block sm:w-7"></span>{/if}</td>
                {/each}
                <td class="pl-2 text-right text-ink-2 whitespace-nowrap">{tot[0]}→{tot[1]}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs text-ink-3">表中為 2026 席次，小字為比 2022 增減。</p>
    </section>

    <!-- 四、現任去留 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">四、2022 年當選的議員，這次怎麼了</h3>
      <div class="mt-3 grid grid-cols-2 border-y border-rule text-center sm:grid-cols-4">
        {#each [['2022 當選', fmt(people.length), '位議員'], ['再選議員', fmt(ran.length), `另有 ${toMayor.length} 人改選縣市長`], ['連任', rate(won.length, ran.length), `${won.length} / ${ran.length} 人`], ['2026 新面孔', rate(fresh, c.totals.seats26), `${fresh} / ${c.totals.seats26} 席`]] as [t, v, s], i}
          <div class="border-hair py-3 {i % 2 === 0 ? 'border-r' : ''} {i < 2 ? 'border-b sm:border-b-0' : ''} {i === 1 ? 'sm:border-r' : ''}">
            <div class="text-xs text-ink-3">{t}</div>
            <div class="num text-[28px] font-black leading-tight">{v}</div>
            <div class="num text-xs text-ink-3">{s}</div>
          </div>
        {/each}
      </div>

      <div class="overflow-x-auto">
        <table class="num mt-5 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">2022 政黨</th><th class="text-right font-medium">2022 當選</th><th class="text-right font-medium">再選議員</th>
            <th class="text-right font-medium">連任</th><th class="text-right font-medium">連任率</th><th class="text-right font-medium">2026 新面孔</th>
          </tr></thead>
          <tbody>
            {#each byParty as [p, o]}
              <tr class="border-b border-hair">
                <td class="py-1.5"><span class="mr-1.5 inline-block size-2.5 align-middle" style="background:{color(p)}"></span>{short(p)}</td>
                <td class="text-right">{o.n}</td><td class="text-right">{o.r}</td><td class="text-right">{o.w}</td>
                <td class="text-right font-bold">{rate(o.w, o.r)}</td>
                <td class="text-right">{freshBy.get(p) ?? 0}<span class="ml-1 text-xs text-ink-3">/ {seats26By(p)}</span></td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs leading-6 text-ink-3">
        政黨以 2022 年當選時為準；連任率＝再選議員且當選的比例，換黨參選也算。「新面孔」是 2026 當選人中不是 2022 年該縣市議員當選人的人數（可能曾在更早之前當過議員），分母為該黨 2026 當選席次。
        {#if convInc}對照「<a href="#/前科對照">前科對照</a>」頁：有罪判決的現任議員參選人連任率是 {rate(...convInc)}（{convInc[0]} / {convInc[1]}），{convInc[0] / convInc[1] < won.length / ran.length ? '低於' : '高於'}全體的 {rate(won.length, ran.length)}。兩邊「現任」的定義略有不同（前科對照依原網站標示）。{/if}
      </p>

      <h4 class="mt-6 font-bold" id="plist">名單</h4>
      <div class="mt-2 flex flex-wrap items-center gap-1 text-sm">
        {#each [['落選', '落選'], ['換黨', '換黨參選'], ['未參選', '沒再選議員'], ['連任', '連任']] as [k, n]}
          <button onclick={() => (fSt = k as typeof fSt)} class="min-h-9 border px-3 {fSt === k ? 'border-rule bg-ink text-paper' : 'border-hair text-ink-2 hover:border-rule'}">{n}</button>
        {/each}
        <select class="ml-1 min-h-9 border border-hair bg-paper px-2 text-ink" bind:value={fCounty}>
          <option value="">全部縣市</option>
          {#each COUNTY_ORDER as cn}<option value={cn}>{cn}</option>{/each}
        </select>
        <span class="num ml-auto text-xs text-ink-3">{list.length} 人</span>
      </div>
      <div class="overflow-x-auto">
        <table class="num mt-2 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">姓名</th><th class="text-left font-medium">2022</th><th class="text-left font-medium">2026</th><th class="text-right font-medium">得票 2022→2026</th>
          </tr></thead>
          <tbody>
            {#each list as p (p.county + p.name + p.d22)}
              <tr class="border-b border-hair align-top">
                <td class="py-1.5 pr-2"><b>{p.name}</b><div class="text-xs text-ink-3">{p.county}</div></td>
                <td class="pr-2 whitespace-nowrap"><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(p.p22)}"></span>{partyShort(p.p22)}<div class="text-xs text-ink-3">{p.d22.replace('選舉區', '選區').replace(/第0/, '第')}</div></td>
                <td class="pr-2">
                  {#if p.p26}<span class="mr-1 whitespace-nowrap"><span class="mr-1 inline-block size-2.5 align-middle" style="background:{partyColor(p.p26)}"></span>{partyShort(p.p26)}</span>
                    <span class="whitespace-nowrap text-xs {p.status === '連任' || p.status.endsWith('當選') ? 'font-bold text-accent' : 'text-ink-3'}">{stLabel(p.status)}</span>
                    <div class="text-xs text-ink-3">{p.d26}</div>
                  {:else}<span class="text-ink-3">未參選</span>{/if}
                </td>
                <td class="text-right whitespace-nowrap">{fmt(p.votes22)}{#if p.votes26 != null}<span class="text-ink-3"> → </span>{fmt(p.votes26)}{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs leading-6 text-ink-3">「沒再選議員」包括退休、轉戰縣市長、任內出缺（當選立委、辭職、過世、解職）等，這裡無法區分。</p>
    </section>

    <!-- 五、選區變動 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">五、選區與名額變動</h3>
      <p class="mt-2 text-sm leading-7 text-ink-2">
        {fmt(c.districts.length)} 個選區中，{c.districts.filter(d => d.id22).length} 個的範圍和 2022 年相同，其中 {c.districts.filter(d => d.id22 && d.seats22 !== d.seats26).length} 個應選名額有增減；
        另有 {c.districts.filter(d => !d.id22).length} 個找不到範圍相同的 2022 年選區（新設的原住民選區，或新竹縣竹北市拆成兩區）。
      </p>
      <div class="overflow-x-auto">
        <table class="num mt-3 w-full border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">縣市</th><th class="text-left font-medium">2026 選區</th><th class="text-right font-medium">名額 2022→2026</th><th class="text-left font-medium pl-3">說明</th></tr></thead>
          <tbody>
            {#each changed as d}
              <tr class="border-b border-hair">
                <td class="py-1.5">{d.county}</td><td>{d.label}</td>
                <td class="text-right whitespace-nowrap">{d.seats22 ?? '–'} → {d.seats26}</td>
                <td class="pl-3 text-xs text-ink-3">{d.id22 ? (d.seats26 > d.seats22! ? '增加名額' : '減少名額') : '無範圍相同的 2022 年選區'}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </section>

    <section class="mt-10 border-t border-rule pt-3 text-xs leading-6 text-ink-3">
      <h3 class="font-bold text-ink-2">資料與限制</h3>
      <ul class="mt-1 list-disc space-y-1 pl-5">
        <li>2022 年資料取自<a href="https://db.cec.gov.tw/" target="_blank" rel="noopener">中選會選舉資料庫</a>的正式結果；2026 年為中選會開票網站的最終數字。</li>
        <li>人名比對：以姓名（去除空白與符號，台／臺視為相同）在同一縣市內比對；不同縣市的同名者視為不同人。同名同姓或改名的情況可能誤判。</li>
        <li>「2022 年當選人」不等於投票前一刻的現任議員：任內出缺、補選當選的人沒有區分。</li>
        <li>2026 年投票率中選會尚未公布到選舉資料庫，所以這頁沒有比較投票率。</li>
        <li>擺盪只比較國民黨與民進黨候選人的得票率，第三勢力或無黨籍的得票變化不在其中。</li>
      </ul>
      <p class="mt-2">下載：<a href="data/compare.json">對照資料 JSON</a>・<a href="data/y2022.json">2022 結果 JSON</a></p>
    </section>
  </article>
{/if}
