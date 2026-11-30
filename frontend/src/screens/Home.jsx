import { medName } from '../i18n'
import { useApp } from '../state'
import { Banner, Btn, Caption, Card, H1, H2, LinkBtn, MicButton, Page, StatusLine, Tag, Toast } from '../components/ui'

export default function Home() {
  const { t, effLang, me, medicines, startVoice, takeMedicine, triggerEmergency, nav, caption, dueNow, config } = useApp()
  const name = me?.name?.trim()
  const pending = medicines.filter((m) => m.status === 'pending')

  return (
    <Page>
      <header className="flex items-start justify-between gap-3">
        <H1 className="text-teal-dark">{name ? t('hello', { name }) : t('helloNoName')}</H1>
        <Btn variant="ghost" className="!min-h-[64px] !px-4 text-lg" onClick={() => nav('pair')}>{t('familyView')}</Btn>
      </header>

      <StatusLine />
      <Toast />
      {dueNow && (
        <Banner>
          {t('timeFor', { name: medName(dueNow.name, effLang) })}{' '}
          <Btn variant="accent" className="mt-2 w-full" onClick={() => takeMedicine(dueNow.id)}>{t('taken')}</Btn>
        </Banner>
      )}

      <div className="py-2">
        <MicButton onClick={startVoice} label={t('tapSpeak')} />
        <p className="mt-4 text-center text-2xl font-bold text-teal-dark">{t('tapSpeak')}</p>
      </div>

      <Caption text={caption} />

      <Card>
        <H2>{t('todayMeds')}</H2>
        {medicines.length === 0 ? (
          <p className="mt-2">{t('noMeds')}</p>
        ) : (
          <ul className="mt-3 flex flex-col gap-3">
            {medicines.map((m) => (
              <li key={m.id} className="flex items-center justify-between gap-3 rounded-2xl bg-ivory px-4 py-3">
                <div>
                  <p className="text-xl font-bold">{medName(m.name, effLang)}</p>
                  <p className="text-lg text-ink-soft">{m.time}</p>
                </div>
                {m.status === 'taken' ? (
                  <Tag tone="teal">{t('takenDone')}</Tag>
                ) : (
                  <Btn variant="accent" onClick={() => takeMedicine(m.id)}>{t('taken')}</Btn>
                )}
              </li>
            ))}
          </ul>
        )}
        {medicines.length > 0 && pending.length === 0 && <p className="mt-3 font-bold text-teal-dark">{t('allDone')}</p>}
      </Card>

      <Btn variant="soft" onClick={() => nav('numbers')}>{t('myNumbers')}</Btn>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <LinkBtn variant="danger" href="tel:108" aria-label={t('call108')}>{t('call108')}</LinkBtn>
        <Btn variant="danger" onClick={() => triggerEmergency('button')}>{t('sos')}</Btn>
      </div>

      <footer className="mt-2 flex flex-col gap-1 text-base text-ink-soft">
        <p>{t('demoMode')}</p>
        <p>{config?.ai_replies ? t('aiOn') : t('aiOff')}</p>
        <p>{t('disclaimer')}</p>
        {me?.pairing_code && <p>{t('yourCode')}: <strong className="text-ink">{me.pairing_code}</strong></p>}
      </footer>
    </Page>
  )
}
