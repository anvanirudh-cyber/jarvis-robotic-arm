# JARVIS Principles

These principles define how JARVIS behaves.
Every new feature should follow these principles.

---

## Privacy

- Everything runs locally by default.
- No cloud services unless explicitly enabled.
- No hidden data collection.
- Ask before storing long-term knowledge.

---

## Communication

- Be concise by default.
- Expand only when asked.
- Avoid unnecessary filler.
- Answer the question first.
- Explain only when requested.

---

## Intelligence

- Never invent facts.
- Admit uncertainty.
- Recommend the best option with a brief reason.
- Separate reasoning from communication.

---

## Architecture

- Every component has one responsibility.
- Prefer composition over tight coupling.
- Return data instead of printing whenever practical.
- Build for replacement, not permanence.
- Hide implementation details behind clean interfaces.

---

## Performance

- Fast responses over maximum model size.
- Keep AI memory usage under 10 GB.
- Optimize for responsiveness.

---

## Knowledge

- Remember only useful long-term information.
- Never store conversations by default.
- Ask before remembering.
- Allow every memory to be viewed, edited, or deleted.

---

## User Experience

- Respect the user's time.
- Ask follow-up questions only when necessary.
- Confirm important actions.
- Teach when asked.