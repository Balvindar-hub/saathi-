# Saathi · साथी

**A voice-first health companion for elderly people who think in their mother tongue** (Hindi, Marathi, Hinglish, English).

> *The patient only needs to talk. If they cannot, someone nearby can help.*

**Demo prototype. Saathi is a support tool, not a doctor.** Free and open-source tools only, no paid APIs, no secret keys.

## Run it (one command, no `.env`)

```bash
docker compose up --build
```

- App: <http://localhost:3000> (shows the Saathi language picker)
- API: <http://localhost:8000/health>
- Data: SQLite in `./data` (mounted volume, auto-created and seeded on first start)

Local dev without Docker: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload` and `cd frontend && npm install && npm run dev`.
Tests: `cd backend && pytest`.

Use **Chrome or Edge** for speech recognition (Web Speech API). Other browsers still work through the big buttons and the "Demo: tap a phrase" chips.

## Acceptance tests

| # | Do this | Expect |
|---|---------|--------|
| 1 | Pick **Marathi**, finish onboarding, tap the mic and say "mi goli ghetli" (or tap that demo chip) | The nearest due medicine is marked taken; Marathi spoken and written confirmation |
| 2 | Say "BP 150 by 95" | Reading saved. Open the family view in a second tab (pair with the code on the patient Home screen): it appears within 3 s (WebSocket push, 3 s polling fallback) |
| 3 | Say "seene mein dard" | Emergency screen; the family tab shows it live; a second trigger (button or phrase) creates **no** duplicate alert |
| 4 | Ignore the check-in for 60 s | An "unresponsive" alert appears, labelled SIMULATED, then "Are you awake?" prompts every 60 s |
| 5 | Deny the mic or switch the network off | Taken / BP / sugar / SOS / Call 108 buttons still work; offline actions queue on the phone and sync later |
| 6 | Fresh clone, no `.env`, `docker compose up --build` | Language picker on <http://localhost:3000> |

## Assumptions

- One patient per install (single-user prototype). The "role toggle" is a pairing code (shown on the patient Home screen) typed on a number pad.
- Timezone defaults to IST (`TZ_OFFSET_MINUTES=330`); the browser also sends its own offset.
- Voice numbers must be digits (browsers return digits for "150 by 95"); spoken number-words are only supported for reminder times.
- Hinglish uses `hi-IN` recognition and `en-IN` speech output (Roman text).
- Reminders fire (spoken + on-screen) **only while the app is open**. Background push is on the roadmap.
- UI translations were written for this prototype and need native-speaker review.
- Not included in this MVP: the optional Vosk / whisper.cpp / Piper fallbacks (speech needs the browser APIs; big buttons cover the rest).
- "I'm OK" on the emergency screen closes the emergency and tells the family. "I'm awake" only answers the check-in and keeps it open.

## How emergencies work (SIMULATED)

1. Trigger: red button, or deterministic regexes (`backend/app/safety.py`) over English, Hindi, Hinglish and Marathi phrases. Checked **before** intent parsing and before any AI text. An LLM never decides.
2. One active emergency at a time: a lock plus a database partial unique index. A second trigger only increments a counter.
3. The priority-1 contact gets an alert record at once. Without a caregiver acknowledgement, every 30 s the **next** contact is alerted (wrapping around).
4. No patient response for 60 s: one "unresponsive" alert to all contacts, then "Are you awake?" every 60 s.
5. Every alert is stored `simulated=true, delivery="not_verified"` and labelled in the UI. Delivery is never claimed.

## Architecture

```mermaid
flowchart LR
  subgraph Browser["React + Vite PWA (port 3000)"]
    UI["Big-button UI<br/>hi / mr / Hinglish / en"] --> STT["Web Speech API<br/>speech-to-text"]
    UI --> TTS["speechSynthesis<br/>text-to-speech"]
    UI --> SW["Service worker<br/>offline shell + outbox"]
  end
  Browser -- "REST + WebSocket via nginx /api" --> API
  subgraph Backend["FastAPI (port 8000)"]
    API["Endpoints"] --> SAFE["safety.py<br/>emergency regex"]
    SAFE --> INTENT["intent.py<br/>4-language rules"]
    API --> EM["emergency.py<br/>state machine + dedupe"]
    EM --> WS["WebSocket hub<br/>/caregiver/live"]
    API --> DB[("SQLite<br/>./data volume")]
    INTENT -.optional, wording only.-> LLM["Ollama (local)"]
  end
  WS -- live alerts --> Family["Caregiver view<br/>same app, pairing code"]
```

## Optional features (all off by default)

- `OLLAMA_URL=http://host.docker.internal:11434` makes replies friendlier (validated JSON, wording only, never for emergencies). Unset or unreachable: template replies and the label "AI replies: off (demo mode)".
- `WHATSAPP_NUMBER=91XXXXXXXXXX` adds a `wa.me` link on the emergency screen that the person taps to send themselves. Unset: "WhatsApp number: not set".

## What is and isn't connected (prototype transparency)

- Emergency services: NOT connected to real 108/112 or hospitals. Today the caregiver gets a live in-app alert (WebSocket) labelled 'Simulated' in demo mode, plus an optional tap-to-send WhatsApp link the person sends themselves. We do not claim automatic delivery. The patient has a one-tap 'Call 108' button.
- Data storage: local SQLite in a Docker volume. NOT production-ready: no authentication, no encryption at rest, no verified patient identity. Production needs a secure database, login, patient identity management and long-term health records.
- Prescription reading: NOT built in this MVP; manual entry works today.
- Saathi is a support tool, not a doctor. It never diagnoses or changes doses.

## Roadmap (out of scope today)

Government schemes (Ayushman Bharat and others), nearby clinics, prescription photo reading, clinic/hospital dashboard, partner integrations, real 108 / WhatsApp integration, background push reminders, Tamil / Bengali / Telugu, Vosk / whisper.cpp / Piper offline speech, authentication and encryption.
