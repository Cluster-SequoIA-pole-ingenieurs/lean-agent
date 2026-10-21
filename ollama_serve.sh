#!/bin/bash -l
# '-l' argument is required to benefit from .bashrc directives

# Define default execution parameters when running on UBS cluster through slurm :
#SBATCH --job-name=ollama_serving
#SBATCH --gres gpu:1
#SBATCH --cpus-per-task 4
#SBATCH --constraint a6000
#SBATCH --mem 32G
#SBATCH --time=02:00:00
#SBATCH --mail-type FAIL,END
#SBATCH --mail-user clement.sage@univ-ubs.fr
#SBATCH --output=output/%x-%j.txt

nvidia-smi

export OLLAMA_HOST=127.0.0.1:11421
export OLLAMA_LLM_LIBRARY="cuda_v12"

ollama --version
echo "Ollama server started on node : $(hostname)"
nohup ollama serve
wait