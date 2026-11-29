<script lang="ts">
  import ProgressChart from '$lib/ProgressChart.svelte'
  import StopChart from '$lib/StopChart.svelte'
  import { COUNTY_ORDER, SIX, SRC_COLOR, fmt, nightMin, loadReport, type Report } from '$lib/data'

  let { go }: { go: (c: string) => void } = $props()
  let r = $state<Report | null>(null)
  loadReport().then(x => (r = x))
  type XC = {
    source: string; repo: string
    channels: { id: string; name: string; kind: 'screen' | 'api'; counties: number; d50: number | null; n50: number; d90: number | null; n90: number; last: string }[]
    early: Record<string, { cec: Record<string, number>; ch: Record<string, Record<string, number>> }>
    method: { theirs: string; ours: string; points: number; samePct: number; medDiffPct: number | null; medLagMin: number | null }[]
    names: Record<string, string>
  }
  let xc = $state<XC | null>(null)
  fetch('data/crosscheck.json').then(x => x.json()).then(x => (xc = x)).catch(() => {})
  const EARLY = [['30', '16:30'], ['60', '17:00'], ['90', '17:30'], ['109', '17:49']]

  const SRCS = ['中選會', 'TVBS', '三立', '東森', '華視']
  const TV = SRCS.slice(1)
  const median = (a: number[]) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2 }
  const counties = $derived(r ? COUNTY_ORDER.filter(c => r!.counties[c]) : [])

  /** median minutes (source − CEC) to reach a milestone, over counties where both are known */
  function lag(key: 'reach50' | 'reach90' | 'reach99', s: string) {
    if (!r) return { med: null as number | null, n: 0, early: 0 }
    const ds: number[] = []
    for (const c of counties) {
      const a = r.counties[c].src[s]?.[key], b = r.counties[c].src['中選會']?.[key]
      if (!a || !b || a.startsWith('<') || b.startsWith('<')) continue
      ds.push(nightMin(a)! - nightMin(b)!)
    }
    return { med: median(ds), n: ds.length, early: ds.filter(d => d < 0).length }
  }
  const lagTxt = (m: number | null) => m === null ? '–' : m === 0 ? '同時' : m < 0 ? `早 ${-m} 分` : `晚 ${m} 分`

  const bigRegs = $derived(r ? counties.flatMap(c => TV.map(s => ({ c, s, x: r!.counties[c].src[s]?.maxReg }))).filter(o => o.x).sort((a, b) => a.x!.d - b.x!.d).slice(0, 8) : [])
  const flipRows = $derived(r ? counties.flatMap(c => SRCS.map(s => ({ c, s, st: r!.counties[c].src[s], co: r!.counties[c] }))).filter(o => o.st && o.st.flips > 0) : [])
  const pairAvg = (a: string, b: string) => {
    if (!r) return null
    const v = counties.map(c => r!.counties[c].same[`${a}|${b}`] ?? r!.counties[c].same[`${b}|${a}`]).filter(x => x !== undefined)
    return v.length ? v.reduce((x, y) => x + y, 0) / v.length : null
  }
  const stopMed = (s: string) => median(counties.map(c => nightMin(r!.counties[c].src[s]?.last ?? null)).filter((x): x is number => x !== null))
  const hhmm = (m: number | null) => { if (m === null) return '–'; const t = Math.round(m) + 12 * 60; return `${String(Math.floor(t / 60) % 24).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}` }
  const yl = $derived(r?.counties['雲林縣'])
</script>

{#if !r}
  <p class="text-ink-3">載入中…</p>
{:else}
  {@const A = r.agg}
  <article class="mx-auto max-w-[920px]">
    <div class="kicker">事後分析・媒體開票</div>
    <h2 class="mt-1 text-[28px] leading-tight font-black sm:text-[40px]">電視台搶在前頭，後半夜由中選會追上</h2>
    <p class="mt-3 text-[17px] leading-8 text-ink-2">
      比對開票夜 {r.start} 到 {r.end} 間、22 縣市長選舉的每一次數字變動：電視台在開票前段遠遠領先中選會，但進入後半段後，中選會的進度反而追平甚至超前；
      各台合計出現 <b class="num text-ink">{A.TVBS.regs + A['三立'].regs + A['東森'].regs + A['華視'].regs}</b> 次票數倒退，
      東森、華視約在晚間八點後就停止更新，最後停在中選會最終票數的八成左右。
    </p>

    <!-- 圖例 -->
    <ul class="mt-5 flex flex-wrap gap-x-5 gap-y-1 border-y border-hair py-2 text-sm">
      {#each SRCS as s}<li class="flex items-center gap-1.5"><span class="inline-block h-[3px] w-5" style="background:{SRC_COLOR[s]}"></span>{s}</li>{/each}
    </ul>

    <!-- 一、速度 -->
    <section class="mt-8">
      <h3 class="rule-2 pt-2 text-xl font-black">一、速度：前段電視台快，後段中選會快</h3>
      <p class="mt-2 leading-8 text-ink-2">
        以「主要兩位候選人目前票數 ÷ 中選會最終票數」作為開出比例。開票初期電視台大幅領先：開出一半時，三立的中位數比中選會<b class="text-ink">{lagTxt(lag('reach50', '三立').med)}</b>、東森<b class="text-ink">{lagTxt(lag('reach50', '東森').med)}</b>。
        但到了開出九成，TVBS 反而比中選會<b class="text-ink">{lagTxt(lag('reach90', 'TVBS').med)}</b>、三立<b class="text-ink">{lagTxt(lag('reach90', '三立').med)}</b>。
      </p>
      <div class="mt-4 grid grid-cols-2 gap-x-4 gap-y-6 sm:gap-x-6 lg:grid-cols-3">
        {#each SIX as c}<ProgressChart co={r.counties[c]} title={c} sources={SRCS} />{/each}
      </div>
      <p class="mt-2 text-xs text-ink-3">圖：開出比例隨時間變化（每 5 分鐘取樣）。線條超過 100% 表示該台數字一度高於中選會最終結果。</p>

      <div class="overflow-x-auto"><table class="num mt-5 w-full min-w-[520px] border-collapse text-sm">
        <caption class="mb-1 text-left text-sm font-bold">與中選會相比，達到各階段的時間（22 縣市中位數）</caption>
        <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">來源</th><th class="text-right font-medium">開出 50%</th><th class="text-right font-medium">開出 90%</th><th class="text-right font-medium">開出 99%</th></tr></thead>
        <tbody>
          {#each TV as s}
            <tr class="border-b border-hair">
              <td class="py-1.5"><span class="mr-1.5 inline-block h-[3px] w-4 align-middle" style="background:{SRC_COLOR[s]}"></span>{s}</td>
              {#each ['reach50', 'reach90', 'reach99'] as const as k}
                {@const g = lag(k, s)}
                <td class="text-right">{g.n >= 3 ? lagTxt(g.med) : '–'}<span class="ml-1 text-[11px] text-ink-3">{g.n >= 3 ? `（${g.n} 縣市）` : g.n ? `僅 ${g.n} 縣市達到` : '未達到'}</span></td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table></div>
      <p class="mt-1 text-xs text-ink-3">紀錄從 {r.start} 開始，在那之前已經達到的縣市不列入計算；少於 3 個縣市的不計中位數。東森、華視多數縣市在開出九成前就停止更新。</p>
    </section>

    <!-- 二、準確度 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">二、準確度：倒退、超報與最終誤差</h3>
      <div class="overflow-x-auto"><table class="num mt-3 w-full min-w-[600px] border-collapse text-sm">
        <thead><tr class="border-b border-rule text-xs text-ink-3">
          <th class="py-1 text-left font-medium">來源</th><th class="text-right font-medium">票數倒退</th><th class="text-right font-medium">倒退票數合計</th>
          <th class="text-right font-medium">超過最終票數</th><th class="text-right font-medium">最終與中選會一致</th><th class="text-right font-medium">最終誤差中位數</th>
        </tr></thead>
        <tbody>
          {#each SRCS as s}
            {@const a = A[s]}
            <tr class="border-b border-hair">
              <td class="py-1.5"><span class="mr-1.5 inline-block h-[3px] w-4 align-middle" style="background:{SRC_COLOR[s]}"></span>{s}</td>
              <td class="text-right">{a.regs} 次</td>
              <td class="text-right">{fmt(a.regVotes)}</td>
              <td class="text-right {a.over ? 'text-accent font-bold' : ''}">{a.over} 縣市</td>
              <td class="text-right">{a.exact} / {a.counties}</td>
              <td class="text-right">{a.medianDevPct === null ? '–' : `${a.medianDevPct > 0 ? '+' : ''}${a.medianDevPct.toFixed(1)}%`}</td>
            </tr>
          {/each}
        </tbody>
      </table></div>
      <p class="mt-1 text-xs text-ink-3">「票數倒退」以每一筆快照計算，同一筆中多位候選人同時倒退只算一次。中選會的倒退幾乎都是某個投票所被抽回重新核對。最終誤差為各台最後一筆數字與中選會最終票數的差距。</p>

      <h4 class="mt-6 font-bold">幅度最大的倒退</h4>
      <ol class="mt-1 text-sm">
        {#each bigRegs as o}
          <li class="flex flex-wrap items-baseline gap-x-2 border-b border-hair py-1.5">
            <span class="num w-12 text-ink-3">{o.x!.t}</span>
            <span class="inline-block h-[3px] w-4 self-center" style="background:{SRC_COLOR[o.s]}"></span>
            <span class="w-10">{o.s}</span>
            <button class="underline decoration-hair underline-offset-4" onclick={() => go(o.c)}>{o.c}</button>
            <span>{o.x!.name}</span>
            <span class="num ml-auto">{fmt(o.x!.from)} → {fmt(o.x!.to)} <b class="text-accent">（{fmt(o.x!.d)}）</b></span>
          </li>
        {/each}
      </ol>
      <p class="mt-2 text-sm leading-7 text-ink-2">
        唯一一次「超報」：三立 20:07 報宜蘭縣林國漳 198,451 票，比中選會最終的 131,828 票多出約五成；7 分鐘後改成 98,451，剛好少 10 萬，很像是輸入時多打了一位數。
      </p>
    </section>

    <!-- 三、勝負判斷 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">三、勝負判斷：誰一度報錯領先者</h3>
      <p class="mt-2 leading-8 text-ink-2">
        多數縣市各來源從頭到尾領先者都正確。最戲劇性的是雲林縣：劉建國最後只贏 173 票，中選會的領先者來回換了 <b class="num text-ink">{yl?.src['中選會']?.flips ?? '–'}</b> 次，直到 <b class="num text-ink">{yl?.src['中選會']?.lockedAt}</b> 才確定；TVBS 與三立則在 <b class="num text-ink">{yl?.src.TVBS?.lockedAt}</b> 就已經是最終領先者。
      </p>
      <div class="overflow-x-auto">
        <table class="num mt-3 w-full min-w-[520px] border-collapse text-sm">
          <thead><tr class="border-b border-rule text-xs text-ink-3">
            <th class="py-1 text-left font-medium">縣市</th><th class="text-left font-medium">來源</th><th class="text-right font-medium">領先者變換</th>
            <th class="text-right font-medium">最後一次報錯</th><th class="text-right font-medium">確定領先</th>
          </tr></thead>
          <tbody>
            {#each flipRows as o}
              <tr class="border-b border-hair">
                <td class="py-1.5"><button class="underline decoration-hair underline-offset-4" onclick={() => go(o.c)}>{o.c}</button></td>
                <td><span class="mr-1.5 inline-block h-[3px] w-4 align-middle" style="background:{SRC_COLOR[o.s]}"></span>{o.s}</td>
                <td class="text-right">{o.st.flips} 次</td>
                <td class="text-right">{o.st.wrongTo ?? '–'}</td>
                <td class="text-right">{o.st.lockedAt ?? '–'}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <p class="mt-1 text-xs text-ink-3">只比較最終前兩名誰領先。開票初期的報錯多半是因為最早開出的投票所集中在特定地區。</p>
    </section>

    <!-- 四、一致性 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">四、一致性：各台數字有多常一模一樣</h3>
      <p class="mt-2 leading-8 text-ink-2">
        各台照理是各自計票，但 TVBS 與三立有 <b class="num text-ink">{pairAvg('TVBS', '三立')?.toFixed(0)}%</b> 的時間兩位主要候選人票數完全相同，三立與中選會也有 <b class="num text-ink">{pairAvg('三立', '中選會')?.toFixed(0)}%</b>，而且大多出現在開票後半段。這可能代表後段改用中選會或共同的資料來源，但光從這些數字無法確定。
      </p>
      <div class="overflow-x-auto">
        <table class="num mt-3 border-collapse text-sm">
          <caption class="mb-1 text-left text-xs text-ink-3">每分鐘比對一次，兩來源主要兩位候選人票數完全相同的時間比例（22 縣市平均）</caption>
          <thead><tr><th></th>{#each SRCS as s}<th class="px-2 py-1 text-xs font-medium text-ink-3">{s}</th>{/each}</tr></thead>
          <tbody>
            {#each SRCS as a, i}
              <tr>
                <th class="pr-2 text-left text-xs font-medium text-ink-3">{a}</th>
                {#each SRCS as b, j}
                  {@const v = i === j ? null : pairAvg(a, b)}
                  <td class="h-9 w-16 border border-paper text-center text-xs"
                    style={v === null ? 'background:var(--paper-2)' : `background:color-mix(in oklab, var(--accent) ${Math.min(100, v * 2)}%, var(--paper))`}>
                    <span class={v !== null && v > 25 ? 'font-bold' : ''}>{v === null ? '' : v.toFixed(0) + '%'}</span>
                  </td>
                {/each}
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </section>

    <!-- 五、停更 -->
    <section class="mt-10">
      <h3 class="rule-2 pt-2 text-xl font-black">五、停更：誰先收工</h3>
      <p class="mt-2 leading-8 text-ink-2">
        各來源最後一次更新時間的中位數：TVBS <b class="num text-ink">{hhmm(stopMed('TVBS'))}</b>、三立 <b class="num text-ink">{hhmm(stopMed('三立'))}</b>、東森 <b class="num text-ink">{hhmm(stopMed('東森'))}</b>、華視 <b class="num text-ink">{hhmm(stopMed('華視'))}</b>。
        東森、華視在大部分縣市還沒開完時就停止更新，因此最終誤差偏大；TVBS、三立則多半更新到中選會開完前後。
      </p>
      <div class="mt-3"><StopChart report={r} counties={counties} sources={SRCS} /></div>
      <p class="mt-1 text-xs text-ink-3">圖：圓點為各台在該縣市最後一次數字變動的時間，黑色直線為中選會全部投票所開完的時間。</p>
    </section>


    <!-- 六、交叉比對 -->
    {#if xc}
      {@const scr = xc.channels.filter(c => c.kind === 'screen' && c.n50 >= 5).sort((a, b) => (a.d50 ?? 0) - (b.d50 ?? 0))}
      {@const api = xc.channels.filter(c => c.kind === 'api')}
      {@const tp = xc.early['臺北市']}
      <section class="mt-10">
        <h3 class="rule-2 pt-2 text-xl font-black">六、交叉比對：各家電視台的開票畫面</h3>
        <p class="mt-2 leading-8 text-ink-2">
          <a href={xc.source} target="_blank" rel="noopener">開票畫面觀測站</a>（tally.observe.tw）在開票夜同時錄下 12 路電視直播，用 AI 每 5 秒讀一次畫面上的票數，從 16:00 開始記錄。
          這批資料補上了我們沒有的兩段：<b class="text-ink">17:49 以前的開票前段</b>，以及<b class="text-ink">民視、中天、台視、中視、公視等我們沒抓到的台</b>。
        </p>

        <h4 class="mt-6 font-bold">開票前段：中選會還沒有數字時，電視台已經報到四成</h4>
        <p class="mt-1 text-sm leading-7 text-ink-2">以臺北市為例，各來源「主要兩位候選人票數 ÷ 中選會最終票數」：</p>
        <div class="overflow-x-auto">
          <table class="num mt-2 w-full min-w-[480px] border-collapse text-sm">
            <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">來源</th>{#each EARLY as [, t]}<th class="text-right font-medium">{t}</th>{/each}</tr></thead>
            <tbody>
              <tr class="border-b border-hair font-bold"><td class="py-1.5">中選會</td>{#each EARLY as [k]}<td class="text-right">{tp.cec[k].toFixed(1)}%</td>{/each}</tr>
              {#each Object.entries(tp.ch).filter(([id]) => id !== 'setn').sort((a, b) => b[1]['60'] - a[1]['60']) as [id, v]}
                <tr class="border-b border-hair"><td class="py-1.5">{xc.names[id]}</td>
                  {#each EARLY as [k]}<td class="text-right" style="background:color-mix(in oklab, var(--accent) {Math.min(60, v[k])}%, transparent)">{v[k].toFixed(1)}%</td>{/each}
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
        <p class="mt-1 text-xs text-ink-3">公視、客家、原視在中選會有數字前都是 0，之後的進度也幾乎與中選會同步，看起來這三台播出的是中選會的數字。</p>

        <h4 class="mt-6 font-bold">各台達到開出 50%、90% 的時間（與中選會相比，22 縣市中位數）</h4>
        <div class="overflow-x-auto">
          <table class="num mt-2 w-full min-w-[480px] border-collapse text-sm">
            <thead><tr class="border-b border-rule text-xs text-ink-3"><th class="py-1 text-left font-medium">來源</th><th class="text-right font-medium">開出 50%</th><th class="text-right font-medium">開出 90%</th></tr></thead>
            <tbody>
              {#each scr as c}
                <tr class="border-b border-hair">
                  <td class="py-1.5">{c.name}<span class="ml-1 text-[11px] text-ink-3">畫面</span></td>
                  <td class="text-right">{lagTxt(c.d50)}</td>
                  <td class="text-right">{c.n90 >= 3 ? lagTxt(c.d90) : '–'}<span class="ml-1 text-[11px] text-ink-3">（{c.n90} 縣市）</span></td>
                </tr>
              {/each}
              {#each api as c}
                <tr class="border-b border-hair text-ink-2">
                  <td class="py-1.5">{c.name}<span class="ml-1 text-[11px] text-ink-3">API</span></td>
                  <td class="text-right">{lagTxt(c.d50)}</td>
                  <td class="text-right">{c.n90 >= 3 ? lagTxt(c.d90) : '–'}<span class="ml-1 text-[11px] text-ink-3">（{c.n90} 縣市）</span></td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
        <p class="mt-1 text-xs text-ink-3">觀測站的畫面擷取到 20:56 為止，之後還沒到 90% 的縣市不列入，所以 90% 欄的縣市數較少。數字以觀測站的中選會紀錄為準。</p>

        <h4 class="mt-6 font-bold">兩套紀錄互相驗證</h4>
        <p class="mt-1 text-sm leading-7 text-ink-2">
          同一個來源、同一分鐘，比較觀測站與本站的數字。東森、華視兩邊都是抓聯合新聞網的 API，結果幾乎完全一致，代表兩套抓取程式都沒有漏抓或抓錯。
          電視畫面和新聞網站 API 的數字則只有約一半時間相同；畫面通常比網站<b class="text-ink">早 1 到 4 分鐘</b>出現同樣的數字。
        </p>
        <div class="overflow-x-auto">
          <table class="num mt-2 w-full min-w-[560px] border-collapse text-sm">
            <thead><tr class="border-b border-rule text-xs text-ink-3">
              <th class="py-1 text-left font-medium">觀測站</th><th class="text-left font-medium">本站</th><th class="text-right font-medium">比對點</th>
              <th class="text-right font-medium">完全相同</th><th class="text-right font-medium">畫面領先網站</th>
            </tr></thead>
            <tbody>
              {#each xc.method as m}
                <tr class="border-b border-hair">
                  <td class="py-1.5">{m.theirs}</td><td>{m.ours}（{m.ours === '東森' || m.ours === '華視' ? '聯合新聞網' : '自由時報'}）</td>
                  <td class="text-right">{fmt(m.points)}</td><td class="text-right">{m.samePct.toFixed(1)}%</td>
                  <td class="text-right">{m.medLagMin === null ? '–' : m.medLagMin < 0 ? `${(-m.medLagMin).toFixed(1)} 分` : `落後 ${m.medLagMin.toFixed(1)} 分`}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
        <p class="mt-1 text-xs text-ink-3">「畫面領先網站」：本站每筆數字，在觀測站的紀錄裡最早出現的時間差（中位數）。本站每 30 秒抓一次，本身就有最多半分鐘的誤差。</p>
        <p class="mt-3 text-xs leading-6 text-ink-3">
          限制：觀測站公開的時間軸已清洗為每台每分鐘一筆，並<b>刪除了比前一筆少的票數</b>，因此第二節的「倒退」無法用這份資料重現；畫面數字為 AI 辨識，未經人工逐筆複核。
          本站只發布由觀測站資料計算出的統計，不轉載其原始資料。資料來源：<a href={xc.source} target="_blank" rel="noopener">開票畫面觀測站</a>（<a href={xc.repo} target="_blank" rel="noopener">GitHub</a>，MIT 授權）。
        </p>
      </section>
    {/if}

    <!-- 方法 -->
    <section class="rule-1 mt-10 pt-2 text-xs leading-6 text-ink-3">
      <h3 class="text-sm font-bold text-ink-2">資料與限制</h3>
      <ul class="mt-1 list-disc pl-5">
        <li>中選會每分鐘抓取；TVBS、三立經自由時報，東森、華視經聯合新聞網，每 30 秒抓取。看到的延遲或停更也可能來自轉載的網站，不一定是電視台本身。</li>
        <li>紀錄從 {r.start} 開始，最前面一個多小時沒有資料。電視台只有縣市長的數字。</li>
        <li>開出比例只計算最終前兩名，因為電視台通常不計小黨候選人。</li>
        <li>第六節使用開票畫面觀測站的公開資料，計算程式為 <a href="https://github.com/MurabitoB/taiwan-vote-2026/blob/main/scripts/crosscheck.py">scripts/crosscheck.py</a>。</li>
        <li>原始資料：<a href="data/report.json">分析結果 JSON</a>・<a href="data/crosscheck.json">交叉比對 JSON</a>・<a href="data/history-mayor.csv">縣市長開票過程 CSV</a>。計算程式：<a href="https://github.com/MurabitoB/taiwan-vote-2026/blob/main/scripts/analyze.py">scripts/analyze.py</a>。</li>
      </ul>
    </section>
  </article>
{/if}
