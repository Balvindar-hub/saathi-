import { useEffect, useState } from 'react'
import { useApp } from '../state'
import { speak } from '../speech'
import { Btn, LinkBtn, Page, Tag, fmtTime } from '../components/ui'
import { langInfo } from '../i18n'

export default function Emergency() {
  const { t, effLang, emergency: em, me, config, patientOk, patientAwake, serverUp, toast } = useApp()
  const [elapsed, setElapsed] = useState(0)
  const locale = `${langInfo(effLang).html}-IN`

  // Speak "Are you OK?" immediately and every 20 s so the person hears it even if they cannot look at the screen
  useEffect(() => {
    speak(t('areYouOk'), effLang)
    const id = setInterval(() => speak(em?.awake_pending ? t('areYouAwake') : t('areYouOk'), effLang), 20000)
    return () => clearInterval(id)
  }, [em?.awake_pending, effLang, t])

  useEffect(() => {
    const start = em?.started_at ? new Date(em.started_at).getTime() : Date.now()
    const tick = () => setElapsed(Math.max(0, Math.floor((Date.now() - start) / 1000)))
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [em?.started_at])

  const wa = config?.whatsapp_number
  const waText = encodeURIComponent(`Saathi (demo): ${me?.name || 'I'} may need help. Please call me.`)

  return (
    <main className="siren min-h-dvh text-white">
      <div className="mx-auto flex min-h-dvh w-full max-w-xl flex-col gap-5 px-4 pb-[max(2rem,env(safe-area-inset-bottom))] pt-[max(1rem,env(safe-area-inset-top))]">
        <Tag tone="light">SIMULATED · {t('demoMode')}</Tag>
        <h1 className="text-center text-6xl font-bold leading-tight">{t('areYouOk')}</h1>
        <p className="text-center text-xl font-bold" aria-live="polite">{t('emergencyOpen')} · {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, '0')}</p>

        {em?.awake_pending && (
          <div role="alert" className="rounded-3xl bg-white p-4 text-center text-ink">
            <p className="text-4xl font-bold text-alarm-dark">{t('areYouAwake')}</p>
            <Btn variant="primary" className="mt-3 w-full !min-h-[88px] text-3xl" onClick={patientAwake}>{t('imAwake')}</Btn>
          </div>
        )}

        <Btn variant="light" className="!min-h-[104px] text-4xl" onClick={patientOk}>{t('imOk')}</Btn>
        <LinkBtn variant="outlineLight" href="tel:108" className="!min-h-[104px] text-4xl" aria-label={t('call108')}>{t('call108')}</LinkBtn>

        {(!serverUp || em?.local) && <p role="alert" className="rounded-2xl bg-white px-4 py-3 text-lg font-bold text-alarm-dark">{t('serverDown')}</p>}
        {toast && <p role="status" className="rounded-2xl bg-white px-4 py-3 text-lg font-bold text-alarm-dark">{toast}</p>}

        <section className="rounded-3xl bg-white/10 p-4" aria-label={t('familyAlerts')}>
          <h2 className="text-2xl font-bold">{t('familyAlerts')}</h2>
          {em?.alerts?.length ? (
            <ul className="mt-2 flex flex-col gap-2">
              {em.alerts.map((a) => (
                <li key={a.id} className="rounded-2xl bg-white px-3 py-2 text-ink">
                  <p className="text-lg font-bold">{a.contact} · {t(`kind_${a.kind}`)} · {fmtTime(a.created_at, locale)}</p>
                  <p className="text-base font-bold text-alarm-dark">SIMULATED · {t('demoMode')}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-lg">{em?.local ? t('serverDown') : t('noContact')}</p>
          )}
        </section>

        {wa ? (
          <LinkBtn variant="light" href={`https://wa.me/${wa}?text=${waText}`} target="_blank" rel="noreferrer">{t('waShare')}</LinkBtn>
        ) : (
          <p className="text-base">{t('waNotSet')}</p>
        )}
      </div>
    </main>
  )
}
