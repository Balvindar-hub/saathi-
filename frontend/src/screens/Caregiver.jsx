import { useState } from 'react'
import { langInfo, medName } from '../i18n'
import { useApp } from '../state'
import Chart, { bpSeries, sugarSeries } from '../components/Chart'
import ReadingEntry from '../components/ReadingEntry'
import { Btn, Card, H1, H2, Page, Tag, fmtTime } from '../components/ui'

function EmergencyPanel({ em, t, locale }) {
  const { caregiverAck, caregiverResolve } = useApp()
  return (
    <section role="alert" className="siren rounded-3xl p-4 text-white">
      <Tag tone="light">SIMULATED · {t('demoMode')}</Tag>
      <h2 className="mt-2 text-5xl font-bold">{t('liveEmergency')}</h2>
      <p className="mt-1 text-lg font-bold">{fmtTime(em.started_at, locale)} · ×{em.trigger_count}</p>
      {em.unresponsive && <p className="mt-3 rounded-2xl bg-white px-4 py-3 text-xl font-bold text-alarm-dark">{t('unresponsive')}</p>}
      <ul className="mt-3 flex flex-col gap-2">
        {em.alerts.map((a) => (
          <li key={a.id} className="rounded-2xl bg-white px-3 py-2 text-ink">
            <p className="text-lg font-bold">{a.contact} · {t(`kind_${a.kind}`)} · {fmtTime(a.created_at, locale)}</p>
            <p className="text-base font-bold text-alarm-dark">SIMULATED</p>
          </li>
        ))}
      </ul>
      <div className="mt-4 grid gap-3">
        {em.caregiver_acked
          ? <p className="rounded-2xl bg-white px-4 py-3 text-lg font-bold text-teal-dark">{t('acked')}</p>
          : <Btn variant="light" className="text-2xl" onClick={caregiverAck}>{t('ack')}</Btn>}
        <Btn variant="outlineLight" className="text-2xl" onClick={() => caregiverResolve('caregiver')}>{t('resolve')}</Btn>
      </div>
    </section>
  )
}

function Assisted({ summary, t, effLang }) {
  const { takeMedicine, addMedicine, loadSample, triggerEmergency } = useApp()
  const [name, setName] = useState('')
  const [time, setTime] = useState('09:00')
  const pending = summary.medicines.filter((m) => m.status === 'pending')
  const who = summary.patient.name || t('patientWord')
  return (
    <Card className="border-teal">
      <H2>{t('assisted')}</H2>
      <p className="mb-3 text-lg">{t('assistedHelp', { name: who })}</p>
      <div className="flex flex-col gap-3">
        {pending.map((m) => (
          <Btn key={m.id} variant="accent" onClick={() => takeMedicine(m.id, 'helper')}>
            {t('markTaken')}: {medName(m.name, effLang)} ({m.time})
          </Btn>
        ))}
        <ReadingEntry by="helper" />
        <div className="rounded-2xl bg-ivory p-3">
          <p className="mb-2 text-lg font-bold">{t('addMedicine')}</p>
          <input aria-label={t('medName')} placeholder={t('medName')} value={name} onChange={(e) => setName(e.target.value)}
            className="mb-3 min-h-[64px] w-full rounded-2xl border-4 border-ivory-deep bg-white px-4 text-xl" />
          <input aria-label={t('medTime')} type="time" value={time} onChange={(e) => setTime(e.target.value)}
            className="mb-3 min-h-[64px] w-full rounded-2xl border-4 border-ivory-deep bg-white px-4 text-xl" />
          <Btn variant="primary" className="w-full" disabled={!name.trim()} onClick={async () => { if (await addMedicine(name.trim(), time)) setName('') }}>{t('addMedicine')}</Btn>
        </div>
        <Btn variant="ghost" onClick={loadSample}>{t('sampleData')}</Btn>
        <Btn variant="danger" onClick={() => triggerEmergency('helper')}>{t('raiseEmergency')}</Btn>
      </div>
    </Card>
  )
}

export default function Caregiver() {
  const { t, effLang, summary, emergency, resolved, liveUp, setRole, setResolved } = useApp()
  const [assisted, setAssisted] = useState(false)
  const locale = `${langInfo(effLang).html}-IN`

  if (!summary) {
    return <Page><H1>{t('famTitle')}</H1><p>{t('reconnecting')}</p><Btn variant="ghost" onClick={() => setRole('patient')}>{t('backPatient')}</Btn></Page>
  }
  const { medicines, latest_bp: bp, latest_sugar: sugar, readings, patient } = summary

  return (
    <Page>
      <header className="flex items-start justify-between gap-3">
        <div>
          <H1 className="text-teal-dark">{t('famTitle')}</H1>
          <p className="text-lg">{patient.name || t('patientWord')} · <span className="font-bold">{liveUp ? t('live') : t('reconnecting')}</span></p>
        </div>
        <Btn variant="ghost" className="!px-4 text-lg" onClick={() => setRole('patient')}>{t('backPatient')}</Btn>
      </header>

      {emergency && <EmergencyPanel em={emergency} t={t} locale={locale} />}
      {!emergency && resolved && (
        <section role="status" className="rounded-3xl border-2 border-teal bg-teal-soft p-4">
          <p className="text-2xl font-bold text-teal-dark">{t('resolvedNotice')}</p>
          <p className="text-lg">{t('resolvedBy', { who: t(`who_${resolved.resolved_by}`) })} · {fmtTime(resolved.resolved_at, locale)}</p>
          <Btn variant="ghost" className="mt-2" onClick={() => setResolved(null)}>{t('done')}</Btn>
        </section>
      )}

      <Card>
        <H2>{t('medsToday')}</H2>
        <ul className="mt-3 flex flex-col gap-2">
          {medicines.map((m) => (
            <li key={m.id} className="flex items-center justify-between gap-2 rounded-2xl bg-ivory px-4 py-3">
              <span className="text-xl font-bold">{medName(m.name, effLang)} · {m.time}</span>
              <Tag tone={m.status === 'taken' ? 'teal' : 'saffron'}>
                {m.status === 'taken' ? `${t('takenDone')}${m.taken_by === 'helper' ? ` · ${t('who_helper')}` : ''}` : t('pending')}
              </Tag>
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <H2>{t('latest')}</H2>
        <div className="mt-3 grid grid-cols-2 gap-3">
          <div className="rounded-2xl bg-ivory p-3 text-center">
            <p className="text-base font-bold text-ink-soft">{t('bp')}</p>
            <p className="text-4xl font-bold text-teal-dark">{bp ? `${bp.value}/${bp.value2}` : '–'}</p>
            <p className="text-base">{bp ? fmtTime(bp.timestamp, locale) : t('noReading')}</p>
          </div>
          <div className="rounded-2xl bg-ivory p-3 text-center">
            <p className="text-base font-bold text-ink-soft">{t('sugar')}</p>
            <p className="text-4xl font-bold text-teal-dark">{sugar ? sugar.value : '–'}</p>
            <p className="text-base">{sugar ? fmtTime(sugar.timestamp, locale) : t('noReading')}</p>
          </div>
        </div>
      </Card>

      <Card><H2>{t('bpChart')}</H2><Chart title={t('bpChart')} series={bpSeries(readings, t)} locale={locale} emptyText={t('noReadings')} /></Card>
      <Card><H2>{t('sugarChart')}</H2><Chart title={t('sugarChart')} series={sugarSeries(readings, t)} locale={locale} emptyText={t('noReadings')} /></Card>

      {assisted ? (
        <>
          <Assisted summary={summary} t={t} effLang={effLang} />
          <Btn variant="ghost" onClick={() => setAssisted(false)}>{t('closeAssisted')}</Btn>
        </>
      ) : (
        <Btn variant="accent" onClick={() => setAssisted(true)}>{t('assisted')}</Btn>
      )}
      <p className="text-base text-ink-soft">{t('demoMode')}</p>
    </Page>
  )
}
