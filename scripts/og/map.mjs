import { readFileSync, writeFileSync } from 'fs'
import { createRequire } from 'module'
const req = createRequire(process.cwd() + '/package.json')
const { geoIdentity, geoPath } = req('d3-geo')
const { feature, mesh } = req('topojson-client')
const topo = JSON.parse(readFileSync('node_modules/taiwan-atlas/counties-mercator-10t.json'))
const res = JSON.parse(readFileSync('public/data/results.json'))
const col = { '中國國民黨': '#2c4a85', '民主進步黨': '#2f7a45' }
const win = {}
for (const r of res.results) if (r.kind === 'mayor') win[r.county] = r.cands.find(c => c.elected).party
const fc = feature(topo, topo.objects.counties)
const [W, H] = [process.argv[2] | 0, process.argv[3] | 0]
fc.features = fc.features.filter(f => !['金門縣', '連江縣'].includes(f.properties.COUNTYNAME))
const proj = geoIdentity().fitExtent([[6, 6], [W - 6, H - 6]], fc)
const path = geoPath(proj)
let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">`
for (const f of fc.features) {
  const n = f.properties.COUNTYNAME.replace('台', '臺')
  s += `<path d="${path(f)}" fill="${col[win[n]] ?? '#857d6e'}"/>`
}
s += `<path d="${path(mesh(topo, topo.objects.counties, (a, b) => a !== b && ![a, b].some(x => ['金門縣', '連江縣'].includes(x.properties.COUNTYNAME))))}" fill="none" stroke="#f3eee3" stroke-width="1.2"/></svg>`
writeFileSync(process.argv[4], s)
