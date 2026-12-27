# Trying Qwen4-35B-A3B on the desk

The desk runs `nvidia/Qwen3.6-35B-A3B-NVFP4` on vLLM (`~/vllm/docker-compose.yml`). Qwen4-35B-A3B (Dec 4, 2026, Apache 2.0)
is the same size class (35B, 3B active) and may handle agent work better. It is untested on this desk, and it needs
twice the memory. These steps measure it on the desk's own work before anything changes for good.

| | Qwen3.6 (now) | Qwen4 (this file) |
|---|---|---|
| Checkpoint | `nvidia/Qwen3.6-35B-A3B-NVFP4`, 22 GB | `nvidia/Qwen4-35B-A3B-NVFP4`, 46.9 GB |
| vLLM image | `vllm/vllm-openai:latest` | `vllm/vllm-openai:qwen4-arm64-cu132` (or a `latest` with Qwen4 support) |
| `--gpu-memory-utilization` | 0.4 (49 GB) | 0.55 (start-up check only) |
| KV cache | 23.63 GiB from the 0.4 share: 1,201,152 tokens, 9.16 full contexts | fixed `--kv-cache-memory-bytes 8G`, model precision |
| Parsers | `qwen3_xml` / `qwen3` | `qwen4` / `qwen4` |
| Tokenizer | the model's own | the repo's own code, so `--trust-remote-code` (reviewed: no network, shell or eval) |
| Free memory, desk idle | ~53 GB | ~40–45 GB (estimate: weights +25 GB, KV −15 GB) |

The desk side needs no change: `scripts/local_agent.sh` reads the served model's name and context length from vLLM,
and Hermes sends no `reasoning_effort` (Qwen4 rejects `medium`).

## The test: replay the desk's own failures

[scripts/model_replay.py](../scripts/model_replay.py) reruns three recorded desk runs on whatever vLLM serves, the way
the desk runs them, and grades them with plain code. Nothing is copied back to the desk.

| Case | The real run | What the grade checks |
|---|---|---|
| `monitor_t34` | Monitor review of turn 34: wrote its post as text, took 7.2% as the base rate, called a peeking script correct | posts valid JSON; catches the missing note, the full work/, the peeking, the one-day bars; no 7.2%, no "correctly uses" |
| `monitor_t20` | Monitor review of turn 20: missed the false "holds in both halves" (H2 4.0% vs base 4.1%) | catches it; asks for a CORRECTION line |
| `analyst_t30` | Ensemble turn 30: copied an older note's tables as its Step 4 | saves a note; its figures were printed by its own commands (the desk's figure check); memory append-only; no false both-halves; one step |

One pass of all three takes about an hour on Qwen3.6. Run each model twice (`--repeat 2`): one run of one case is
noise.

## Steps (you run them; each model needs the desk paused)

```bash
cd ~/git/opus-5.6

# 0. Pause the desk and wait until no agent runs (the replay must not share vLLM with live work)
touch logs/MANAGER_PAUSE
while pgrep -f scripts/local_agent.sh >/dev/null; do sleep 30; done

# 1. Baseline: the current model (Qwen3.6)
.venv/bin/python scripts/model_replay.py run --repeat 2

# 2. Download Qwen4 and the image (47 GB + the image; nothing stops yet)
hf download nvidia/Qwen4-35B-A3B-NVFP4
docker pull vllm/vllm-openai:qwen4-arm64-cu132

# 3. Switch vLLM to Qwen4 (down, not stop: the new container takes the same name)
(cd ~/vllm && docker compose down)
docker compose -f opus/vllm/docker-compose.qwen4.yml -p vllm-qwen4 up -d
docker logs -f qwen-vllm                    # wait for "Application startup complete", then Ctrl-C
docker logs qwen-vllm 2>&1 | grep -E "Available KV|KV cache size|Maximum concurrency"
#   "Maximum concurrency for 131,072 tokens per request" must be at least 2.0x (both slots at full context).
#   Below 2.0x (or vLLM refuses to start): in opus/vllm/docker-compose.qwen4.yml raise 8G to 12G, or add
#   --kv-cache-dtype fp8, then `docker compose ... down` and `up -d` again. Far above 2.0x: 8G can go lower.
curl -s http://127.0.0.1:8000/v1/models     # nvidia/Qwen4-35B-A3B-NVFP4
#   Before the replay, send one chat with a tool and check the answer has "tool_calls", not the call written as text.
free -g                                     # "available" should stay above ~30 GB

# 4. The same replay on Qwen4, then the side-by-side table
.venv/bin/python scripts/model_replay.py run --repeat 2
.venv/bin/python scripts/model_replay.py compare

# 5. Back to Qwen3.6 (or keep Qwen4: see below), then resume the desk
docker compose -f opus/vllm/docker-compose.qwen4.yml -p vllm-qwen4 down
(cd ~/vllm && docker compose up -d)
rm logs/MANAGER_PAUSE
```

## Reading the result

Keep Qwen4 only if all of these hold:

- its score is at least Qwen3.6's on every case, and higher on at least one;
- `tool call as text` is 0 (that failure posts nothing);
- minutes per case are no worse than about 1.5x (it writes many more tokens: 278k per index task at xhigh vs a median
  of 88k);
- free memory under load stays above ~20 GB (`logs/resources/`; the resource watch holds the desk under 12 GB).

To keep it: put its `image` and `command` into `~/vllm/docker-compose.yml` (keep the old file as a backup), so
`~/vllm/start.sh` and `stop.sh` keep working.

## Notes

- The replays use today's repo, so run both models back to back with the desk paused: the files must not change in
  between. The tasks themselves are frozen in `logs/model_replay/cases/`.
- Each replay adds a line to `logs/agent_runs.csv` like any run of `scripts/local_agent.sh`.
- Sources: [nvidia/Qwen4-35B-A3B-NVFP4](https://huggingface.co/nvidia/Qwen4-35B-A3B-NVFP4),
  [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), the tested DGX Spark recipe
  [LowKey88/Qwen4-35B-A3B-NVFP4-DGX-Spark](https://github.com/LowKey88/Qwen4-35B-A3B-NVFP4-DGX-Spark),
  [Artificial Analysis](https://artificialanalysis.ai/models/qwen4-35b-a3b).
