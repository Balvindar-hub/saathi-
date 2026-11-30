import { useState } from 'react'
import { useApp } from '../state'
import { Btn, H1, NumberPad, Page } from '../components/ui'

export default function Pair() {
  const { t, nav, pairWith } = useApp()
  const [code, setCode] = useState('')
  const [bad, setBad] = useState(false)
  const open = async () => { setBad(!(await pairWith(code))) }
  return (
    <Page>
      <header className="flex items-center justify-between gap-3">
        <H1>{t('pairTitle')}</H1>
        <Btn variant="ghost" onClick={() => nav('home')}>{t('back')}</Btn>
      </header>
      <p aria-live="polite" className="min-h-[72px] rounded-2xl border-4 border-ivory-deep bg-white px-4 py-3 text-center text-4xl font-bold tracking-[0.4em]">{code || '–'}</p>
      {bad && <p role="alert" className="rounded-2xl border-2 border-saffron-deep bg-saffron-soft px-4 py-3 text-lg font-bold">{t('pairWrong')}</p>}
      <NumberPad onDigit={(d) => setCode((c) => (c.length < 8 ? c + d : c))} onBack={() => setCode((c) => c.slice(0, -1))} />
      <Btn variant="accent" disabled={!code} onClick={open}>{t('pairOpen')}</Btn>
    </Page>
  )
}
