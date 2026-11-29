<script lang="ts">
  import { MEDIA, fmt, partyColor, type Race, type Results } from './data'
  let { race, data }: { race: Race; data: Results } = $props()
  const m = $derived(data.media?.[race.county])
  const srcs = $derived(MEDIA.filter(s => m?.cands.some(c => c.votes[s] !== undefined)))
  const names = $derived(race.cands.slice(0, 4).map(c => c.name))
  const byName = $derived(Object.fromEntries((m?.cands ?? []).map(c => [c.name, c])))
  const cec = $derived(Object.fromEntries(race.cands.map(c => [c.name, c.votes])))
  const chg = $derived(data.mediaChanged?.[race.county] ?? {})
  const time = (iso?: string) => iso ? new Date(iso).toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit', hour12: false }) : '–'
  const party = $derived(Object.fromEntries(race.cands.map(c => [c.name, c.party])))
</script>

{#if m && srcs.length}
  <div class="overflow-x-auto">
    <table class="num w-full min-w-[480px] border-collapse text-sm">
      <thead>
        <tr class="border-b border-rule text-xs text-ink-3">
          <th class="py-1 text-left font-medium"></th>
          <th class="py-1 text-right font-medium">中選會</th>
          {#each srcs as s}<th class="py-1 text-right font-medium">{s}</th>{/each}
        </tr>
      </thead>
      <tbody>
        {#each names as n}
          <tr class="border-b border-hair">
            <td class="py-1 pr-2 whitespace-nowrap"><span class="inline-block size-2 mr-1.5 align-middle" style="background:{partyColor(party[n])}"></span>{n}</td>
            <td class="py-1 text-right font-bold">{fmt(cec[n])}</td>
            {#each srcs as s}
              {@const v = byName[n]?.votes[s]}
              {@const d = v !== undefined && v > 0 ? v - cec[n] : null}
              <td class="py-1 text-right">
                {v === undefined || v === 0 ? '–' : fmt(v)}
                {#if d !== null && d !== 0}<div class="text-[11px] {d > 0 ? 'text-accent' : 'text-ink-3'}">{d > 0 ? '+' : ''}{fmt(d)}</div>{/if}
              </td>
            {/each}
          </tr>
        {/each}
        <tr class="text-xs text-ink-3">
          <td class="pt-1.5">最後變動</td>
          <td class="pt-1.5 text-right">{race.updated.split(' ').pop()}</td>
          {#each srcs as s}<td class="pt-1.5 text-right">{time(chg[s])}</td>{/each}
        </tr>
      </tbody>
    </table>
  </div>
  <p class="mt-2 text-xs text-ink-3">各台數字為停止更新前的最後一筆；小字為與中選會最終票數的差距。「–」表示該台未計此候選人。</p>
{/if}
