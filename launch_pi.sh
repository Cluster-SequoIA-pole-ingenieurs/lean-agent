# To run pi in a interactive mode on UBS cluster nodes

#!/bin/bash -l

# Specify as a salloc argument the node where the Ollama server is running:
# nodelist sn4 \

salloc \
    --job-name=launch_pi \
    --nodes=1 \
    --cpus-per-task=4 \
    --mem=8G \
    --time=01:00:00 \
    srun --pty bash -l
