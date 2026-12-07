#!/bin/bash
#SBATCH --job-name=boltz2_ly3475766
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l4:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=/delete90d/qyji/boltz_ly3475766/logs/boltz_%j.out
#SBATCH --error=/delete90d/qyji/boltz_ly3475766/logs/boltz_%j.err

set -euo pipefail
export BOLTZ_CACHE=/delete90d/qyji/boltz_cache
export UV_LINK_MODE=copy

echo "Host: $(hostname) | Date: $(date)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

# Ensure mols.tar is completely extracted (recover from any partial extraction)
if [ ! -f /delete90d/qyji/boltz_cache/mols/ALA.pkl ]; then
  rm -rf /delete90d/qyji/boltz_cache/mols
  tar -xf /delete90d/qyji/boltz_cache/mols.tar -C /delete90d/qyji/boltz_cache
fi

# Install boltz into local NVMe /tmp/boltz_venv if not already present on this node
if [ ! -f /tmp/boltz_venv/bin/boltz ]; then
  /novo/users/qyji/.local/bin/uv venv --clear /tmp/boltz_venv --python 3.12
  /novo/users/qyji/.local/bin/uv pip install --python /tmp/boltz_venv/bin/python boltz
fi
/tmp/boltz_venv/bin/python -c "import torch, boltz; print('torch:', torch.__version__, 'cuda:', torch.cuda.is_available())"

/tmp/boltz_venv/bin/boltz predict /delete90d/qyji/boltz_ly3475766/inputs \
  --out_dir /delete90d/qyji/boltz_ly3475766/outputs \
  --cache /delete90d/qyji/boltz_cache \
  --use_msa_server \
  --recycling_steps 3 \
  --diffusion_samples 1 \
  --devices 1 \
  --num_workers 2 \
  --no_kernels \
  --output_format pdb

echo "Finished at $(date)"
