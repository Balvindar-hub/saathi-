// Browser Web Speech API wrappers (speech-to-text and text-to-speech). Both are optional:
// when unsupported the app keeps working through its big buttons.
import { langInfo } from './i18n'

const Recognition = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null
export const supportsSTT = () => Boolean(Recognition)
export const supportsTTS = () => typeof window !== 'undefined' && 'speechSynthesis' in window

export function listen(langCode, { onInterim, onFinal, onError, onEnd }) {
  if (!Recognition) { onError && onError('unsupported'); return { stop() {} } }
  const rec = new Recognition()
  rec.lang = langInfo(langCode).stt
  rec.interimResults = true
  rec.continuous = false
  rec.maxAlternatives = 1
  let finalText = ''
  rec.onresult = (e) => {
    let interim = ''
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i]
      if (r.isFinal) finalText += r[0].transcript
      else interim += r[0].transcript
    }
    onInterim && onInterim((finalText + ' ' + interim).trim())
  }
  rec.onerror = (e) => onError && onError(e.error || 'error')
  rec.onend = () => { onEnd && onEnd(finalText.trim()); if (finalText.trim() && onFinal) onFinal(finalText.trim()) }
  try { rec.start() } catch (e) { onError && onError('error') }
  return { stop: () => { try { rec.stop() } catch { /* already stopped */ } } }
}

let voicesCache = []
const loadVoices = () => { if (supportsTTS()) voicesCache = window.speechSynthesis.getVoices() }
if (supportsTTS()) { loadVoices(); window.speechSynthesis.onvoiceschanged = loadVoices }

function pickVoice(tag) {
  const base = tag.split('-')[0]
  return (
    voicesCache.find((v) => v.lang.replace('_', '-').toLowerCase() === tag.toLowerCase()) ||
    voicesCache.find((v) => v.lang.toLowerCase().startsWith(base)) ||
    // Marathi voices are rare: Hindi voices read Devanagari acceptably
    (base === 'mr' ? voicesCache.find((v) => v.lang.toLowerCase().startsWith('hi')) : null) ||
    null
  )
}

export function stopSpeaking() { if (supportsTTS()) window.speechSynthesis.cancel() }

export function speak(text, langCode) {
  if (!supportsTTS() || !text) return
  try {
    window.speechSynthesis.cancel()
    const info = langInfo(langCode)
    const u = new SpeechSynthesisUtterance(text)
    u.lang = info.tts
    const voice = pickVoice(info.tts)
    if (voice) u.voice = voice
    u.rate = 0.9 // a little slower for elderly listeners
    window.speechSynthesis.speak(u)
  } catch { /* speech is a nicety: the on-screen caption always shows the same words */ }
}
