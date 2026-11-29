export type Cand = {
  no: string; name: string; gender: string; votes: number; pct: number
  party: string; elected: boolean; mark?: string
}
export type Race = {
  id: string; county: string; kind: 'mayor' | 'council'; label: string; towns?: string
  seats: number; women?: number; counted: number; stations: number; updated: string; cands: Cand[]
}
export type MediaCounty = { cands: { name: string; votes: Record<string, number> }[] }
export type Results = {
  results: Race[]; media: Record<string, MediaCounty>
  mediaChanged: Record<string, Record<string, string>>
  mediaAt: string; countEnd: string; cecFinal: string
}
export type Snap = { time: string; source: string; counted?: number; stations?: number; cands: { name: string; party?: string; votes: number }[] }

export async function loadResults(): Promise<Results> {
  const r = await fetch('data/results.json', { cache: 'no-cache' })
  return r.json()
}
const histCache = new Map<string, Promise<Snap[]>>()
export function loadHistory(id: string): Promise<Snap[]> {
  if (!histCache.has(id)) {
    histCache.set(id, fetch(`data/history/${encodeURIComponent(id)}.json`).then(r => r.json()).catch(() => { histCache.delete(id); return [] }))
  }
  return histCache.get(id)!
}

const PARTY: [string, string, string][] = [
  ['中國國民黨', '國民黨', 'var(--kmt)'],
  ['民主進步黨', '民進黨', 'var(--dpp)'],
  ['台灣民眾黨', '民眾黨', 'var(--tpp)'],
  ['時代力量', '時代力量', 'var(--npp)'],
  ['無黨籍', '無黨籍', 'var(--ind)'],
]
export const partyShort = (p: string) => PARTY.find(([k]) => p.includes(k))?.[1] ?? p
export const partyColor = (p: string) => PARTY.find(([k]) => p.includes(k))?.[2] ?? 'var(--oth)'

export const fmt = (n: number) => n.toLocaleString('zh-TW')
export const pct = (n: number, d = 2) => n.toFixed(d)

/** County order used by the CEC (六都 first). */
export const COUNTY_ORDER = ['臺北市', '新北市', '桃園市', '臺中市', '臺南市', '高雄市', '基隆市', '新竹市', '嘉義市',
  '新竹縣', '苗栗縣', '彰化縣', '南投縣', '雲林縣', '嘉義縣', '屏東縣', '宜蘭縣', '花蓮縣', '臺東縣', '澎湖縣', '金門縣', '連江縣']
export const SIX = COUNTY_ORDER.slice(0, 6)

export const MEDIA = ['TVBS', '三立', '東森', '華視'] as const
export const SOURCES = ['中選會', ...MEDIA] as const

export function winner(r: Race) { return r.cands.find(c => c.elected) ?? r.cands[0] }
export function margin(r: Race) {
  const [a, b] = r.cands
  return a && b ? a.pct - b.pct : 0
}
export function tally(races: Race[]) {
  const m = new Map<string, number>()
  for (const r of races) for (const c of r.cands) if (c.elected) m.set(partyShort(c.party), (m.get(partyShort(c.party)) ?? 0) + 1)
  return [...m.entries()].sort((a, b) => b[1] - a[1])
}
export const fullParty = (short: string) => PARTY.find(([, s]) => s === short)?.[0] ?? short

/** 'T1'… → 區域 / 平地原住民 / 山地原住民 */
export function councilKind(id: string) {
  return id.startsWith('T2') ? '平地原住民' : id.startsWith('T3') ? '山地原住民' : '區域'
}

export const SRC_COLOR: Record<string, string> = {
  '中選會': 'var(--s-cec)', TVBS: 'var(--s-tvbs)', '三立': 'var(--s-set)', '東森': 'var(--s-ettv)', '華視': 'var(--s-cts)',
}
export type SrcStat = {
  n: number; reach50: string | null; reach90: string | null; reach99: string | null
  regs: number; maxReg: { t: string; name: string; from: number; to: number; d: number } | null; regVotes: number
  over: number; worstOver: { t: string; name: string; votes: number; final: number; pct: number } | null
  flips: number; wrongLead: boolean; wrongFrom: string | null; wrongTo: string | null; lockedAt: string | null
  last: string; lastTop2: number; finalDev: Record<string, number>; finalDevPct: number; curve: [string, number][]
}
export type Report = {
  generated: string; start: string; end: string; sources: string[]
  counties: Record<string, { label: string; winner: string; runnerUp: string; finalTop2: number; validTotal: number; cecDone: string | null; src: Record<string, SrcStat>; same: Record<string, number> }>
  agg: Record<string, { counties: number; regs: number; regVotes: number; over: number; wrongLead: number; flips: number; exact: number; medianDevPct: number | null }>
}
export async function loadReport(): Promise<Report> {
  return (await fetch('data/report.json', { cache: 'no-cache' })).json()
}
/** 'HH:MM' on election night -> minutes since 12:00 of election day (after midnight wraps) */
export function nightMin(s: string | null): number | null {
  if (!s) return null
  const [h, m] = s.replace('<', '').split(':').map(Number)
  return (h < 12 ? h + 24 : h) * 60 + m - 12 * 60
}
