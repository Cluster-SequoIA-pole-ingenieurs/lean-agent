#!/bin/bash -l
# '-l' argument is required to benefit from .bashrc directives

# SBATCH comments to define default parameters :
#SBATCH --job-name=ollama_serving
#SBATCH --gres gpu:1
#SBATCH --cpus-per-task 4
#SBATCH --constraint a6000
#SBATCH --mem 32G
#SBATCH --time=02:00:00
#SBATCH --mail-type FAIL,END
#SBATCH --mail-user clement.sage@univ-ubs.fr
#SBATCH --output=output/%x-%j.txt

nvidia-smi  # TODO: update of GPU drivers for all cluster GPUs to be able to install more recent CUDA versions than 12.2
conda activate ollama-gpu
# conda list

hostname -f
ssh -N -R 11421:localhost:11421 sage@dmis # try reverse SSH tunnel as dmis (not working, returns: Host key verification failed.)

export OLLAMA_HOST=127.0.0.1:11421
ollama serve
