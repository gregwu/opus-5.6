# Run desk agents on a local model (vLLM + Hermes Agent)

The research loop's roles (Scout, Quant, Skeptic, Coach) are plain prompts in `.claude/agents/`.
Claude Code runs them on Claude. This page runs them on a model served from your own GPU instead,
with [Hermes Agent](https://github.com/NousResearch/hermes-agent) as the agent tool. Hermes loads
`AGENTS.md` automatically. Everything that trades or tests (backtester, gate, paper loop, risk) is
plain Python and never needed an LLM.

Paper / research only. Nothing here can place an order.

## 1. Serve a model with vLLM

Tested on an NVIDIA GB10 (about 121 GB of shared memory) with vLLM v0.24.0 and
`nvidia/Qwen3.6-35B-A3B-NVFP4`:

```bash
docker run -d --name qwen-vllm --gpus all --ipc=host \
  -p 127.0.0.1:8000:8000 \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  -e HF_HOME=/root/.cache/huggingface \
  -e HF_TOKEN=<your Hugging Face token, only for the first download> \
  vllm/vllm-openai:v0.24.0 \
  --model nvidia/Qwen3.6-35B-A3B-NVFP4 \
  --host 0.0.0.0 --port 8000 \
  --gpu-memory-utilization 0.4 \
  --max-model-len 65536 --max-num-seqs 2 \
  --enable-auto-tool-choice --tool-call-parser qwen3_xml \
  --reasoning-parser qwen3
```

- **Tool calling is required.** Without `--enable-auto-tool-choice` and the right `--tool-call-parser`
  for the model, the agent cannot run commands.
- **Bind to 127.0.0.1.** The server has no authentication.
- **After the first download,** run with `-e HF_HUB_OFFLINE=1` instead of the token.
- **Loading takes a while.** The 21.8 GB checkpoint took about 4 minutes per shard (3 shards) on the
  machine above. Wait until this answers:

```bash
curl -s localhost:8000/v1/models     # lists the model id and max_model_len
docker logs -f qwen-vllm             # progress while loading
```

A different model works if vLLM can serve it with tool calling. `scripts/local_agent.sh` picks up
whatever the server lists (or set `VLLM_MODEL`).

## 2. Install Hermes Agent

Follow the Hermes install instructions so that `hermes --version` works. You don't need `hermes setup`
or `hermes model`: the script writes its own profile. Docker must be installed, because the agent's
tools run in a container.

## 3. Run a role

```bash
scripts/local_agent.sh quant "Implement rule X from the idea card, backtest it on data/SOXL_SOXX_1d.csv, log the trial"
scripts/local_agent.sh coach "Autopsy reports/paper_trades_SOXL.csv for today"
scripts/local_agent.sh path/to/prompt.md "any task"
```

Each run:

1. checks the vLLM server and reads its model name and context length
2. builds `desk-sandbox:py312` from `scripts/sandbox.Dockerfile` if missing (Python, pandas, numpy, scipy)
3. writes a Hermes profile in `~/.hermes-desk`, separate from your normal `~/.hermes`
4. copies the repo to a fresh temp folder **without** `.env*`, `.git`, `.venv`, `logs/` or paper state,
   and commits it as a git baseline
5. runs the role there, and saves the transcript next to the folder (`/tmp/desk-sandbox.XXXXXX.log`)
6. lists the files the agent changed, and **copies nothing back**

You review the diff (`git -C <sandbox> diff`) and copy what you want by hand. Never copy changes to
`risk/`, `.claude/settings.json`, `CLAUDE.md` or `AGENTS.md`; the script flags them if it sees them.
Old sandbox folders stay in `/tmp` until you delete them.

Settings via env vars: `VLLM_URL`, `VLLM_MODEL`, `HERMES_HOME`, `DESK_SANDBOX_IMAGE`, `MAX_TURNS`
(40), `MAX_TOKENS` (16000).

## The safety model

Hermes does not read `.claude/settings.json`, so the deny rules that protect `.env` and `risk/` in
Claude Code do not apply to it. The script replaces them with isolation:

| Risk | How it's contained |
|---|---|
| Reading secrets (`.env`, broker keys) | the agent works on a copy without `.env*`; its tools run in Docker and see only that copy at `/workspace`, not your home folder |
| Sending data out | the tool container runs with `--network=none` |
| Touching your systems | the profile loads no MCP servers (no database, no broker) and enables only the `terminal` and `file` toolsets |
| Editing `risk/` or the real repo | edits land in the copy; nothing is copied back automatically |

The model calls themselves go from Hermes on the host to vLLM on `127.0.0.1:8000`.

## Which roles fit a local model

A benchmark on 2026-12-23: the same Quant + Skeptic task (re-check trial 11, `soxx200`, and test whether
its edge is just lower exposure) on Qwen3.6-35B-A3B and on Claude.

| | Local Qwen3.6-35B-A3B | Claude |
|---|---|---|
| Practice t, net, time in market, max drawdown | 2.63 / +2727.37% / 73.97% / -80.56% | same |
| Constant-74% exposure t-stat | 3.19 | 3.18 |
| Found "the edge is just lower exposure" | yes | yes |
| Verdict | REJECTED | REJECTED |
| Time | 7 min (one agent, both roles) | about 3.5 min (two agents) |

The numbers it computed were right. Its write-up had mistakes (a wrong trade count in one table, a
garbled comparison), and it did only what was asked, where Claude's Skeptic added a random-timing
test and found three backtester bugs on its own. Hence:

| Role | Local model? |
|---|---|
| Quant | yes: the numbers come from code, and the Skeptic checks them |
| Coach | yes: reads one trade log, writes one journal entry |
| Skeptic | keep on Claude: a weak Skeptic defeats the desk's whole design |
| Scout | not as set up here: the sandbox has no network, so no web research |

One benchmark is not a guarantee. Re-run it when you change the model.

## Troubleshooting

- **`maximum context length is 65536 tokens. However, you requested 65536 output tokens`.** Hermes asks
  for the whole window as output unless `model.max_tokens` is set. The script sets it (16000).
- **"Context length exceeded: max compression attempts reached".** Same cause, or a prompt that is too big.
  Hermes's own prompt is about 80 KB (tool schemas plus skills index), so keep `--max-model-len` at
  32k or more.
- **`vLLM not answering`.** The server is still loading. Check `docker logs qwen-vllm`.
- **An agent container left running.** The script removes containers from its image that started during
  the run. Others: `docker ps --filter ancestor=desk-sandbox:py312`.

## Optional: Loyal 6GB on llama.cpp (port 8080)

`loyal-6gb.gguf` is a ternary GGUF that needs the patched llama.cpp build in
`~/llama.cpp-loyal` (vLLM and stock llama.cpp decode it wrongly). It was
benchmarked against Qwen on 2026-12-25 and **lost**: it reproduced the backtest
lines, but reported a wrong net return, never reached a verdict, and was
stopped after 55 minutes looping (Qwen: correct numbers in about 7 minutes;
Loyal decodes at about 17–21 tok/s against Qwen's ~76). It uses much less GPU
memory (about 10 GB). Qwen stays the default.

```bash
scripts/loyal/start.sh   # start, or restart if running; waits until /health is ok
scripts/loyal/stop.sh    # SIGTERM, then SIGKILL after 30s
VLLM_URL=http://127.0.0.1:8080/v1 VLLM_MODEL=loyal MODEL_CTX=65536 \
  scripts/local_agent.sh coach "..."
```

Log: `logs/loyal-server.log`. PID file: `logs/loyal-server.pid`. Overrides:
`LLAMA_DIR`, `LOYAL_MODEL`, `LOYAL_PORT`, `LOYAL_CTX`, `LOYAL_WAIT`.

## Web access for local agents (Scout)

`LOCAL_AGENT_WEB=1 scripts/local_agent.sh scout "..."` adds Hermes's `web_search` and `web_extract`, served by
the self-hosted Firecrawl at `FIRECRAWL_URL` (default `http://127.0.0.1:3002`). No Claude API and no paid key.

- The web calls run in the Hermes process. The agent's shell commands still run in the `--network=none` sandbox, without `.env`.
- Hermes's private-address block is pinned on (`HERMES_ALLOW_PRIVATE_URLS=false` plus `security.allow_private_urls: false`).
  `web_extract` refuses loopback, LAN and link-local URLs (tested 2026-12-25: 127.0.0.1:3000 and 192.168.1.1 were both blocked).
- Remaining gap: Firecrawl itself follows redirects and runs page JavaScript in its own browser container, which can
  reach the LAN. Closing that takes a firewall rule on Firecrawl's Docker network (needs sudo).
- `scripts/scout_weekly.sh` (the desk manager runs it Sunday 14:00 UTC) writes at most 3 cards. `scripts/apply_allowlist.py --role scout` copies back
  only NEW `ideas/<name>.md` cards that follow the template, cite a link and say "not tested" for every result field.
