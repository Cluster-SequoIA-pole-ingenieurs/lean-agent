# Lean Agent

Minimal local-first experiment using Pi as an agent to solve fixed Lean 4 theorems, with Lean providing formal verification and Kern providing isolated execution.

The project investigates how far a deliberately small, local, security-conscious agent harness can go before introducing more sophisticated mechanisms such as planning, recursive decomposition, multi-agent workflows, or parallel proof search.

---

## Project background

This project originates from an initial research proposal by Guillaume Bouzige, which introduced the idea of a minimal harness for AI-assisted Lean theorem proving. The current implementation and experiments build on that initial proposal.

- **[Initial project description](docs/project_description.pdf)** — the original two-page research proposal that motivated the project.
- **[LMBA presentation](docs/LMBA_slides.pdf)** — presentation of the project's motivation, architecture, implementation, and preliminary results for the LMBA research team.

---

## Overview

The core loop is:

```text
                 Human

                   │
                   │ fixed theorem statement
                   ▼
              ┌─────────┐
              │   Pi    │
              │  Agent  │
              └────┬────┘
                   │
                   │ modify proof
                   ▼
            lean_check extension
                   │
                   ▼
              ┌─────────┐
              │  Kern   │
              │ sandbox │
              └────┬────┘
                   │
                   ▼
             Lean 4 + Mathlib
                   │
                   ▼
              Lean result
                   │
                   └──────► Pi
                              │
                              └── iterate
```

The **human fixes the mathematical statement**.

The agent may modify the proof, but the theorem statement is authoritative and cannot be changed.

A proof is considered formally successful only when Lean accepts it.

A Lean-accepted proof is still only a **candidate result**: human verification is required to determine whether the formal statement correctly represents the intended mathematics.

---

## Project structure

```text
.
├── .pi/
│   ├── extensions/
│       ├── edit-guard.ts
│       ├── lean-check.ts
│       ├── pi-permission-system
│           └── config.json
│       └── lib/
│           ├── editable-regions.ts
│           └── experiment-log.ts
│   └── settings.py
├── docs/
│   ├── LMBA_slides.pdf
│   └── project_description.pdf
├── experiments/
│    └── events.jsonl
├── lean/
│   ├── benchmarks/
│   │   ├── custom/
│   │   │   ├── level_0/
│   │   │   ├── level_1/
│   │   │   ├── level_2/
│   │   │   ├── level_3/
│   │   │   └── level_4/
│   │   └── minif2f/
│   │       └── test/
│   ├── proofs/       # per-run agent-proof snapshots (gitignored)
│   ├── Containerfile
│   ├── lake-manifest.json
│   ├── lakefile.toml
│   ├── lean-toolchain
│   └── Main.lean
├── scripts/
│   ├── compute_metrics.py
│   └── inspect_events.py
├── .gitignore
├── AGENTS.md
├── launch_pi.sh
├── ollama_serve.sh
└── README.md
```

### Main components

| Component          | Role                                                      |
| ------------------ | --------------------------------------------------------- |
| **Pi**             | Agent runtime and LLM interaction                         |
| **lean_check**     | Controlled interface for checking Lean files              |
| **DirectRunner**   | Runs Lean directly through the project's Lake environment |
| **KernRunner**     | Runs Lean inside an isolated Kern sandbox                 |
| **Lean 4**         | Formal language and proof checker                         |
| **Mathlib**        | Mathematical library                                      |
| **Kern**           | Execution isolation and resource boundary                 |
| **experiment-log** | Records raw experiment and Lean-check events              |
| **benchmarks/**    | Immutable corpus of theorem-proving tasks                 |


---

# Setup

The setup below assumes a Linux or macOS machine.

The project has three main runtime dependencies:

- **Lean 4 + Lake** for formal verification;
- **Pi** for the LLM agent loop;
- **Kern** for isolated execution.

For Linux, all three run natively.

For macOS, Lean and Pi run natively, while Kern requires a Linux VM because Kern relies on Linux kernel features such as unprivileged user namespaces and cgroup v2.

---

## 1. Install prerequisites

### Linux

On Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y curl git
```

On other Linux distributions, install the equivalent `curl` and `git` packages.

### macOS
Install Xcode Command Line Tools if they are not already installed:
```bash
xcode-select --install
```
Git and curl are normally available on macOS. If needed, they can also be installed through Homebrew.

## 2. Install Lean
Lean is installed through **elan**, the Lean version manager.

Elan automatically selects the toolchain required by each Lean project, so you do not need to install a fixed Lean version system-wide.

### Linux and macOS

Install elan:
```bash
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
```
Accept the default installation when prompted.

Then load elan into the current shell:
```bash
source "$HOME/.elan/env"
```

Verify the installation:
```bash
elan --version
```

### Install the project's toolchain and dependencies
From the repository root, run:
```bash
cd lean
lake exe cache get
```

On the first run, elan automatically downloads and installs the Lean toolchain specified in the project's `lean-toolchain` file. The command then downloads precompiled artifacts for dependencies when available, reducing compilation time.

The current project toolchain is:
```bash
leanprover/lean4:v4.35.0-rc3
```

### Verify the installation
Check the installed Lean and Lake versions:

```bash
lean --version
lake --version
```

Both commands now use the project's configured toolchain.

Finally, check the main Lean file:
```bash
lake env lean Main.lean
```

A successful check exits with code `0`.

## 3. Install Pi
Pi is the agent runtime used to interact with the LLM and the project tools.

### Recommended installation
On Linux or macOS, use the official installer:
```bash
curl -fsSL https://pi.dev/install.sh | sh
```

Then open a new terminal if necessary and verify:
```bash
pi --version
```

### Start Pi
Pi must be started from the **repository root**:
```bash
cd /path/to/lean_agent
pi
```
Do not start Pi from the `lean/` directory.

The current `lean_check` extension uses the Pi working directory as the project root and expects the Lean project at:
```bash
<project-root>/lean/
```

## 4. Install Kern
Kern provides the isolated execution environment for Lean.

### Linux

Install Kern with the official installer:
```bash
curl -fsSL https://raw.githubusercontent.com/getkern/kern/main/install.sh | sh
```

The installer places the binary in:
```bash
~/.local/bin/kern
```

Make sure this directory is in your PATH:
```bash
export PATH="$HOME/.local/bin:$PATH"
```

To make this permanent, add the line to your shell startup file, for example:
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

Then verify:
```bash
which kern
kern --version
kern doctor
```

Kern requires a Linux kernel with unprivileged user namespaces and cgroup v2.

On Ubuntu 23.10 and newer, Kern may require an AppArmor profile to be installed before the first sandbox execution. kern doctor reports whether this is necessary.

If requested by kern doctor:
```bash
kern doctor --apparmor-profile | sudo tee /etc/apparmor.d/kern >/dev/null
sudo apparmor_parser -r /etc/apparmor.d/kern
```

### macOS

Kern uses Linux kernel features and therefore runs inside a Linux VM on macOS.

The simplest supported setup uses Colima:

```bash
brew install colima
colima start
```

Enter the Colima VM:

```bash
colima ssh
```

Then install Kern inside the VM:

```bash
curl -fsSL https://raw.githubusercontent.com/getkern/kern/main/install.sh | sh
```

Verify:

```bash
kern --version
kern doctor
```

All Kern commands used for this project should be run inside the Linux VM.

> Note: because Kern is running inside a VM on macOS, the resource-limit behavior is not identical to native Linux. For reproducible resource measurements, Linux is therefore the preferred platform.


## 5. Build the reproducible Lean/Kern image

Once Lean and Kern are installed, build the project image.

From the repository root:
```bash
cd lean

kern build \
  -t lean-agent:4.35.0-rc3 \
  -f Containerfile \
  .
```

The image contains:

* the Lean toolchain;
* Lake;
* Mathlib;
* pinned dependencies;
* compiled Mathlib artifacts.

The image is immutable during proof execution.

The current theorem file remains outside the image and is mounted into the sandbox when Lean is executed.

The current image is approximately 10.8 GB because it contains the Lean/Mathlib build environment. This should not be confused with the runtime memory requirement.

Verify the image:
```bash
kern images
```

## 6. Verify the complete setup

From the repository root:
```bash
which pi
which lake
which kern

pi --version
lake --version
kern --version
```

Then verify Lean directly:
```bash
cd lean
lake env lean Main.lean
```

And verify Kern:
```bash
kern box lean-test \
  --image lean-agent:4.35.0-rc3 \
  --memory 1g \
  --net none \
  --read-only \
  --timeout 30 \
  -- lake env lean Main.lean
```

A successful execution should exit with code `0`.

## 7. Configure an LLM provider

Pi supports custom LLM endpoints through:

```text
~/.pi/agent/models.json
```

Credentials can be stored in:

```text
~/.pi/agent/auth.json
```

**Do not commit `auth.json` or API keys to the repository.**

This project supports two LLM configurations:

- **ILaaS**: a remote endpoint open to all ESR (Enseignement Supérieur et Recherche) researchers, providing access to a wide range of open-source models via an OpenAI-compatible API. **Recommended as the default.**
- **Ollama on UBS cluster**: a local LLM served on the cluster and accessed from the development machine through an SSH tunnel (Mode A) or run in parallel on the same compute node via Slurm jobs (Mode B). **Offers greater model flexibility than ILaaS**, but also requires more configuration and is subject to cluster resource availability.

### 7.1. Remote LLM: ILaaS

ILaaS (Intelligence Artificielle comme Service) provides a sovereign, OpenAI-compatible inference API for researchers in the French higher education and research sector (ESR). It is hosted by INRIA and supported by the French Ministry of Higher Education and Research (MESRE). Your data is never used to retrain AI models.

For this project, ILaaS is configured using the OpenAI Chat Completions protocol.

> **Note:** The endpoint URL you receive in the email when creating your API key may differ from the public documentation. Always use the URL provided in that email (e.g. `devllm.ilaas.fr` instead of `llm.ilaas.fr`).

#### Generating a personal API key

1. Go to the [ILaaS key request page](https://www.ilaas.fr/demande-de-cles-individuelles-ilaas-esr/).
2. Follow the instructions to generate a personal API key. The process takes a few minutes.
3. The key starts with `sk-`.

> **Note:** Personal keys are intended for trials, notebooks, and daily use. For production-level usage, application keys can be requested by contacting the ILaaS team at `support@ilaas.fr`, describing your use case (tooling, frequency, intended LLM).

> **Agent usage:** If your use case involves an agent harness (like this project), contact `support@ilaas.fr` to describe your usage before relying on the service heavily.

#### `~/.pi/agent/auth.json`

Store the API key under the provider name:

```json
{
  "ilaas": {
    "type": "api_key",
    "key": "YOUR_ILAAS_API_KEY"
  }
}
```

Keep this file private.

#### `~/.pi/agent/models.json`

Configure the provider and model:

```json
{
  "providers": {
    "ilaas": {
      "baseUrl": "https://devllm.ilaas.fr/v1",
      "api": "openai-completions",
      "apiKey": "YOUR_ILAAS_API_KEY",
      "models": [
        {
          "id": "qwen-3.6-35b-instruct",
          "name": "Qwen 3.6 35B Instruct (ILaaS)",
          "api": "openai-completions",
          "reasoning": false,
          "contextWindow": 131072,
          "type": "chat"
        }
      ]
    }
  }
}
```

#### Available models

ILaaS provides access to a wide range of open-source models. As of November 2026, the following models are available:

| Model | Description |
|-------|-------------|
| `qwen-3.8-27b` | Qwen 3.8 27B |
| `qwen-3.6-35b-instruct` | Qwen 3.6 35B Instruct — **recommended, tested on this project** |
| `llama-3.3-70b` | Llama 3.3 70B |
| `llama-3.1-8b` | Llama 3.1 8B |
| `gemma-4-31b` | Gemma 4 31B |
| `mistral-small-4-119b` | Mistral Small 4 119B |
| `mistral-small-3.2-24b` | Mistral Small 3.2 24B |
| `mistral-medium-latest` | Mistral Medium (latest) |
| `bge-m3` | BGE M3 (embedding) |
| `bge-reranker-v2-m3` | BGE Reranker V2 M3 |

To see the full list of models available on your instance, query the API:

```bash
curl https://devllm.ilaas.fr/v1/models \
  -H "Authorization: Bearer YOUR_ILAAS_API_KEY"
```

Additional models can be added to the configuration above using the model information returned by the API.

Alternatively, supply the API key through an environment variable:

```bash
export ILAAS_API_KEY="YOUR_ILAAS_API_KEY"
```

Then reference it in `models.json`:

```json
"apiKey": "$ILAAS_API_KEY"
```

This is convenient when credentials should not be persisted in Pi's configuration.

> **Recommendation:** For this project, `qwen-3.6-35b-instruct` is the recommended model. It has been tested and works reliably for theorem proving tasks. For simpler problems, smaller models such as `llama-3.1-8b` may suffice and are faster. Larger models such as `llama-3.3-70b` can be tried for more complex theorems if needed.

### 7.2. Local LLM: Ollama on UBS cluster

Choose one of the following execution modes based on your target hardware and update status:

- **Mode A — Development machine + SSH tunnel (Acacia Node):** Best for instant development. Ollama runs on Acacia using a **Conda environment (v0.32.15)** to leverage its latest GPU drivers.
- **Mode B — Slurm jobs (Compute Nodes):** Required for long-running or batch tasks, or when Mode A resources are insufficient. Ollama runs as a Slurm job using a **standalone home installation (v0.24.0)** to comply with compute nodes that have not been updated yet.

Before choosing any mode, make sure you can access the UBS cluster through SSH by following [this Wiki](https://univ-ubs.fr).

---

#### 7.2.1. Mode A: Development machine + SSH tunnel (Acacia with Conda v0.32.15)

Ollama can serve an LLM on Acacia while Pi runs on your development machine. Acacia features recent GPU drivers (**Driver 615.71 / CUDA 13.4**), allowing the use of a modern Ollama environment managed via Conda.

The connection uses an SSH tunnel:
```text
Development machine                         Acacia (Conda env)
+---------------------------+               +---------------------------+
| Pi                        |               | Ollama (v0.32.15)         |
|                           |               | LLM                       | 
| localhost:11421           | <--- SSH ---> | localhost:11421           |
|                           |               |                           |
| Lean / Kern tools         |               | GPU inference (CUDA 13.4) |
+---------------------------+               +---------------------------+
```

##### Step 1: Install Ollama in a Conda environment on Acacia

Connect to Acacia:

```bash
ssh acacia
```

Check the GPU drivers installed on Acacia with:
 ```bash
nvidia-smi
```

This should output a table similar to:

```text
sage@acacia:~$ nvidia-smi
Mon Oct 12 16:40:01 2026       
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 615.71.09              KMD Version: 615.71.09     CUDA UMD Version: 13.4     |
+-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  NVIDIA RTX 5000 Ada Gene...    On  |   00000000:0A:00.0 Off |                  Off |
| 30%   31C    P0             31W /  250W |       2MiB /  32760MiB |      0%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|  No running processes found                                                             |
+-----------------------------------------------------------------------------------------+
```

Check the header for the driver versions (`KMD Version`) and for the maximum CUDA version that it allows to run (`CUDA UMD Version`).

Search for Ollama GPU versions that are compatible with the above GPU drivers and CUDA versions:
 ```bash
conda search -c conda-forge "ollama" --info
```

Select an appropriate Ollama version (for example, `0.32.15` and build `cuda_130h0c8c962_0`) and install it within a fresh Conda environment:

```bash
conda create -n ollama-gpu -c conda-forge "ollama=0.32.15=cuda_130h0c8c962_0" -y
```

If you already have a suitable Conda environment, you can install Ollama into it instead:

```bash
conda install -c conda-forge ollama
```

The Conda package is available from [conda-forge](https://anaconda.org/conda-forge/ollama).


Check the installation:

```bash
ollama --version
```

For future executions, activate the Conda environment with:
```bash
conda activate ollama-gpu
```

##### Step 2: Start Ollama on a dedicated local port

Start the Ollama server on Acacia using a non-default port:

```bash
OLLAMA_HOST=127.0.0.1:11421 ollama serve
```

Keep this process running in a dedicated terminal or in an approved persistent session.

By default, Ollama uses port `11434`. Here we use `11421` to avoid accidentally connecting to the default Ollama endpoint and to make this project's configuration explicit.

If another Ollama server is already running, make sure the CLI commands and API requests target the intended instance and port.

##### Step 3: Download the model and test it

On a new terminal, with the environment activated, run:

```bash
export OLLAMA_HOST=127.0.0.1:11421
ollama run hf.co/Qwen/Qwen3-8B-GGUF:Q5_K_M
```

On the first run, Ollama downloads the model if it is not already available. Once the model is loaded, test a few prompts to ensure inference works on Acacia.

List the locally available models with:

```bash
ollama list
```

The following models have been tested on Acacia:
* `hf.co/Qwen/Qwen3-8B-GGUF:Q5_K_M`: light LLM, recommended for simple problems
* `qwen3.5:27b-q4_K_M`: larger LLM, recommended for more complex problems

##### Step 4: Create an SSH tunnel from the development machine

On the machine where Pi and the Lean/Kern project run, open a terminal and execute:

```bash
ssh -L 11421:localhost:11421 acacia
```

Keep this SSH session open while using Pi.

The forwarding maps:

- Local port `11421` on the development machine
- To port `11421` on Acacia's loopback interface

Pi can now reach Acacia's Ollama API through:

```text
http://localhost:11421
```

If local port `11421` is already in use, choose another local port and update the Pi configuration accordingly. The remote port can remain `11421`.

##### Step 5: Configure the Ollama provider in Pi

On the development machine, edit:

```text
~/.pi/agent/models.json
```

Add the following provider to the existing `providers` object. Do not remove the RAGaRenn configuration if you want to keep both providers available.

```json
{
  "providers": {
    "ollama-acacia": {
      "baseUrl": "http://localhost:11421/v1",
      "api": "openai-completions",
      "apiKey": "ollama",
      "models": [
        {
          "id": "hf.co/Qwen/Qwen3-8B-GGUF:Q5_K_M",
          "name": "Qwen3 8B Q5_K_M (Acacia local)",
          "api": "openai-completions",
          "reasoning": false,
          "contextWindow": 32768,
          "maxTokens": 8192,
          "type": "chat",
          "cost": {
            "input": 0,
            "output": 0,
            "cacheRead": 0,
            "cacheWrite": 0
          }
        }
      ]
    }
  }
}
```

The `apiKey` value is a placeholder required by some OpenAI-compatible clients; it is not an Ollama account credential.

The context and output limits above are initial configuration values. Adjust them if necessary after checking the context capacity supported by the running model and the available GPU memory.

If your `models.json` already contains other providers, merge the `ollama-acacia` entry into the existing JSON rather than replacing the whole file.

##### Step 6: Verify the connection

With the Ollama server running on Acacia and the SSH tunnel open, test the local endpoint from the development machine:

```bash
curl http://localhost:11421/api/tags
```

The response should list the models available to the Ollama instance.

Then start Pi and select the local model:

```text
/model
```

Choose:

```text
Qwen3 8B Q5_K_M (Acacia local)
```

Send a simple prompt to verify that inference works before testing the Lean tools.


#### 7.2.2. Mode B: Run Pi, Lean and Kern on the cluster with Slurm

Use this mode when the GPU resources available through direct SSH access (Mode A) are insufficient for the selected model.

In this configuration, Ollama and Pi/Lean/Kern run in **separate Slurm jobs on the same compute node**. This is required because compute nodes cannot establish TCP connections to one another. Since both jobs run on the same node, Pi can reach Ollama through `127.0.0.1:11421`; no SSH tunnel is needed.

> **⚠️ Important Version Consideration:** While Mode A uses a Conda environment with a recent Ollama version for updated nodes, the compute nodes targeted by Slurm still feature older production drivers (**Driver 535.26 / CUDA 12.2**). Modern Ollama versions will silently disable GPU execution on these nodes. Therefore, for this mode, **you must use the standalone Ollama v0.24.0 installation located in your home directory** (`~/.local/bin/ollama`) and leave your Conda environment deactivated.

> **Important:** Both jobs must be assigned to the same node, and their combined CPU, memory and GPU requests must fit the node's available resources.

##### Step 0: Install Ollama v0.24.0 in your home directory (One-time setup)
From the login node, download and extract the compliant version into your local user space (`~/.local`) outside of any Conda environment:
```bash
# 1. Clean any legacy binary conflicting paths
rm -rf ~/.local/bin/ollama ~/.local/lib/ollama

# 2. Download official v0.24.0 Linux archive
curl -L https://github.com/ollama/ollama/releases/download/v0.24.0/ollama-linux-amd64.tar.zst -o ollama-linux-amd64.tar.zst

# 3. Extract to your local user directory
tar -C ~/.local -xf ollama-linux-amd64.tar.zst
rm ollama-linux-amd64.tar.zst
```
Ensure your `~/.bashrc` includes your local path (`export PATH="$HOME/.local/bin:$PATH"`). 
*Do not activate the Conda environment when submitting Slurm jobs.*

#### Step 1: Check available resources

Inspect the cluster load and identify a suitable node using `sload`. Check that it has the required GPU type and enough available CPU and memory for **both** jobs.

The example below requests one A6000 GPU, four CPUs and 32 GB of RAM for Ollama, plus four CPUs and 8 GB of RAM for Pi/Lean/Kern. Adjust these values to the selected model, the workload and the cluster's scheduling policy.

Create the log directory before submitting the job:

```bash
mkdir -p output
```

#### Step 2: Submit the Ollama server job

Specify your email address in the SBATCH argument `--mail-user` of your server script `ollama_serve.sh`. 

Ensure your script explicitly bypasses Conda, sets your custom port, and forces the runtime library compatibility with the compute node's GPU stack by setting `OLLAMA_LLM_LIBRARY="cuda_v12"`:

```bash
#!/bin/bash
#SBATCH --job-name=ollama_serving
#SBATCH --gres gpu:1
#SBATCH --cpus-per-task 4
#SBATCH --constraint a6000
#SBATCH --mem 32G
#SBATCH --time=02:00:00
#SBATCH --mail-type FAIL,END
#SBATCH --mail-user XXXX@univ-ubs.fr
#SBATCH --output=output/%x-%j.txt

nvidia-smi

export OLLAMA_HOST=127.0.0.1:11421
# Force compilation alignment with Driver 535 / CUDA 12
export OLLAMA_LLM_LIBRARY="cuda_v12"

ollama --version
echo "Ollama server started on node : $(hostname)"
nohup ollama serve
wait
```

Then submit the job with:
```bash
sbatch ollama_serve.sh
```

The home directory path `~/.local/bin` must already contain the standalone `v0.24.0` installation (refer to Step 0 of Mode B for the initial extraction setup if missing). Download the model before starting the experiment, or ensure it is already cached in your shared home directory.

#### Step 3: Find the node assigned to Ollama

List your jobs:

```bash
squeue -u "$USER"
```

Wait until `ollama_serving` is `RUNNING` (state `R`), then note the assigned node. You can also query a specific job:

```bash
squeue -j <OLLAMA_JOB_ID>
```

Do not start Pi until the Ollama job is running and its node assignment is known.

#### Step 4: Start Pi on the same node

Use `launch_pi.sh` to request a separate interactive allocation on the Ollama node.

Run it with the node name found in Step 3, for example:

```bash
./launch_pi.sh sw2
```

Replace `sw2` with the actual node assigned to the Ollama job.

Slurm must be able to schedule the second job on that node while the Ollama job is running. If the allocation remains pending, check the job's reason with `squeue` and review the available resources and sharing policy; do not assume that a pending allocation means the node name is wrong.

#### Step 5: Verify Ollama from the Pi allocation

Inside the interactive shell allocated by `launch_pi.sh`, verify that you are on the expected node, that you are using the decoupled execution environment, and that Ollama responds:

```bash
~/.local/bin/ollama list
```

The hostname should match the node running Ollama, and the API response should list the models available to that Ollama instance. 

If the request fails or falls back to CPU, check that the Ollama job is still running and inspect its daemon logs in `output/`.

#### Step 6: Configure Pi

In `~/.pi/agent/models.json`, configure the Ollama provider with the local loopback endpoint. 

*Recommendation:* On the cluster's **NVIDIA RTX A6000 (48GB VRAM)**, you can upgrade to a much higher-tier reasoning engine than the models running on Acacia. The **Qwen 2.5 32B** model fits entirely in VRAM with plenty of context headroom:

```json
{
  "providers": {
    "ollama-cluster": {
      "baseUrl": "http://127.0.0.1:11421/v1",
      "api": "openai-completions",
      "apiKey": "ollama",
      "models": [
        {
          "id": "qwen2.5:32b",
          "name": "Qwen 2.5 32B (Ollama cluster GPU)",
          "api": "openai-completions",
          "reasoning": false,
          "contextWindow": 32768,
          "maxTokens": 8192,
          "type": "chat",
          "cost": {
            "input": 0,
            "output": 0,
            "cacheRead": 0,
            "cacheWrite": 0
          }
        }
      ]
    }
  }
}
```

Merge the `ollama-cluster` entry into your existing `providers` object rather than replacing other providers. Adapt the model ID and context/output limits to the model actually installed and the capacity supported by the runtime.

> **Warning:** Initial experiments with Qwen 2.5 32B were not succesful. Pi regularly stopped in the middle of the reasoning. This behavior has not been observed for later families of Qwen models, namely Qwen 3 and higher. As long as such models cannot be used on cluster nodes because of old Ollama and GPU drivers versions, we recommend going through the Mode A.

#### Step 7: Run the prototype

From the interactive allocation, navigate to the project directory and launch Pi as usual.

Make sure the project files, Lean toolchain and dependencies required by Kern are available on the cluster. In particular, the isolated Lean test must not need to download the toolchain or Mathlib dependencies at runtime.

When finished, exit the interactive allocation and cancel the Ollama job if it is no longer needed:

```bash
scancel <OLLAMA_JOB_ID>
```

#### Troubleshooting checklist

- **The Ollama API is unreachable:** verify that both jobs are on the same node, Ollama is still running, and `OLLAMA_HOST` is explicitly declared as `127.0.0.1:11421`.
- **The Ollama server falls back to CPU or throws a Driver mismatch warning:** double check that you are running the standalone `v0.24.0` binary and that your Conda environment is **fully deactivated** before submitting the job step.
- **The Pi allocation stays pending:** inspect the Slurm pending reason and check whether enough CPU and memory remain on the Ollama node.
- **The model is missing:** run `ollama list` with `OLLAMA_HOST=127.0.0.1:11421` in an environment where the Ollama server's model store is accessible.
- **Lean tries to download a toolchain in the sandbox:** install the project's pinned toolchain and preload its dependencies when building the Kern image; runtime networking is disabled by design.


# Using the agent

This section is intended for someone who wants to give the system a mathematical problem rather than work on the infrastructure.

## 1. Solve a benchmark

The repository contains a small benchmark suite organized by increasing difficulty:

```text
lean/benchmarks/
├── custom/
│   ├── level_0/
│   ├── level_1/
│   ├── level_2/
│   ├── level_3/
│   └── level_4/
└── minif2f/
    └── test/
```

The two suites serve different goals:

- `custom/level_{0..4}/` — hand-authored tasks of increasing difficulty, for
  rapid iteration and baseline measurements.
- `minif2f/test/` — the **MiniF2F** reference benchmark (Lean 4 port of
  `google-deepmind/miniF2F`, pinned to commit `f0a20e14c1eeccd859d51bb4c2b3ee487889c303`,
  toolchain Lean 4.27.0), one file per theorem to fit the harness's
  single-theorem-per-run model. The `test` split holds 244 theorems.

The benchmark files are **immutable reference problems**. They must never be modified during an experiment.

The working theorem is instantiated in:

```text
lean/Main.lean
```

The preferred workflow is to give Pi the benchmark path directly.

For example:

```text
Solve benchmarks/custom/level_2/sum_squares.lean
```

Pi should inspect the benchmark to identify the target theorem, then call `experiment_start` extension with the benchmark path, theorem name, and selected runner. For example:

```bash
experiment_start({
  benchmark_file: "lean/benchmarks/custom/level_2/sum_squares.lean",
  theorem_name: "sum_squares",
  runner: "direct"
})
```

The setup validates the benchmark path, copies the benchmark to lean/Main.lean, and prepares the permitted editable regions. The benchmark source remains unchanged.

After initialization, Pi should:

1. Inspect the prepared working file and fixed theorem statement.

2. Edit only one authorized region per edit operation.

3. Call `lean_check` with the `run_id` returned by `experiment_start`.

4. Iterate based on the actual Lean output.

5. Call `experiment_finish` with the same `run_id`.

The workflow is:

```text
User
 │
 │ Solve benchmarks/custom/level_2/sum_squares.lean
 ▼
Pi
 │
 ├── experiment_start(benchmark_file, theorem_name, runner)
 │       ├── validate benchmark path
 │       ├── copy benchmark → lean/Main.lean
 │       └── prepare editable regions
 │
 ├── inspect theorem and editable regions
 ├── edit one authorized region
 ├── lean_check
 ├── revise an authorized region
 ├── lean_check
 └── experiment_finish
```

For a non-benchmark experiment, the human may instead provide a fixed theorem directly in `lean/Main.lean`. In that case, Pi can start the experiment on the existing working file.

## 2. Fixed theorem statement and editable regions

The theorem statement and all content outside the explicitly marked editable regions are fixed throughout an experiment.

The working file has two permitted editable regions:

1. **Auxiliary declarations**, before the target theorem.
2. **The target theorem's proof body**, inside its `by` block.

For example:

```lean
import Mathlib

-- EVOLVE-BLOCK-START
-- Lemmas and other supporting declarations required by the proof go here.
-- EVOLVE-BLOCK-END

theorem target_theorem : ... := by
  -- EVOLVE-BLOCK-START
  sorry  -- the agent will replace sorry by the proof
  -- EVOLVE-BLOCK-END
```

To enforce it, all the commands able to modify files except `edit` command are removed from the agent's available tools. And an edit guard was set up to validate the agent's modifications to `Main.lean` file. Invalid edits are rejected rather than silently accepted (e.g. when the agent tries to modify the two editable regions at the same time). The agent uses the guard's feedback to adapt its edits.


## 3. Start Pi from the repository root

```bash
cd /path/to/lean_agent
pi
```

Pi should be started from the repository root, not from `lean/`.

The `lean_check` extension expects the Lean project at:

```text
<project-root>/lean/
```

## 4. Ask the agent to solve the theorem

For a benchmark:

```text
Solve benchmarks/custom/level_2/sum_squares.lean
```

For an existing theorem in `Main.lean`:

```text
Solve the theorem in lean/Main.lean.
```

The expected proof loop is:

```text
Read theorem
    │
    ▼
Propose proof
    │
    ▼
Modify Main.lean
    │
    ▼
lean_check
    │
    ├── error ──► inspect Lean error
    │                 │
    │                 ▼
    │             revise proof
    │                 │
    │                 └──────► lean_check
    │
    └── success
```

The agent can therefore make several unsuccessful attempts before reaching a proof accepted by Lean.

## 5. Experiment logging

Each theorem-solving task is represented by an **experiment run**.

A Pi session can contain multiple independent runs:

```text
Pi session
├── Run 1 — sum_squares
│   ├── check 1
│   ├── check 2
│   └── check 3 → success
├── Run 2 — gcd_commutative
│   ├── check 1
│   └── check 2 → success
└── Run 3 — ...
```

Raw experiment events are stored in:

```text
experiments/events.jsonl
```

The log contains three main event types:

* `run_start`
* `lean_check`
* `run_finish`

### Starting an experiment

`experiment_start` creates a unique `run_id`.

The run records information such as:

* theorem/benchmark file;
* theorem name;
* benchmark level when applicable;
* selected execution runner;
* experiment start time.

Every subsequent `lean_check` belonging to the experiment uses the same `run_id`.

### Checking a proof

Each `lean_check` event records information such as:

* runner;
* execution status;
* exit code;
* execution duration;
* Lean stdout/stderr;
* experiment `run_id`.

A typical experiment may therefore produce:

```json
{"event":"run_start","run_id":"...","theorem_file":"benchmarks/custom/level_2/sum_squares.lean",...}
{"event":"lean_check","run_id":"...","status":"error",...}
{"event":"lean_check","run_id":"...","status":"error",...}
{"event":"lean_check","run_id":"...","status":"success",...}
{"event":"run_finish","run_id":"...","status":"success"}
```

### Finishing an experiment

When the theorem is solved, the agent calls `experiment_finish` with:

```text
success
```

If the theorem cannot be completed:

```text
failure
```

If the experiment is intentionally stopped before completion:

```text
aborted
```

On finishing, the harness best-effort snapshots the run's final working file
into `lean/proofs/` (gitignored) for human inspection:

* `lean/proofs/<run_id>.lean` — a copy of the agent's final artifact (e.g.
  `lean/Main.lean`) with a context header (run id, theorem, status, started/finished
  timestamps, `duration_seconds`);
* `lean/proofs/<run_id>.json` — matching metadata (theorem, runner, benchmark
  level, status, `started_at`, `finished_at`, `duration_seconds`).

The copy is write-only and never modifies the working file. It is captured on
every finish (`success`/`failure`/`aborted`); the `.json` `status` field lets you
filter snapshots by outcome.

Proof capture is **enabled by default** and can be disabled if saving proofs is
not desired. Set the `LEAN_CAPTURE_PROOFS` environment variable to any of
`0`/`false`/`no`/`off` to turn it off, or override the output directory with
`LEAN_PROOFS_DIR` (default `lean/proofs`).

## 6. Choosing the execution backend

`lean_check` currently supports two runners.

### Direct execution

```text
runner = "direct"
```

This executes:

```text
lake env lean Main.lean
```

directly on the host.

### Kern execution

```text
runner = "kern"
```

This executes Lean inside the reproducible Kern environment.

Conceptually:

```text
lean_check
    │
    ▼
Kern box
    │
    ▼
lake env lean Main.lean
```

The Kern runner currently uses:

```text
network:    disabled
filesystem: read-only
timeout:    30 seconds
memory:     1 GiB
```

Only the `Main.lean` file is mounted into the image. The Lean/Mathlib environment remains immutable.

The agent-facing interface is identical regardless of the selected runner. The agent uses the direct runner unless explicitly asked to select Kern.

## 7. Inspecting and computing experiment data

The complete raw log can be inspected with:

```bash
cat experiments/events.jsonl
```

or:

```bash
jq . experiments/events.jsonl
```

To inspect only Lean checks:

```bash
jq 'select(.event == "lean_check")' experiments/events.jsonl
```

To inspect experiment boundaries:

```bash
jq 'select(.event == "run_start" or .event == "run_finish")' \
  experiments/events.jsonl
```

The raw log is the source of truth. Derived metrics are computed separately
rather than written back into events.jsonl.

Before computing metrics, validate the event log:
```bash
python3 scripts/inspect_events.py
```

The validator detects malformed events, inconsistent run identifiers,
missing experiment boundaries, and runs declared successful without a
successful Lean check.

Metrics can then be computed with:
```bash
python3 scripts/compute_metrics.py
```

This produces:
```text
experiments/
├── events.jsonl
└── metrics/
    ├── runs.csv
    └── summary.json
```

`runs.csv` contains one row per experiment run, including:
* theorem and benchmark information;
* execution runner (direct or kern);
* number of Lean checks;
* checks until first successful check;
* time until first successful check;
* total Lean checking time;
* number of Lean errors;
* timeouts, cancellations, and infrastructure errors;
* whether Lean actually accepted the proof.

`summary.json` contains aggregate metrics, including results grouped by
benchmark suite, split (e.g. `test`/`valid`), category, and execution backend.

For evaluation, **formal success is determined from the observed Lean checks**:
a run is considered successfully solved when at least one `lean_check` event
has `status = "success"`.

## 8. Proof development best practices (contribute!)

The file [`AGENTS.md`](AGENTS.md) documents the full set of instructions given to the agent,
including proof rules, automation guidance, and the proof development best
practices that minimize failed Lean check rounds.

This section is **not considered complete**. We especially encourage
contributions from math researchers who have worked directly with the agent —
your experience of what strategies succeed (and which ones reliably fail) is
the most valuable signal we have. Examples of useful input:

* Which lemma naming conventions in Mathlib are the most reliable to target?
* Which tactics repeatedly trip up the agent on your area of math?
* What intermediate lemmas should *never* be stated (they look correct but hide errors)?
* Which `#check` patterns save the most time?

Open an issue or PR with your observations. The best-practices section is meant
to be grounded in real collaboration, not hypotheticals.

## 9. Human verification

A successful Lean check means:

```text
Lean kernel accepted the proof
```

It does **not** automatically mean:

```text
The intended mathematical theorem was formalized correctly.
```

A human reviewer should therefore check:

* Does the Lean statement represent the intended mathematical problem?
* Are the hypotheses correct?
* Are any assumptions missing?
* Has the problem accidentally been weakened?
* Does the formalization contain an unintended loophole?
* Does the proof establish the result that was actually intended?

The project deliberately separates:

```text
Formal verification
        │
        ▼
Lean accepts proof
        │
        ▼
Candidate result
        │
        ▼
Human semantic verification
        │
        ▼
Accepted mathematical result
```

---

# Kern execution model

The Lean environment is separated from the mutable theorem being developed.

```text
Immutable image
┌─────────────────────────────────────┐
│ Lean 4.35.0-rc3                    │
│ Lake                                │
│ Mathlib                             │
│ pinned dependencies                 │
│ compiled build artifacts            │
└──────────────────┬──────────────────┘
                   │
                   │ mount Main.lean :ro
                   ▼
             /workspace/
                   │
                   ▼
          lake env lean Main.lean
```

This means that changing a proof does not require rebuilding the image.

The image is built once, while the current theorem/proof can be changed repeatedly by Pi.

---

# `lean_check`

The current extension exposes structured execution results:

```text
success
error
timeout
cancelled
infrastructure_error
```

The interface is deliberately small.

```text
                 lean_check
                     │
              ┌──────┴──────┐
              │             │
        DirectRunner    KernRunner
              │             │
              ▼             ▼
       lake env lean    Kern → Lean
```

This allows the agent-facing interface to remain stable while the execution backend changes.

It also makes it possible to compare:

* direct execution overhead;
* Kern startup overhead;
* Lean execution time;
* failure rates;
* timeout behavior;
* resource consumption.

---

# Evaluation

The project distinguishes several levels of success.

## 1. Formal success

Lean accepts the generated proof.

## 2. Specification fidelity

The proof solves the theorem that the human actually intended to state.

## 3. Human acceptance

A human reviewer considers the formalization and proof acceptable.

## 4. Research usefulness

For open problems, a result may be partial or conditional and still
constitute useful progress.

### Current baseline metrics

The initial evaluation focuses on measurements already captured by the
experiment log:

- proof success rate;
- checks to success;
- time to success;
- total Lean checking time;
- number of Lean errors;
- timeout and infrastructure-error rates;
- success rate by benchmark level;
- direct versus Kern execution overhead.

Additional metrics can be introduced later, including:

- token usage;
- memory consumption;
- sandbox startup overhead;
- human acceptance rate;
- partial or conditional progress on open problems.

### Evaluation results

This section records measurements from completed evaluation campaigns, one table
per benchmark suite. The MiniF2F table below is generated from the raw event
log with:

```bash
python3 scripts/evaluate_minif2f.py report --group category --audit
```

The report aggregates results per *problem* (distinct benchmark file): a
problem counts as solved as soon as at least one of its attempts (experiment
runs) succeeded, and the reported checks / time-to-success are those of the
best (fewest checks) successful attempt. Per-run accounting remains
available in `experiments/metrics/runs.csv` and
`experiments/metrics/summary.json` (`scripts/compute_metrics.py`).

The `Auto` / `Subst` columns split the *solved* proofs by a heuristic scan of
the captured proof bodies (see `classify_proof` in
`scripts/evaluate_minif2f.py`):

- **`Auto` (automation-dispatched)** — the whole proof was closed by standard
  proof automation alone (`omega`, `linarith`, `nlinarith`, `ring`,
  `ring_nf`, `norm_num`, `simp`) in at most three command lines, e.g.
  `omega`, or `rw [...]; norm_num`. The agent recognised the goal as a
  routine arithmetic / algebraic / simplification identity rather than
  having to build an argument.
- **`Subst` (substantive)** — every other solved proof: it required an
  explicit mathematical argument (case analysis, induction, inequalities
  by hand, lemmas applied by name, ...) beyond a single automation call.

This split is a **shape heuristic, not a difficulty judgment**. A high `Subst` share indicates that most
statements needed genuine reasoning rather than trivial automation.

The campaign below was run on **7–8 December 2026** with the Pi agent equipped
with the **Kimi K3** LLM, temporarily made available via ILaaS & GENCI in the
context of an **IA Jam**. A second campaign with **DeepSeek-V4-Flash-0731** from Albert API
is being run on the same benchmark; its results are pending.

Protocol: each problem was first attempted under an indicative **20-minute**
budget; problems that failed were then retried with the budget raised to
**1 hour**. The Lean check budget was capped at **100** in both cases, but the
models stayed far below it (at most 20 checks to success observed). Each Lean
check was capped at **2 minutes** of execution time.

**MiniF2F** (`minif2f/test/`, `google-deepmind/miniF2F` @ `f0a20e14`)

The results are reported with the coarse **category** grouping
(`--group category`), matching the `by.category` aggregates of
`summary.json`. Both tables below share the same rows and columns, so each
category can be compared across models directly. A finer breakdown (e.g.
`amc12a` / `amc12b` shown separately, or all `mathd_*` merged) can be
obtained with `--group prefix`.

**Kimi K3** (512k context window, 64k max output, high reasoning)

| Category            | # problems | Solved | Auto | Subst | Success rate | Mean attempts | Median checks | Median time to success (s) |
| ------------------- | ---------- | ------ | ---- | ----- | ------------ | ------------- | ------------- | -------------------------- |
| aime                | 15 | 15 | 1 | 14 | 100% | 1.00 | 2 | 132 |
| algebra             | 18 | 17 | 2 | 15 | 94.4% | 1.00 | 2 | 192 |
| amc12               | 45 | 40 | 3 | 37 | 88.9% | 1.09 | 2 | 218 |
| imo                 | 19 | 10 | 0 | 10 | 52.6% | 1.47 | 2.5 | 269 |
| imo-shortlist       | 1 | 0 | 0 | 0 | 0% | 2.00 | – | – |
| induction           | 8 | 8 | 1 | 7 | 100% | 1.25 | 3 | 238 |
| mathd-algebra       | 70 | 68 | 42 | 26 | 97.1% | 1.03 | 1 | 58 |
| mathd-numbertheory  | 60 | 60 | 20 | 40 | 100% | 1.02 | 1 | 61 |
| numbertheory        | 8 | 7 | 0 | 7 | 87.5% | 1.12 | 4 | 269 |
| **Total (test)**    | **244** | **225** | **69** | **156** | **92.2%** | **1.08** | **1** | **75** |

**DeepSeek-V4-Flash-0731** (results pending, 131k context window, 32k max output, high reasoning)

Same `--group category` report; to be filled once the campaign completes.
The `# problems` column is model-independent and already set:

| Category            | # problems | Solved | Auto | Subst | Success rate | Mean attempts | Median checks | Median time to success (s) |
| ------------------- | ---------- | ------ | ---- | ----- | ------------ | ------------- | ------------- | -------------------------- |
| aime                | 15 | | | | | | | |
| algebra             | 18 | | | | | | | |
| amc12               | 45 | | | | | | | |
| imo                 | 19 | | | | | | | |
| imo-shortlist       | 1 | | | | | | | |
| induction           | 8 | | | | | | | |
| mathd-algebra       | 70 | | | | | | | |
| mathd-numbertheory  | 60 | | | | | | | |
| numbertheory        | 8 | | | | | | | |
| **Total (test)**    | **244** | | | | | | | |

---

# Design principles

### 1. Human-fixed specification

The theorem statement is fixed before the agent starts.

The agent must not silently modify, weaken, strengthen, or replace the problem.

### 2. Formal verification

A candidate proof is successful only when Lean accepts it.

Lean acceptance establishes that the proof is valid relative to the formal statement that was written. It does not establish that the statement faithfully captures the intended mathematics.

### 3. Trust and human semantic verification

A formally accepted proof is not automatically a trustworthy mathematical artifact.

Trust requires that the development:

* compiles successfully;
* contains no `sorry` or equivalent unverified placeholders;
* uses only the intended foundational axioms ([propext, Classical.choice, Quot.sound] in Lean) and explicitly documented assumptions;
* is reproducible in the recorded environment.

Human judgment remains necessary to verify that the formal statement corresponds to the intended mathematical claim.

### 4. Local-first execution

Proof runs should not require external services or outbound network access.

### 5. Explicit security boundary

Model-generated code should execute inside Kern rather than directly on the host.

### 6. Reproducibility

Lean, Mathlib, and dependency versions are pinned.

### 7. Separation of environment and problem

The immutable image contains Lean and Mathlib; the current theorem and proof remain mutable.

### 8. Minimalism

Sophisticated agent mechanisms should only be introduced after simpler mechanisms have been measured.

### 9. Reusable formal mathematics

The project should distinguish disposable proof artifacts from reusable mathematical content.

When a development contains general mathematics that could be useful beyond the original problem, it should ideally be isolated into a self-contained layer:

* dependencies are isolated from application-specific code;
* the layer exposes a small, well-defined interface;
* it builds against the ambient library alone;
* it can be reused independently of the original application.

The long-term objective is therefore not only to produce proofs that Lean accepts, but to produce **trustworthy and reusable formal mathematics**.


# Status

**Current status: working early prototype**

```text
✓ Lean 4.35.0-rc3 + Mathlib environment
✓ Exact dependency manifest
✓ Pi theorem-solving loop
✓ Lean error → Pi iteration loop
✓ lean_check Pi extension
✓ DirectRunner
✓ Reproducible Lean/Kern image
✓ Mutable Main.lean mounted into immutable image
✓ KernRunner
✓ Experiment logging
✓ Event-log validation
✓ Metric computation
✓ Local LLM (UBS cluster)
✓ Theorem immutability enforcement
✓ Evaluation on reference open-source benchmarks (e.g. MiniF2F)

□ Gather feedback from LMBA mathematicians
□ Experiment with LLMs that were pre-trained on formalization tasks
□ Experiment with multi-agent architectures
□ Combine formal solving with informal solving
□ Human verification workflow
```

The current prototype demonstrates the infrastructure and feedback loop.

It does **not yet demonstrate strong performance on difficult mathematics**. The next objective is to measure the minimal system before adding additional agent complexity.

## References

Selected scientific papers and essays motivating this project and the accompanying
presentation. They are grouped by topic rather than by publication date.

### 1. AI and the practice of mathematical research

These works discuss how AI may change mathematical research, including the role
of human mathematicians, the value of proofs, and the importance of understanding
beyond obtaining a formally correct result.

- **Tao, T. (2026).** *Mathematics in the Age of AI.*
  [arXiv:2608.16753](https://arxiv.org/abs/2608.16753)
  — On the goals and values of mathematical research as AI systems become capable
  of research-level tasks.

- **Thurston, W. P. (1994).** *On Proof and Progress in Mathematics.*
  [Bulletin of the American Mathematical Society, 30(2), 161–177](https://doi.org/10.1090/S0273-0979-1994-00502-6)
  — A foundational perspective on mathematical understanding, communication,
  and progress beyond the production of theorems and proofs.

- **Miller (2026).** *Mathematicians in the Age of AI.*
  [arXiv:2607.08986](https://arxiv.org/abs/2607.08986)
  — A first-hand account of mathematicians working with AI agents, emphasizing human direction of research questions and proof decomposition alongside machine-executed proof construction.

### 2. Human–AI collaboration and research-level formalization

These works explore agent-based workflows in which mathematicians delegate
parts of the formalization or proof search while retaining responsibility for
mathematical direction and the intended result.

- **Ilin (2026).** *Semi-Autonomous Formalization of the Vlasov-Maxwell-Landau Equilibrium.*
  [arXiv:2603.15929](https://arxiv.org/abs/2603.15929)
  — A case study in semi-autonomous formalization, illustrating the roles of
  human supervision, theorem design, and AI-assisted proof construction.

- **Clawristotle.** *Technical report and implementation.*
  [GitHub repository](https://github.com/Vilin97/Clawristotle)
  — A practical example of a human-directed workflow combining coding agents,
  formal proof search, and Lean verification.

### 3. Automated theorem proving and formal proof search

These systems illustrate different approaches to automated proof construction,
from reinforcement-learning-based theorem proving to LLM-driven, multi-agent
search with feedback from Lean.

- **Hubert, T. et al. (2025/2026).** *Olympiad-level formal mathematical
  reasoning with reinforcement learning.*
  [Nature](https://doi.org/10.1038/s41586-025-09833-y)
  — Introduces AlphaProof, which combines reinforcement learning and search
  in a formal Lean environment.

- **Achim, T. et al. (2025).** *Aristotle: IMO-level Automated Theorem Proving.*
  [arXiv:2510.01346](https://arxiv.org/abs/2510.01346)
  — Combines Lean proof search, informal mathematical reasoning, lemma
  generation, and a specialized geometry solver.

- **Tsoukalas, G. et al. (2026).** *Advancing Mathematics Research with
  AI-Driven Formal Proof Search.*
  [Science](https://doi.org/10.1126/science.aej2213)
  · [arXiv:2605.22763](https://arxiv.org/abs/2605.22763)
  — Presents AlphaProof Nexus, an agent framework using Lean feedback for
  large-scale proof search on open mathematical problems.

### 4. Formal verification, autoformalization, and their limitations

These works address the relationship between informal mathematical arguments and their formal counterparts, and explain why checking a formal proof is not the same as validating the original mathematical argument or its intended meaning.

- **Zhang, Y. et al. (2026).** *LeanMarathon: Toward Reliable AI Co-Mathematicians
  through Long-Horizon Lean Autoformalization.*
  [arXiv:2606.05400](https://arxiv.org/abs/2606.05400)
  — A multi-agent framework for research-level formalization using a shared proof blueprint, explicit agent responsibilities, auditing, repair, and incremental proof verification.

- **Bastounis, A., Circelli, F., & Hansen, A. C. (2026).**
  *Navier-Stokes Lost in Translation: Why Lean Verification of AI
  Autoformalisation Does Not Guarantee Correct Natural Language Proofs.*
  [arXiv:2610.08144](https://arxiv.org/abs/2610.08144)
  — Examines semantic mismatches between natural-language arguments and
  their AI-generated Lean formalizations.

### 5. Mathematical research case studies

These papers provide examples of the kinds of mathematical tasks and formalization
challenges that motivate research-oriented proof agents.

- **Ilin (2026).** *Semi-Autonomous Formalization of the Vlasov-Maxwell-Landau
  Equilibrium.*
  [arXiv:2603.15929](https://arxiv.org/abs/2603.15929)
  — A case study involving the formalization of a substantial mathematical
  result in kinetic theory.

- **Tsoukalas, G. et al. (2026).** *Advancing Mathematics Research with
  AI-Driven Formal Proof Search.*
  [arXiv:2605.22763](https://arxiv.org/abs/2605.22763)
  — Evaluates formal proof search on open Erdős problems and OEIS conjectures,
  with applications across several areas of mathematics.

---

**Connection to this project:** These references motivate a lightweight,
research-oriented workflow in which an AI agent explores proof attempts,
Lean checks formal correctness, and the researcher retains control over the
mathematical problem and the scientific direction.