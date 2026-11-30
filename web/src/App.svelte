<script lang="ts">
  import Home from './pages/Home.svelte'
  import County from './pages/County.svelte'
  import Report from './pages/Report.svelte'
  import Records from './pages/Records.svelte'
  import Compare from './pages/Compare.svelte'
  import { COUNTY_ORDER, loadResults, type Results } from '$lib/data'

  let data = $state<Results | null>(null)
  let err = $state('')
  loadResults().then(d => (data = d)).catch(e => (err = String(e)))

  const parse = () => decodeURIComponent(location.hash.replace(/^#\/?/, ''))
  let route = $state(parse())
  $effect(() => {
    const on = () => { route = parse(); window.scrollTo({ top: 0 }) }
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  })
  const go = (c: string) => (location.hash = c ? `#/${encodeURIComponent(c)}` : '')
  $effect(() => { document.title = route ? `${route}｜2026 地方選舉開票紀錄` : '2026 地方選舉開票紀錄' })

  // 主題：跟隨系統，可手動切換（存在 localStorage，失敗就忽略）
  let theme = $state<string>((() => { try { return localStorage.getItem('theme') ?? '' } catch { return '' } })())
  $effect(() => {
    if (theme) document.documentElement.dataset.theme = theme
    else delete document.documentElement.dataset.theme
    try { theme ? localStorage.setItem('theme', theme) : localStorage.removeItem('theme') } catch {}
  })
  const dark = () => theme === 'dark' || (!theme && matchMedia('(prefers-color-scheme: dark)').matches)
</script>

<div class="mx-auto max-w-[1180px] px-4 sm:px-6">
  <!-- 報頭 -->
  <header class="pt-5">
    <div class="flex items-center justify-between text-xs text-ink-3">
      <span>中華民國一一五年十一月二十八日（星期六）投票</span>
      <button class="underline decoration-hair underline-offset-4 hover:text-ink" onclick={() => (theme = dark() ? 'light' : 'dark')}>
        {dark() ? '日間版面' : '夜間版面'}
      </button>
    </div>
    <div class="rule-1 mt-2"></div>
    <a href="#/" class="block py-3 text-center no-underline sm:py-4">
      <h1 class="text-[34px] leading-none font-black tracking-[.12em] sm:text-[56px]">地方選舉開票紀錄</h1>
      <p class="mt-2 text-xs tracking-[.3em] text-ink-3 sm:text-sm">二〇二六・九合一・縣市長暨縣市議員</p>
    </a>
    <div class="rule-2"></div>
    <nav class="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-rule py-1.5 text-sm" aria-label="縣市">
      <a href="#/" class="no-underline {route ? 'text-ink-2' : 'font-bold'}">總覽</a>
      <a href="#/媒體分析" class="no-underline {route === '媒體分析' ? 'font-bold' : 'text-ink-2'}">媒體開票分析</a>
      <a href="#/四年對照" class="no-underline {route === '四年對照' ? 'font-bold' : 'text-ink-2'}">四年對照</a>
      <a href="#/前科對照" class="no-underline {route === '前科對照' ? 'font-bold' : 'text-ink-2'}">前科對照</a>
      <label class="flex items-center gap-2">
        <span class="text-ink-3">縣市</span>
        <select class="border border-hair bg-paper px-2 py-0.5 text-ink" value={COUNTY_ORDER.includes(route) ? route : ''}
          onchange={(e) => go((e.currentTarget as HTMLSelectElement).value)}>
          <option value="">— 選擇縣市 —</option>
          {#each COUNTY_ORDER as c}<option value={c}>{c}</option>{/each}
        </select>
      </label>
      {#if data}
        <span class="num ml-auto text-xs text-ink-3">開票完成 {data.countEnd.slice(5, 16).replace('-', '/')}・中選會資料時間 {data.cecFinal}</span>
      {/if}
    </nav>
  </header>

  <main class="py-6">
    {#if err}
      <p>資料載入失敗：{err}</p>
    {:else if !data}
      <p class="text-ink-3">載入中…</p>
    {:else if route === '媒體分析'}
      <Report {go} />
    {:else if route === '四年對照'}
      <Compare {go} />
    {:else if route === '前科對照'}
      <Records {data} {go} />
    {:else if route}
      <County {data} county={route} />
    {:else}
      <Home {data} {go} />
    {/if}
  </main>

  <footer class="rule-2 mb-10 pt-3 text-xs leading-6 text-ink-3">
    <p><b class="text-ink-2">資料來源</b>：<a href="https://vote.cec.gov.tw/2026-local/zh-TW/indexP.html" target="_blank" rel="noopener">中選會開票網站</a>（每分鐘抓取）；電視台票數（TVBS、三立、東森、華視）取自<a href="https://election.ltn.com.tw/2026/" target="_blank" rel="noopener">自由時報</a>、<a href="https://udn.com/vote2026/" target="_blank" rel="noopener">聯合新聞網</a>開票頁（每 30 秒抓取）。紀錄自 11/28 17:49 起，只在數字變動時存一筆。電視台為各台自行計票，正式結果以中選會公告為準。</p>
    <p class="mt-1"><b class="text-ink-2">下載</b>：<a href="data/results.json">最終結果 JSON</a>・<a href="data/history-mayor.csv">縣市長開票過程 CSV</a>・<a href="data/history-council.csv">議員開票過程 CSV</a>・<a href="https://github.com/MurabitoB/taiwan-vote-2026">GitHub</a>。地圖：內政部國土測繪中心（<a href="https://github.com/dkaoster/taiwan-atlas" target="_blank" rel="noopener">taiwan-atlas</a>）。</p>
  </footer>
</div>
