#!/bin/bash -l

# Usage: ./launch_pi.sh <ollama_node>

if [ -z "$1" ]; then
    echo "Usage: $0 <ollama_node>"
    exit 1
fi

OLLAMA_NODE="$1"

salloc \
    --job-name=launch_pi \
    --nodes=1 \
    --cpus-per-task=4 \
    --mem=8G \
    --time=01:00:00 \
    --nodelist="$OLLAMA_NODE" \
    srun --pty bash -c '
        source ~/.bashrc
        conda activate ollama-gpu
        export OLLAMA_HOST=127.0.0.1:11421
        exec bash -i
    '