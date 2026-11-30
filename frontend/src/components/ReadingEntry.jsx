import { useState } from 'react'
import { useApp } from '../state'
import { Btn, NumberPad } from './ui'

/** No-typing entry for BP / sugar: big number pad. Used by the patient and by Assisted Mode. */
export default function ReadingEntry({ by = 'patient' }) {
  const { t, saveReading } = useApp()
  const [kind, setKind] = useState('bp')
  const [vals, setVals] = useState({ upper: '', lower: '', sugar: '' })
  const [active, setActive] = useState('upper')
  const [error, setError] = useState('')

  const field = kind === 'sugar' ? 'sugar' : active
  const push = (d) => setVals((v) => (v[field].length >= 3 ? v : { ...v, [field]: v[field] + d }))
  const back = () => setVals((v) => ({ ...v, [field]: v[field].slice(0, -1) }))

  const save = async () => {
    setError('')
    if (kind === 'bp') {
      const a = Number(vals.upper); const b = Number(vals.lower)
      if (!(a >= 70 && a <= 250 && b >= 40 && b <= 150 && a > b)) return setError(t('badBp'))
      if (await saveReading('bp', a, b, by)) setVals({ upper: '', lower: '', sugar: '' })
    } else {
      const v = Number(vals.sugar)
      if (!(v >= 30 && v <= 600)) return setError(t('badSugar'))
      if (await saveReading('sugar', v, null, by)) setVals({ upper: '', lower: '', sugar: '' })
    }
  }

  const box = (key, label) => (
    <button
      type="button" onClick={() => setActive(key)} aria-pressed={active === key} aria-label={label}
      className={`min-h-[72px] flex-1 rounded-2xl border-4 px-3 py-2 text-left ${active === key ? 'border-teal bg-teal-soft' : 'border-ivory-deep bg-white'}`}
    >
      <span className="block text-base font-bold text-ink-soft">{label}</span>
      <span className="block text-3xl font-bold">{vals[key] || '–'}</span>
    </button>
  )

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3">
        <Btn variant={kind === 'bp' ? 'primary' : 'ghost'} aria-pressed={kind === 'bp'} onClick={() => setKind('bp')}>{t('bp')}</Btn>
        <Btn variant={kind === 'sugar' ? 'primary' : 'ghost'} aria-pressed={kind === 'sugar'} onClick={() => setKind('sugar')}>{t('sugar')}</Btn>
      </div>
      <div className="flex gap-3">
        {kind === 'bp' ? <>{box('upper', t('upper'))}{box('lower', t('lower'))}</> : box('sugar', `${t('sugar')} mg/dL`)}
      </div>
      <NumberPad onDigit={push} onBack={back} />
      {error && <p role="alert" className="rounded-2xl border-2 border-saffron-deep bg-saffron-soft px-4 py-3 text-lg font-bold">{error}</p>}
      <Btn variant="accent" onClick={save}>{t('save')}</Btn>
    </div>
  )
}
