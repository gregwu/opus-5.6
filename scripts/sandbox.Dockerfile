# Sandbox image for desk agents running on a local model (scripts/local_agent.sh).
# Only what the desk's Python needs. The agent's container runs with --network=none,
# so everything must be baked in here.
FROM python:3.12-slim
RUN pip install --no-cache-dir "pandas>=2.0" "numpy>=1.24" "scipy>=1.10"
WORKDIR /workspace
