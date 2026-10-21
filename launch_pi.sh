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
    srun --pty bash -lc '
        # Initialize Conda
        source "$(conda info --base)/etc/profile.d/conda.sh"

        # Activate environment
        conda activate ollama-gpu || exit 1

        # Configure Ollama
        export OLLAMA_HOST=127.0.0.1:11421

        # Verify environment before opening interactive shell
        echo "Conda environment: $CONDA_DEFAULT_ENV"
        echo "Python: $(which python)"
        echo "Ollama: $(which ollama)"
        echo "OLLAMA_HOST: $OLLAMA_HOST"

        # Keep the activated environment in the interactive shell
        exec bash --noprofile --norc -i
    '