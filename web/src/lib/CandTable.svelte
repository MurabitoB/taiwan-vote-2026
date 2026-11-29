<script lang="ts">
  import { fmt, pct, partyColor, partyShort, type Race } from './data'
  let { race, limit = 0 }: { race: Race; limit?: number } = $props()
  let all = $state(false)
  const shown = $derived(limit && !all ? race.cands.slice(0, limit) : race.cands)
  const max = $derived(race.cands[0]?.votes || 1)
  function tag(c: Race['cands'][number]) {
    const m = c.mark ?? ''
    if (m.includes('●')) return ['當選・婦女保障', 'win']
    if (c.elected) return ['當選', 'win']
    if (m === '-') return ['因婦女保障落選', 'note']
    if (m.includes('?')) return ['同票待抽籤', 'note']
    if (m.includes('＜')) return ['未達最低當選票數', 'note']
    return null
  }
</script>

<table class="w-full border-collapse text-[15px]">
  <thead>
    <tr class="text-left text-xs text-ink-3 border-b border-rule">
      <th class="py-1 font-medium">候選人</th>
      <th class="py-1 font-medium text-right">得票</th>
      <th class="py-1 font-medium text-right w-16">得票率</th>
    </tr>
  </thead>
  <tbody>
    {#each shown as c (c.no)}
      {@const t = tag(c)}
      <tr class="border-b border-hair align-top {c.elected ? '' : 'text-ink-2'}">
        <td class="py-1.5 pr-2">
          <div class="flex flex-wrap items-center gap-x-2">
            <span class="inline-block size-2.5 shrink-0" style="background:{partyColor(c.party)}"></span>
            <span class={c.elected ? 'font-bold text-ink' : ''}>{c.name}</span>
            <span class="text-xs text-ink-3">{partyShort(c.party)}</span>
            {#if t}
              <span class="text-[11px] leading-none px-1.5 py-[3px] {t[1] === 'win' ? 'bg-accent text-paper' : 'border border-hair text-ink-3'}">{t[0]}</span>
            {/if}
          </div>
          <div class="mt-1 h-[5px] bg-paper-2">
            <div class="h-full" style="width:{c.votes / max * 100}%;background:{partyColor(c.party)};opacity:{c.elected ? 1 : .55}"></div>
          </div>
        </td>
        <td class="num py-1.5 text-right {c.elected ? 'font-bold text-ink' : ''}">{fmt(c.votes)}</td>
        <td class="num py-1.5 text-right">{pct(c.pct)}%</td>
      </tr>
    {/each}
  </tbody>
</table>
{#if limit && race.cands.length > limit}
  <button class="mt-1 text-sm text-ink-3 underline decoration-hair underline-offset-4 hover:text-ink" onclick={() => (all = !all)}>
    {all ? '收合' : `顯示全部 ${race.cands.length} 位候選人`}
  </button>
{/if}
