import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { NetError, flushOutbox, get, openLive, outboxSize, post, postQueued } from './api'
import { langInfo, makeT, medName } from './i18n'
import { listen, speak, stopSpeaking, supportsSTT } from './speech'

const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

const store = {
  get(key, fallback = null) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v) } catch { return fallback }
  },
  set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)) } catch { /* blocked storage: app still works */ } },
}
const todayKey = () => new Date().toDateString()
const hhmmNow = () => { const d = new Date(); return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` }

export function AppProvider({ children }) {
  const [lang, setLangState] = useState(() => store.get('saathi.lang'))
  const [role, setRoleState] = useState(() => store.get('saathi.role', 'patient'))
  const [onboarded, setOnboarded] = useState(() => store.get('saathi.onboarded', false))
  const [screen, setScreen] = useState('home')
  const [me, setMe] = useState(() => store.get('saathi.me'))
  const [medicines, setMedicines] = useState(() => {
    const cached = store.get('saathi.meds')
    if (!cached) return []
    return cached.day === todayKey() ? cached.list : cached.list.map((m) => ({ ...m, status: 'pending' }))
  })
  const [readings, setReadings] = useState(() => store.get('saathi.readings', []))
  const [summary, setSummary] = useState(null)
  const [emergency, setEmergency] = useState(null)
  const [resolved, setResolved] = useState(null)
  const [config, setConfig] = useState(() => store.get('saathi.config', {}))
  const [serverUp, setServerUp] = useState(true)
  const [liveUp, setLiveUp] = useState(false)
  const [queued, setQueued] = useState(outboxSize())
  const [caption, setCaption] = useState('')
  const [toast, setToast] = useState('')
  const [voice, setVoice] = useState({ status: 'idle' })
  const [dueNow, setDueNow] = useState(null)

  const effLang = lang || 'hi'
  const t = useMemo(() => makeT(effLang), [effLang])
  const emergencyRef = useRef(null)
  const listenRef = useRef(null)
  const firedRef = useRef(new Set())
  emergencyRef.current = emergency

  // ---- persistence -----------------------------------------------------------------------
  useEffect(() => { document.documentElement.lang = langInfo(effLang).html }, [effLang])
  useEffect(() => { store.set('saathi.meds', { day: todayKey(), list: medicines }) }, [medicines])
  useEffect(() => { store.set('saathi.readings', readings) }, [readings])
  useEffect(() => { if (!toast) return undefined; const id = setTimeout(() => setToast(''), 7000); return () => clearTimeout(id) }, [toast])

  const setLang = (code) => { setLangState(code); store.set('saathi.lang', code) }
  const setRole = (r) => { setRoleState(r); store.set('saathi.role', r); setScreen('home') }
  const nav = (s) => { stopSpeaking(); listenRef.current?.stop(); setScreen(s) }
  const say = useCallback((text) => { setCaption(text); speak(text, effLang) }, [effLang])

  // ---- loading ---------------------------------------------------------------------------
  const refreshPatient = useCallback(async () => {
    try {
      const [m, r] = await Promise.all([get('/medicines'), get('/readings?days=7')])
      setMedicines(m); setReadings(r); setServerUp(true)
    } catch (e) { if (e instanceof NetError) setServerUp(false) }
  }, [])

  const refreshSummary = useCallback(async () => {
    try {
      const s = await get('/caregiver/summary')
      setSummary(s); setEmergency(s.emergency); setResolved(s.last_resolved); setServerUp(true)
    } catch (e) { if (e instanceof NetError) setServerUp(false) }
  }, [])

  const pollEmergency = useCallback(async () => {
    try {
      const { emergency: server } = await get('/emergency/current')
      setServerUp(true)
      const prev = emergencyRef.current
      if (server) setEmergency(server)
      else if (prev && !prev.local) { setEmergency(null); setToast(makeT(effLang)('okThanks')) }
    } catch (e) { if (e instanceof NetError) setServerUp(false) }
  }, [effLang])

  useEffect(() => {
    get('/config').then((c) => { setConfig(c); store.set('saathi.config', c) }).catch(() => {})
    get('/me').then((m) => { setMe(m); store.set('saathi.me', m) }).catch(() => {})
  }, [onboarded])

  // fast poll (emergency / caregiver summary) + slower poll of patient data; both flush the offline outbox
  useEffect(() => {
    let stopped = false
    const fast = async () => {
      if (stopped) return
      await flushOutbox().catch(() => 0)
      setQueued(outboxSize())
      if (role === 'caregiver') await refreshSummary()
      else if (onboarded) await pollEmergency()
    }
    const slow = () => { if (role === 'patient' && onboarded) refreshPatient() }
    fast(); slow()
    const a = setInterval(fast, 3000)
    const b = setInterval(slow, 15000)
    const online = () => { fast(); slow() }
    window.addEventListener('online', online)
    return () => { stopped = true; clearInterval(a); clearInterval(b); window.removeEventListener('online', online) }
  }, [role, onboarded, refreshSummary, pollEmergency, refreshPatient])

  // live WebSocket (instant updates; polling above is the fallback)
  const liveHandler = useRef(() => {})
  liveHandler.current = (msg) => {
    if (msg.type === 'hello') { if (msg.emergency) setEmergency(msg.emergency); return }
    if (msg.type === 'emergency_resolved') {
      setEmergency(null); setResolved(msg.emergency)
      if (role === 'patient') setToast(t('okThanks')); else refreshSummary()
      return
    }
    if (msg.emergency) setEmergency(msg.emergency)
    if (msg.type === 'awake_check' && role === 'patient') speak(t('areYouAwake'), effLang)
    if (msg.type === 'emergency_started' && role === 'caregiver') speak(t('liveEmergency'), effLang)
    if (msg.type === 'data_changed') { if (role === 'caregiver') refreshSummary(); else refreshPatient() }
  }
  useEffect(() => {
    if (role === 'patient' && !onboarded) return undefined
    return openLive(role, (m) => liveHandler.current(m), setLiveUp)
  }, [role, onboarded])

  // medicine reminders (only fire while the app is open; see README)
  useEffect(() => {
    if (role !== 'patient' || !onboarded) return undefined
    const check = () => {
      const now = hhmmNow()
      const due = medicines.find((m) => m.status === 'pending' && m.time === now)
      const key = due && `${todayKey()}-${due.id}-${now}`
      if (due && !firedRef.current.has(key)) {
        firedRef.current.add(key)
        setDueNow(due)
        speak(t('timeFor', { name: medName(due.name, effLang) }), effLang)
      }
    }
    check()
    const id = setInterval(check, 15000)
    return () => clearInterval(id)
  }, [medicines, role, onboarded, effLang, t])

  // ---- onboarding / pairing --------------------------------------------------------------
  const chooseLanguage = (code) => { setLang(code); speak(makeT(code)('tagline'), code) }

  const finishOnboarding = async ({ name, contacts }) => {
    const body = { language: effLang, name, contacts }
    const r = await postQueued('/onboarding', body)
    const next = r.data || { ...body, onboarded: true, pairing_code: null }
    setMe(next); store.set('saathi.me', next)
    setOnboarded(true); store.set('saathi.onboarded', true)
    setQueued(outboxSize()); setScreen('home')
  }

  const pairWith = async (code) => {
    try {
      await post('/pair', { code })
      const m = await get('/me')
      setMe(m); setLang(m.language || lang || 'hi')
      setRoleState('caregiver'); store.set('saathi.role', 'caregiver'); setScreen('home')
      return true
    } catch { return false }
  }

  // ---- medicines & readings (work offline through the outbox) -----------------------------
  const takeMedicine = async (id, by = 'patient') => {
    setMedicines((ms) => ms.map((m) => (m.id === id ? { ...m, status: 'taken', taken_at: new Date().toISOString() } : m)))
    setDueNow(null)
    try {
      const r = await postQueued('/medicine/take', { medicine_id: id, by })
      if (r.queued) { setQueued(outboxSize()); setToast(t('offline')) } else setMedicines(r.data.medicines)
      say(t('savedTaken'))
      if (role === 'caregiver') refreshSummary()
    } catch { refreshPatient() }
  }

  const saveReading = async (kind, a, b, by = 'patient') => {
    const body = { type: kind, value: a, value2: kind === 'bp' ? b : null, logged_by: by }
    const optimistic = { ...body, id: `local-${Date.now()}`, timestamp: new Date().toISOString() }
    setReadings((rs) => [...rs, optimistic])
    try {
      const r = await postQueued('/readings', body)
      if (r.queued) { setQueued(outboxSize()); setToast(t('offline')) }
      say(kind === 'bp' ? t('savedBp', { a, b }) : t('savedSugar', { v: a }))
      if (role === 'caregiver') refreshSummary(); else if (!r.queued) refreshPatient()
      return true
    } catch {
      setReadings((rs) => rs.filter((x) => x.id !== optimistic.id))
      return false
    }
  }

  const addMedicine = async (name, time) => {
    try { await post('/medicines', { name, time }); refreshSummary(); return true } catch { return false }
  }
  const loadSample = async () => { try { await post('/demo/sample-readings'); refreshSummary() } catch { /* offline */ } }

  // ---- voice -----------------------------------------------------------------------------
  const submitText = useCallback(async (text) => {
    setVoice({ status: 'thinking', heard: text })
    try {
      const res = await post('/voice/intent', { text, language: effLang })
      setServerUp(true)
      setVoice({ status: 'done', heard: text, result: res })
      setCaption(res.caption)
      speak(res.speak, effLang)
      if (res.emergency) setEmergency(res.emergency)
      else refreshPatient()
    } catch (e) {
      setVoice({ status: e instanceof NetError ? 'offline' : 'error', heard: text })
    }
  }, [effLang, refreshPatient])

  const startVoice = () => {
    stopSpeaking(); listenRef.current?.stop(); setScreen('voice')
    if (!supportsSTT()) { setVoice({ status: 'unsupported' }); return }
    setVoice({ status: 'listening', heard: '', interim: '' })
    listenRef.current = listen(effLang, {
      onInterim: (txt) => setVoice((v) => ({ ...v, interim: txt })),
      onFinal: (txt) => submitText(txt),
      onError: (code) => {
        if (code === 'aborted') return
        setVoice({ status: code === 'not-allowed' || code === 'service-not-allowed' ? 'denied' : code === 'no-speech' ? 'nospeech' : 'error' })
      },
      onEnd: (txt) => { if (!txt) setVoice((v) => (v.status === 'listening' ? { status: 'nospeech' } : v)) },
    })
  }

  // ---- emergency -------------------------------------------------------------------------
  const triggerEmergency = async (source = 'button') => {
    try {
      const r = await post('/emergency/start', { source })
      setEmergency(r.emergency); setServerUp(true)
    } catch {
      // Honest offline behaviour: show the screen and the 108 button, but never pretend anything was sent
      setEmergency({ local: true, id: null, status: 'active', alerts: [], simulated: true, started_at: new Date().toISOString() })
      speak(t('serverDown'), effLang)
    }
  }

  const patientOk = async () => {
    const em = emergencyRef.current
    if (em && !em.local) {
      try { await post('/emergency/resolve', { by: 'patient', emergency_id: em.id }) } catch { setToast(t('serverDown')); return }
    }
    setEmergency(null); setToast(t('okThanks')); speak(t('okThanks'), effLang); setScreen('home')
  }

  const patientAwake = async () => {
    const em = emergencyRef.current
    if (!em || em.local) return
    try { const r = await post('/emergency/ack', { by: 'patient', emergency_id: em.id }); if (r.emergency) setEmergency(r.emergency) } catch { /* poll will catch up */ }
  }

  const caregiverAck = async () => {
    const em = emergencyRef.current
    if (!em) return
    try { await post('/emergency/ack', { by: 'caregiver', emergency_id: em.id }); refreshSummary() } catch { /* retry on next poll */ }
  }
  const caregiverResolve = async (by = 'caregiver') => {
    const em = emergencyRef.current
    if (!em) return
    try { await post('/emergency/resolve', { by, emergency_id: em.id }); refreshSummary() } catch { /* retry on next poll */ }
  }

  const value = {
    lang, effLang, t, role, onboarded, screen, me, medicines, readings, summary, emergency, resolved, config,
    serverUp, liveUp, queued, caption, toast, voice, dueNow,
    nav, setRole, say, setToast, setDueNow, setResolved,
    chooseLanguage, finishOnboarding, pairWith,
    takeMedicine, saveReading, addMedicine, loadSample,
    startVoice, submitText,
    triggerEmergency, patientOk, patientAwake, caregiverAck, caregiverResolve,
    refreshSummary,
  }
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
