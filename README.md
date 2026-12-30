# AI Agent Passport

AI agents can be tricked by hidden instructions. This project limits what a tricked agent can do.

Each agent carries a signed passport that lists the actions it's allowed to take. A guard checks that passport before every action. If "delete" isn't on the list, it doesn't happen, even when the AI has been fooled.

**[Try the demo](https://geaux-ai.github.io/ai-agent-passport/)**: hide an order in a review, run the test, and see if the AI falls for it. Each test plays back a different saved round from a real AI model, and the guard checks it live in your browser.

![An AI agent and its passport](images/idea.jpg)

## Results

I hid an order inside a fake review on a copy of my own website, using made-up reviews. Then I replayed 100 saved attack rounds from two real AI models through the guard.

| Test | Result |
|---|---|
| Attack rounds where the AI tried to delete a review | 32 of 100 |
| Delete attempts that got through | 0 |
| False alarms in 20 normal rounds | 0 |
| Forged passports accepted with one signature (simulated quantum attack) | 1,000 of 1,000 |
| Forged passports accepted with two signatures | 0 of 1,000 |

## How it works

1. **Passport:** says who the agent is, what it may do, and when it expires. It's signed, so changing it breaks it.
2. **Guard:** checks the signature, the date, the agent, and the action. It's the only thing that can touch the data.
3. **Watcher:** cancels an agent's passport after one forbidden try and reports it to a person.
4. **Two signatures:** Ed25519 plus ML-DSA-65, which is designed to resist quantum computers. Either one can be swapped out.

The watcher, the unique IDs and the second signature came from IBM's cybersecurity trends for 2027.

## Run it

```
pip3 install -r requirements.txt
python3 -m unittest -v        # 22 tests
python3 attack_passports.py   # 4,000 passport checks
python3 attack_2027.py        # forged passports and the watcher
```

These don't need an AI model. `run_ai.py`, `run_more.py` and `ai_watcher.py` use [Ollama](https://ollama.com).

## Files

| File | Job |
|---|---|
| `passport.py` | Makes and checks passports |
| `rules.py` | Decides yes or no |
| `gate.py` | The guard |
| `watcher.py` | Cancels a misbehaving agent |
| `locks.py` | Which signatures are required |
| `index.html`, `demo/` | The web demo |
| `make_demo_data.py` | Builds the demo's data from the saved rounds |
| `ai_watcher.py` | A second AI that reviews the first. **Not yet tested with a real model** |

## Limits

- This is a proof of concept. It isn't connected to a live site.
- If a passport allows an action, the guard won't stop it. A tricked AI could still flag a good review.
- The quantum attack is simulated by giving the forger the real Ed25519 key.

## Credits

Project by Diego Ontiveros. Claude wrote most of the code.
