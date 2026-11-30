// Hand-written SVG line chart for the last 7 days. No chart library.
const W = 340
const H = 210
const P = { l: 40, r: 12, t: 14, b: 28 }

export default function Chart({ title, series, locale = 'en-IN', emptyText }) {
  const all = series.flatMap((s) => s.points)
  if (!all.length) return <p className="rounded-2xl bg-ivory-deep px-4 py-6 text-center text-lg">{emptyText}</p>

  const end = new Date(); end.setHours(23, 59, 59, 999)
  const start = new Date(end); start.setDate(start.getDate() - 6); start.setHours(0, 0, 0, 0)
  const x0 = start.getTime(); const x1 = end.getTime()
  const vals = all.map((p) => p.v)
  const yMin = Math.floor((Math.min(...vals) - 10) / 10) * 10
  const yMax = Math.ceil((Math.max(...vals) + 10) / 10) * 10
  const X = (t) => P.l + ((Math.min(Math.max(t, x0), x1) - x0) / (x1 - x0)) * (W - P.l - P.r)
  const Y = (v) => H - P.b - ((v - yMin) / (yMax - yMin)) * (H - P.t - P.b)
  const ticks = [0, 1, 2, 3].map((i) => Math.round(yMin + ((yMax - yMin) * i) / 3))
  const days = [...Array(7)].map((_, i) => { const d = new Date(start); d.setDate(d.getDate() + i); return d })
  const summary = series.map((s) => `${s.name}: ${s.points.map((p) => p.v).join(', ')}`).join('. ')

  return (
    <figure className="m-0">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}. ${summary}`} className="w-full">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={P.l} x2={W - P.r} y1={Y(v)} y2={Y(v)} stroke="#D9CFB2" strokeWidth="1" />
            <text x={P.l - 6} y={Y(v) + 4} textAnchor="end" fontSize="12" fill="#4A5757">{v}</text>
          </g>
        ))}
        {days.map((d, i) => (
          <text key={i} x={X(d.getTime() + 12 * 3600 * 1000)} y={H - 8} textAnchor="middle" fontSize="12" fill="#4A5757">
            {d.toLocaleDateString(locale, { weekday: 'short' })}
          </text>
        ))}
        {series.map((s) => (
          <g key={s.name}>
            <polyline
              fill="none" stroke={s.color} strokeWidth="3" strokeDasharray={s.dash || undefined} strokeLinejoin="round"
              points={s.points.map((p) => `${X(p.t)},${Y(p.v)}`).join(' ')}
            />
            {s.points.map((p, i) => <circle key={i} cx={X(p.t)} cy={Y(p.v)} r="4.5" fill={s.color} />)}
            {s.points.length > 0 && (
              <text x={X(s.points[s.points.length - 1].t)} y={Y(s.points[s.points.length - 1].v) - 9} textAnchor="end" fontSize="13" fontWeight="700" fill={s.color}>
                {s.points[s.points.length - 1].v}
              </text>
            )}
          </g>
        ))}
      </svg>
      <figcaption className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-lg">
        {series.map((s) => (
          <span key={s.name} className="inline-flex items-center gap-2">
            <svg width="30" height="8" aria-hidden="true"><line x1="0" x2="30" y1="4" y2="4" stroke={s.color} strokeWidth="3" strokeDasharray={s.dash || undefined} /></svg>
            {s.name}
          </span>
        ))}
      </figcaption>
    </figure>
  )
}

export function bpSeries(readings, t) {
  const bp = readings.filter((r) => r.type === 'bp')
  return [
    { name: `${t('bp')} ${t('upper')}`, color: '#0B5D5E', points: bp.map((r) => ({ t: new Date(r.timestamp).getTime(), v: r.value })) },
    { name: `${t('bp')} ${t('lower')}`, color: '#9A4A00', dash: '6 5', points: bp.map((r) => ({ t: new Date(r.timestamp).getTime(), v: r.value2 })) },
  ]
}
export function sugarSeries(readings, t) {
  return [{ name: t('sugar'), color: '#0B5D5E', points: readings.filter((r) => r.type === 'sugar').map((r) => ({ t: new Date(r.timestamp).getTime(), v: r.value })) }]
}
