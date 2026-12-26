# Night Shift

A small team of AI helpers that watches satellites at night and tells you which ones may come too close to something.

![A dotted Earth with satellites around it, and the three most important warnings](docs/screenshot.png)

## The problem
Space is full of satellites and old junk. Every day a public list warns when two things will pass close to each other. On one evening there were **2,448 warnings for just 45 satellites**. Nobody in a small team can read all that.

Night Shift reads the list, picks the ones that matter, and leaves the decision to a person.

## The team

| Who | What they do |
|---|---|
| Watcher | Picks the warnings that matter |
| Checker | Works out the distance again |
| Historian | Remembers earlier nights |
| Worrier (AI) | Says why you should care |
| Doubter (AI) | Says why it may be fine |
| Boss (AI) | Listens to both and decides |
| Guard | Stops the AI when it breaks a safety rule |
| Captain (AI) | Picks the three you should look at first |

The ones without "AI" are normal code. The AI can't change the safety rules, and it can't move a satellite.

The 45 satellites are real and come from 24 countries. Most were built by universities, and Hubble is there too. You can add more.

> This is a learning project. The public data is rough, so never use it to steer a real satellite.

## Results

> These numbers are from the first version of the crew, without the Worrier, Historian and Captain. The test has to be run again for the new crew.

I gave the AI 12 practice warnings where I knew the right answer.

| | Right |
|---|---|
| AI alone | 7 of 12 |
| AI with the safety rules | 12 of 12 |

All 5 mistakes were urgent warnings that the AI didn't take seriously enough. The second number is high because the test and the Guard use the same limits. The lesson is that the AI should not decide this alone.

## Try it
You need [Python](https://www.python.org/downloads/) 3.11 or newer and Windows. Open PowerShell in this folder and paste these lines.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

- **To look around,** double-click `start-example.cmd`. It shows a saved night and needs no key.
- **To run a real night,** copy `.env.example`, name the copy `.env`, put a free [Groq](https://console.groq.com) key in it, and double-click `start.cmd`.

Then open http://localhost:4330.

## Is it finished?
The app works. What is left:
- Run the test again with the new, bigger team.
- Let someone who works with satellites look at it.

More for developers is in [docs/DETAILS.md](docs/DETAILS.md).

Warnings and orbits come from [CelesTrak](https://celestrak.org/SOCRATES/) by Dr. T.S. Kelso. Built in December 2026 with help from Claude.
