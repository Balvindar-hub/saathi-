import { useApp } from '../state'

const base =
  'inline-flex items-center justify-center gap-3 min-h-[64px] min-w-[64px] px-6 py-3 rounded-2xl text-xl font-bold text-center leading-snug ' +
  'transition-transform active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed'
const variants = {
  primary: 'bg-teal text-ivory hover:bg-teal-dark',
  accent: 'bg-saffron text-ink hover:brightness-95',
  soft: 'bg-teal-soft text-teal-dark border-2 border-teal hover:bg-ivory-deep',
  ghost: 'bg-transparent text-teal-dark border-2 border-teal hover:bg-teal-soft',
  danger: 'bg-alarm text-white hover:bg-alarm-dark',
  light: 'bg-ivory text-ink hover:bg-white',
  outlineLight: 'bg-transparent text-white border-4 border-white hover:bg-white/10',
}

export function Btn({ variant = 'primary', className = '', ...props }) {
  return <button type="button" className={`${base} ${variants[variant]} ${className}`} {...props} />
}

export function LinkBtn({ variant = 'primary', className = '', ...props }) {
  return <a className={`${base} ${variants[variant]} ${className}`} {...props} />
}

export function Page({ children, className = '' }) {
  return (
    <main className={`mx-auto flex min-h-dvh w-full max-w-xl flex-col gap-5 px-4 pb-[max(2rem,env(safe-area-inset-bottom))] pt-[max(1rem,env(safe-area-inset-top))] ${className}`}>
      {children}
    </main>
  )
}

export const H1 = ({ children, className = '' }) => (
  <h1 className={`text-[1.75rem] font-bold leading-9 ${className}`}>{children}</h1>
)
export const H2 = ({ children, className = '' }) => (
  <h2 className={`text-[1.5rem] font-bold leading-8 ${className}`}>{children}</h2>
)

export function Card({ children, className = '', ...rest }) {
  return <section className={`rounded-3xl border-2 border-ivory-deep bg-white p-4 ${className}`} {...rest}>{children}</section>
}

/** Every action gets a spoken confirmation AND this on-screen caption. */
export function Caption({ text }) {
  return (
    <p role="status" aria-live="polite" className={`min-h-[3.5rem] rounded-2xl bg-saffron-soft px-4 py-3 text-xl font-bold text-ink ${text ? '' : 'invisible'}`}>
      {text || '·'}
    </p>
  )
}

export function Tag({ children, tone = 'saffron' }) {
  const tones = {
    saffron: 'border-saffron-deep bg-saffron-soft text-ink',
    teal: 'border-teal bg-teal-soft text-teal-dark',
    light: 'border-white bg-white text-alarm-dark',
  }
  return <p className={`inline-block rounded-xl border-2 px-3 py-1 text-base font-bold ${tones[tone]}`}>{children}</p>
}

export function Banner({ children }) {
  return <p role="status" className="rounded-2xl border-2 border-saffron-deep bg-saffron-soft px-4 py-3 text-lg font-bold">{children}</p>
}

export function Toast() {
  const { toast } = useApp()
  if (!toast) return null
  return <Banner>{toast}</Banner>
}

export function MicIcon({ size = 96 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect x="23" y="8" width="18" height="32" rx="9" fill="currentColor" />
      <path d="M14 30a18 18 0 0 0 36 0" fill="none" stroke="currentColor" strokeWidth="5" strokeLinecap="round" />
      <path d="M32 48v9M24 57h16" stroke="currentColor" strokeWidth="5" strokeLinecap="round" />
    </svg>
  )
}

export function MicButton({ onClick, listening = false, size = 'h-56 w-56', label }) {
  return (
    <div className="relative mx-auto grid place-items-center">
      {listening && <span aria-hidden="true" className={`pulse-ring absolute rounded-full bg-saffron ${size}`} />}
      <button
        type="button" onClick={onClick} aria-label={label}
        className={`relative grid place-items-center rounded-full bg-teal text-ivory shadow-xl ring-8 ${listening ? 'ring-saffron' : 'ring-teal-soft'} hover:bg-teal-dark active:scale-[0.97] ${size}`}
      >
        <MicIcon size={listening ? 88 : 96} />
      </button>
    </div>
  )
}

export function NumberPad({ onDigit, onBack, extra }) {
  return (
    <div className="grid grid-cols-3 gap-3" role="group" aria-label="Number pad">
      {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((k) => (
        <Btn key={k} variant="soft" className="text-3xl" onClick={() => onDigit(k)}>{k}</Btn>
      ))}
      <Btn variant="ghost" aria-label="Delete last digit" onClick={onBack} className="text-3xl">←</Btn>
      <Btn variant="soft" className="text-3xl" onClick={() => onDigit('0')}>0</Btn>
      {extra || <span />}
    </div>
  )
}

export function StatusLine() {
  const { t, serverUp, queued } = useApp()
  if (serverUp && !queued) return null
  return (
    <Banner>
      {!serverUp && <span>{t('offline')}</span>}
      {queued > 0 && <span className="block">{queued} ✓ {t('offline')}</span>}
    </Banner>
  )
}

export function fmtTime(iso, locale) {
  if (!iso) return ''
  return new Date(iso).toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })
}
