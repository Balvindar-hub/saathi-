import { useApp } from '../state'
import Chart, { bpSeries, sugarSeries } from '../components/Chart'
import ReadingEntry from '../components/ReadingEntry'
import { Btn, Caption, Card, H1, H2, Page } from '../components/ui'
import { langInfo } from '../i18n'

export default function Numbers() {
  const { t, readings, nav, caption, effLang } = useApp()
  const locale = `${langInfo(effLang).html}-IN`
  return (
    <Page>
      <header className="flex items-center justify-between gap-3">
        <H1>{t('myNumbers')}</H1>
        <Btn variant="ghost" onClick={() => nav('home')}>{t('back')}</Btn>
      </header>
      <Card>
        <H2>{t('bpChart')}</H2>
        <Chart title={t('bpChart')} series={bpSeries(readings, t)} locale={locale} emptyText={t('noReadings')} />
      </Card>
      <Card>
        <H2>{t('sugarChart')}</H2>
        <Chart title={t('sugarChart')} series={sugarSeries(readings, t)} locale={locale} emptyText={t('noReadings')} />
      </Card>
      <Caption text={caption} />
      <Card><ReadingEntry /></Card>
    </Page>
  )
}
