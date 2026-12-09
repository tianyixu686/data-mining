#!/usr/bin/env bash
#SBATCH --job-name=purchase-wide-deep
#SBATCH --partition=debug
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=12G
#SBATCH --time=00:25:00

# Submit from the repository root with sbatch experiments/run_purchase_prediction.slurm.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 WIDE_DEEP_DEVICE=cuda
export PREDICTION_OUTPUT="${PREDICTION_OUTPUT:-$PWD/experiments/output}"
"${PYTHON_BIN:-python}" -u experiments/05_purchase_prediction.py
