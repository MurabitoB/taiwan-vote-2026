<script lang="ts">
  import { fullParty, partyColor } from './data'
  let { title, rows, total }: { title: string; rows: [string, number][]; total: number } = $props()
</script>

<div>
  <div class="flex items-baseline justify-between">
    <h3 class="text-base font-bold">{title}</h3>
    <span class="num text-sm text-ink-3">共 {total} 席</span>
  </div>
  <div class="mt-2 flex h-4 w-full gap-[2px]" role="img" aria-label="{title}各黨席次">
    {#each rows as [p, n] (p)}
      <div style="flex:{n};background:{partyColor(fullParty(p))}" title="{p} {n} 席"></div>
    {/each}
  </div>
  <ul class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
    {#each rows as [p, n] (p)}
      <li class="flex items-center gap-1.5">
        <span class="inline-block size-2.5" style="background:{partyColor(fullParty(p))}"></span>
        {p}<b class="num">{n}</b>
      </li>
    {/each}
  </ul>
</div>
