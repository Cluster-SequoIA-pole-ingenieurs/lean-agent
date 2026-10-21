# To run pi in a interactive mode on UBS cluster nodes

#!/bin/bash -l

# First, run the Ollama server on the cluster and then specify for the `nodelist`
# argument the node where the server is running to be able to query the LLMs

salloc \
    --job-name=launch_pi \
    --nodes=1 \
    --cpus-per-task=4 \
    --nodelist sw2 \
    --mem=8G \
    --time=01:00:00 \
    srun --pty bash -l
