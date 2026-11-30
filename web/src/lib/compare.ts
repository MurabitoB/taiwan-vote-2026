export type TownSwing = { p22: string; p26: string; k22: number; d22: number; k26: number; d26: number; swing: number | null }
export type MayorCmp = {
  county: string; date22: string
  w22: { name: string; party: string; pct: number; margin: number }
  w26: { name: string; party: string; pct: number; margin: number }
  flip: boolean; same: boolean; inc: '連任' | '落選' | '任期屆滿' | '未參選'
  valid22: number; valid26: number; k22: number; d22: number; k26: number; d26: number; swing: number | null
}
export type PersonCmp = {
  name: string; county: string; d22: string; p22: string; votes22: number; status: string
  d26: string | null; p26: string | null; votes26: number | null; ambiguous: boolean
}
export type DistrictCmp = {
  id: string; county: string; label: string; seats26: number; id22: string | null; seats22: number | null
  p22: Record<string, number>; p26: Record<string, number>
}
export type Compare = {
  generated: string; mayors: MayorCmp[]; towns: Record<string, Record<string, TownSwing>>
  seats: Record<string, Record<string, [number, number]>>
  voteShare: Record<string, Record<string, [number, number]>>
  districts: DistrictCmp[]; people: PersonCmp[]; fresh: Record<string, Record<string, number>>
  totals: { seats22: number; seats26: number }
}

let cache: Promise<Compare> | null = null
export function loadCompare(): Promise<Compare> {
  cache ??= fetch('data/compare.json').then(r => r.json()).catch(e => { cache = null; throw e })
  return cache
}

/** 藍綠差距變化（百分點）→ 顏色：正值偏國民黨（藍），負值偏民進黨（綠），0 為中性紙色，20 以上最深。 */
export function swingFill(s: number) {
  const k = Math.min(Math.abs(s), 20) / 20
  const c = s > 0 ? 'var(--kmt)' : 'var(--dpp)'
  return `color-mix(in oklab, ${c} ${Math.round(8 + 87 * k)}%, var(--paper-2))`
}
export const signed = (n: number, d = 1) => (n > 0 ? '+' : n < 0 ? '−' : '±') + Math.abs(n).toFixed(d)
/** 「連任」「落選」以外的狀態就是沒有再選議員 */
export const ranAgain = (s: string) => s === '連任' || s === '落選'

/** 2026 新面孔（非該縣市 2022 當選人）依政黨；county 空字串為全國 */
export function freshOf(c: Compare, county = '') {
  const m = new Map<string, number>()
  for (const [cn, v] of Object.entries(c.fresh)) if (!county || cn === county) for (const [p, n] of Object.entries(v)) m.set(p, (m.get(p) ?? 0) + n)
  return m
}
