#!/bin/bash

#SBATCH --job-name=iapetus_pilot
#SBATCH --partition=cpu-zen4
#SBATCH --time=2-00:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --output=population_%j.out
#SBATCH --error=population_%j.err
#SBATCH --mail-type=END,FAIL,TIME_LIMIT_90

set -e

module load Miniforge3/24.11.3-0
eval "$(conda shell.bash hook)"

# Activate the specified Conda environment
conda activate "${1:?Please provide a Conda environment path}"

PYTHON="$CONDA_PREFIX/bin/python"

cd "$SLURM_SUBMIT_DIR"

# Verify environment
hostname
echo "Python: $PYTHON"

"$PYTHON" -c "import numpy, amuse, astropy; print('Environment verified')"

# Run simulation
"$PYTHON" -u population_pilot.py "${2:-250}"