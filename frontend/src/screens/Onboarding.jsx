import { useEffect, useRef, useState } from 'react'
import { LANGS } from '../i18n'
import { useApp } from '../state'
import { listen, speak, supportsSTT } from '../speech'
import { Btn, Card, H1, H2, MicIcon, NumberPad, Page, Tag } from '../components/ui'

const clean = (s) => s.replace(/[.,!?।]/g, '').trim()

export default function Onboarding() {
  const { lang, effLang, t, chooseLanguage, finishOnboarding, nav } = useApp()
  const [step, setStep] = useState(lang ? 2 : 1)
  const [name, setName] = useState('')
  const [cName, setCName] = useState('')
  const [phone, setPhone] = useState('')
  const [hearing, setHearing] = useState('')
  const spoken = useRef(false)

  const dictate = (target, setter) => {
    if (!supportsSTT()) return
    setHearing(target)
    listen(effLang, {
      onFinal: (txt) => setter(clean(txt)),
      onEnd: () => setHearing(''),
      onError: () => setHearing(''),
    })
  }

  useEffect(() => {
    // The medical disclaimer is shown (and spoken) once, at the end of onboarding
    if (step === 3 && !spoken.current) { spoken.current = true; speak(t('disclaimer'), effLang) }
  }, [step, t, effLang])

  if (step === 1) {
    return (
      <Page>
        <header className="pt-4 text-center">
          <p className="text-5xl font-bold text-teal">साथी · Saathi</p>
          <H1 className="mt-4">भाषा चुनें · भाषा निवडा · Choose your language</H1>
        </header>
        <div className="flex flex-col gap-4">
          {LANGS.map((l) => (
            <Btn key={l.code} variant="primary" className="min-h-[92px] flex-col !items-start !gap-0 text-left"
              onClick={() => { chooseLanguage(l.code); setStep(2) }} lang={l.html}>
              <span className="text-3xl">{l.label}</span>
              <span className="text-lg font-normal opacity-90">{l.sub}</span>
            </Btn>
          ))}
        </div>
        <Btn variant="ghost" className="mt-2" onClick={() => nav('pair')}>
          परिवार से हैं? · कुटुंबातील? · Family member?
        </Btn>
        <p className="text-center text-base text-ink-soft">Saathi is a prototype · Demo mode</p>
      </Page>
    )
  }

  const Dots = () => <p className="text-lg font-bold text-teal">{t('stepOf', { n: step })}</p>

  if (step === 2) {
    return (
      <Page>
        <Dots />
        <H1>{t('nameQ')}</H1>
        <button type="button" onClick={() => dictate('name', setName)} aria-label={t('nameHint')}
          className={`mx-auto grid h-40 w-40 place-items-center rounded-full bg-teal text-ivory ring-8 ${hearing === 'name' ? 'ring-saffron' : 'ring-teal-soft'}`}>
          <MicIcon size={72} />
        </button>
        <p className="text-center text-lg">{hearing === 'name' ? t('listening') : t('nameHint')}</p>
        <input
          aria-label={t('namePh')} placeholder={t('namePh')} value={name} onChange={(e) => setName(e.target.value)}
          className="min-h-[64px] w-full rounded-2xl border-4 border-ivory-deep bg-white px-4 text-2xl"
        />
        <div className="mt-auto grid grid-cols-2 gap-3">
          <Btn variant="ghost" onClick={() => setStep(1)}>{t('back')}</Btn>
          <Btn variant="primary" onClick={() => setStep(3)}>{t('next')}</Btn>
        </div>
      </Page>
    )
  }

  const phoneOk = phone.length === 0 || phone.length >= 10
  const start = () => {
    const contacts = cName.trim() ? [{ name: cName.trim(), phone }] : []
    finishOnboarding({ name: name.trim(), contacts })
  }

  return (
    <Page>
      <Dots />
      <H1>{t('contactQ')}</H1>
      <div className="flex gap-3">
        <input
          aria-label={t('contactName')} placeholder={t('contactName')} value={cName} onChange={(e) => setCName(e.target.value)}
          className="min-h-[64px] w-full flex-1 rounded-2xl border-4 border-ivory-deep bg-white px-4 text-2xl"
        />
        <Btn variant="soft" aria-label={t('nameHint')} onClick={() => dictate('contact', setCName)} className={hearing === 'contact' ? '!border-saffron-deep' : ''}>
          <MicIcon size={30} />
        </Btn>
      </div>
      <div>
        <p className="mb-1 text-lg font-bold">{t('contactPhone')} <span className="font-normal text-ink-soft">· {t('contactHint')}</span></p>
        <p aria-live="polite" className="mb-3 min-h-[64px] rounded-2xl border-4 border-ivory-deep bg-white px-4 py-3 text-3xl font-bold tracking-wider">{phone || '–'}</p>
        <NumberPad onDigit={(d) => setPhone((p) => (p.length < 13 ? p + d : p))} onBack={() => setPhone((p) => p.slice(0, -1))} />
      </div>
      <Card className="border-teal bg-teal-soft">
        <H2 className="text-teal-dark">{t('disclaimer')}</H2>
        <p className="mt-1">{t('disclaimer2')}</p>
        <div className="mt-2"><Tag tone="teal">{t('demoMode')}</Tag></div>
      </Card>
      <Btn variant="accent" disabled={!phoneOk} onClick={start}>{t('understand')}</Btn>
      {!cName.trim() && <Btn variant="ghost" onClick={start}>{t('skipContact')}</Btn>}
      <Btn variant="ghost" onClick={() => setStep(2)}>{t('back')}</Btn>
    </Page>
  )
}
