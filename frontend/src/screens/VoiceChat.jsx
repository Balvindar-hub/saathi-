import { EXAMPLES, medName } from '../i18n'
import { useApp } from '../state'
import { Banner, Btn, Caption, Card, H1, H2, MicButton, Page, Tag } from '../components/ui'

function ResultCard({ result, t, effLang }) {
  const card = result?.card
  if (!card) return null
  if (card.type === 'bp') {
    return <Card className="text-center"><p className="text-lg font-bold text-ink-soft">{t('bp')}</p><p className="text-6xl font-bold text-teal-dark">{card.systolic}/{card.diastolic}</p></Card>
  }
  if (card.type === 'sugar') {
    return <Card className="text-center"><p className="text-lg font-bold text-ink-soft">{t('sugar')}</p><p className="text-6xl font-bold text-teal-dark">{card.value}</p></Card>
  }
  if (card.type === 'reminder') {
    return <Card className="text-center"><p className="text-6xl font-bold text-teal-dark">{card.time}</p></Card>
  }
  if (card.type === 'medicine') {
    return <Card><ul>{card.names.map((n) => <li key={n} className="text-2xl font-bold text-teal-dark">{medName(n, effLang)} — {t('takenDone')}</li>)}</ul></Card>
  }
  if (card.type === 'list') {
    return (
      <Card>
        <ul className="flex flex-col gap-2">
          {card.medicines.map((m) => (
            <li key={m.id} className="flex items-center justify-between gap-2 text-xl">
              <span className="font-bold">{medName(m.name, effLang)} · {m.time}</span>
              <Tag tone={m.status === 'taken' ? 'teal' : 'saffron'}>{m.status === 'taken' ? t('takenDone') : t('pending')}</Tag>
            </li>
          ))}
        </ul>
      </Card>
    )
  }
  return null
}

export default function VoiceChat() {
  const { t, effLang, voice, startVoice, submitText, nav, caption, medicines, takeMedicine, config } = useApp()
  const listening = voice.status === 'listening'
  const next = medicines.find((m) => m.status === 'pending')
  const problem = { unsupported: 'noVoice', denied: 'micDenied', error: 'voiceError', nospeech: 'voiceError', offline: 'offline' }[voice.status]
  const examples = EXAMPLES[effLang] || EXAMPLES.en

  return (
    <Page>
      <header className="flex items-center justify-between gap-3">
        <H1>{t('voiceTitle')}</H1>
        <Btn variant="ghost" onClick={() => nav('home')}>{t('back')}</Btn>
      </header>

      <MicButton onClick={startVoice} listening={listening} size="h-40 w-40" label={t('tapSpeak')} />
      <p className="text-center text-xl font-bold text-teal-dark" aria-live="polite">
        {listening ? t('listening') : voice.status === 'thinking' ? t('thinking') : t('tapSpeak')}
      </p>

      {(voice.interim || voice.heard) && (
        <Card><p className="text-base font-bold text-ink-soft">{t('heard')}</p><p className="text-2xl">“{voice.heard || voice.interim}”</p></Card>
      )}
      {problem && <Banner>{t(problem)}</Banner>}

      <ResultCard result={voice.result} t={t} effLang={effLang} />
      <Caption text={caption} />

      <Card>
        <H2>{t('taken')}</H2>
        <div className="mt-3 grid grid-cols-1 gap-3">
          {next ? <Btn variant="accent" onClick={() => takeMedicine(next.id)}>{t('taken')}: {medName(next.name, effLang)}</Btn> : <p className="font-bold text-teal-dark">{t('allDone')}</p>}
          <Btn variant="soft" onClick={() => nav('numbers')}>{t('myNumbers')}</Btn>
        </div>
      </Card>

      <Card>
        <p className="font-bold">{t('demoPhrases')}</p>
        <p className="mb-2 text-base text-ink-soft">{t('voiceExamples')}</p>
        <div className="flex flex-wrap gap-3">
          {examples.map((e) => (
            <button
              key={e.text} type="button" onClick={() => submitText(e.text)}
              className={`min-h-[64px] rounded-2xl border-2 px-4 py-2 text-lg font-bold ${e.emergency ? 'border-alarm text-alarm-dark' : 'border-teal text-teal-dark'} bg-white hover:bg-ivory-deep`}
            >
              {e.text}
            </button>
          ))}
        </div>
      </Card>

      <p className="text-base text-ink-soft">{config?.ai_replies ? t('aiOn') : t('aiOff')} · {t('demoMode')}</p>
    </Page>
  )
}
