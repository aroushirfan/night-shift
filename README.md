# Night Shift

A small AI crew that reads real satellite close-pass warnings overnight and tells a human which ones to look at.

![The control room, with a dotted Earth, a ring of warnings and the crew's notes](docs/screenshot.png)

On the evening of 25 December 2026 the public list had 2,448 upcoming close passes for just 45 satellites. A small team cannot read that every day. Night Shift picks the ones that matter, checks them again, argues about them, and leaves the decision to a person.

It watches 45 real satellites from 24 countries. Most are small ones built by universities, and a few are famous, like Hubble. You can add others on the page.

> A learning project. The public data is rough and the crash chance is a worst case. Never use this to steer a real satellite.

## The crew

```mermaid
flowchart LR
  W[Watcher<br>code] -->|worth a look| C[Checker<br>code]
  W -->|tiny| G[Guard<br>code]
  C --> H[Historian<br>code]
  H --> R[Worrier<br>AI]
  R --> D[Doubter<br>AI]
  D <-->|four tools| T[(past nights, data error,<br>2,000 tries, who can steer)]
  D --> B[Boss<br>AI]
  B --> G
  H -->|not read by the AI| G
  G --> K[Captain<br>AI]
  K --> P((Human))
```

| Who | Job |
|---|---|
| Watcher | Picks the warnings that matter |
| Checker | Works out the distance again from the newest orbits, and tries 2,000 times where the two could really pass |
| Historian | Remembers the same pass from earlier nights, and says if it came closer |
| Worrier | Makes the best honest case for paying attention |
| Doubter | Answers the Worrier, and uses tools to test the worry |
| Boss | Hears both, then picks wake, watch or let go |
| Guard | Enforces the limits. The AI cannot change them |
| Captain | Sees the whole night at once and picks the three to look at first |

The AI crew argues about the six passes with the most points. The rules decide the rest alone, so a night needs about 25 AI calls however many satellites there are.

## How the top three are chosen

Every pass gets 0 to 100 points from plain code. It counts how big the chance is, how soon it happens, whether our own maths agrees, whether the other object can steer, and whether the pass came closer since last time. The Captain may only choose among passes that are equally urgent, and the one with the most points always stays in.

## Safety rules

- A serious warning (worst case above 1 in 10,000) within 48 hours always reaches the human.
- One exception. If newer orbits put the two objects far apart, it drops to "keep watching". It can never drop to "let it go".
- Every number the AI writes must already be in the facts, or its text is thrown away.
- Text that tells someone to move a satellite is thrown away.
- The AI has four tools and all of them only read.
- There is a nightly limit on AI calls. If the AI is down, the rules still give an answer.
- The app listens only on this computer and refuses requests from other websites.

The limits are based on [NASA CARA's risk levels](https://www.nasa.gov/cara/). NASA uses precise data. This project only has the public worst case, so it is more careful and wakes the human more often.

## Results

> These numbers are from the first version of the crew, without the Worrier, Historian and Captain. The exam has to be run again for the new crew.

**AI exam.** Twelve made-up warnings where the allowed answers are known beforehand.

| | Right |
|---|---|
| AI alone | 7 of 12 |
| AI with the safety rules | 12 of 12 |

All five mistakes were urgent warnings that the AI wanted to only "keep watching". The second score is expected, because the exam is marked by the same limits the Guard enforces. The point is the gap between the two. The AI should not make this decision alone. These cases had no second distance check, which may have made the AI less sure. The exam is small and was run once.

**One real night.** The crew read 10 warnings with 30 AI calls and no failed steps. The Guard changed 1 answer, where the AI wanted to only watch an urgent one.

**The distance maths.** For 14 real warnings, 5 used the same orbit data as CelesTrak, and all 5 distances matched to three decimals. For the other 9, newer orbits were available. One warning changed from 0.36 km to 221 km, so it was probably out of date.

## Run it

Needs Python 3.11 or newer.

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

- **Saved example:** double-click `start-example.cmd`. No key, database or internet needed.
- **Real nights:** copy `.env.example` to `.env`, add a free [Groq](https://console.groq.com) key, then double-click `start.cmd`.
- **A night without AI:** `.venv\Scripts\python -m nightshift.night --no-ai`. The rules decide alone.
- **Tests:** `.venv\Scripts\python -m pytest`
- **AI exam:** `.venv\Scripts\python evals/exam.py`

PostgreSQL runs from inside the project, so there is nothing to install. Set `DATABASE_URL` to use your own.

## Built with

Python, LangGraph, FastAPI, PostgreSQL, sgp4, gpt-oss-120b on Groq, and plain JavaScript with a canvas globe.

## Privacy and credits

Only public satellite facts are sent to the AI service. There are no accounts and no personal data.

Close passes and orbits come from [CelesTrak](https://celestrak.org/SOCRATES/) by Dr. T.S. Kelso. The app follows its [usage policy](https://celestrak.org/usage-policy.php). It downloads once per update, keeps a copy, and stops on any error. Land shapes are from Natural Earth. Fonts are Doto, Onest and Martian Mono from Google Fonts.

Built with help from Claude. [docs/GUIDE.md](docs/GUIDE.md) explains how everything works.
