import { useApp } from './state'
import Caregiver from './screens/Caregiver'
import Emergency from './screens/Emergency'
import Home from './screens/Home'
import Numbers from './screens/Numbers'
import Onboarding from './screens/Onboarding'
import Pair from './screens/Pair'
import VoiceChat from './screens/VoiceChat'

export default function App() {
  const { role, onboarded, emergency, screen } = useApp()
  if (role === 'caregiver') return <Caregiver />
  if (screen === 'pair') return <Pair />
  if (!onboarded) return <Onboarding />
  if (emergency) return <Emergency />
  if (screen === 'voice') return <VoiceChat />
  if (screen === 'numbers') return <Numbers />
  return <Home />
}
