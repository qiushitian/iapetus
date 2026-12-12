#!/bin/bash -l
#SBATCH --job-name=blurmish
#SBATCH --output=%x_%j.out
# #SBATCH --mail-user="s4371585@vuw.leidenuniv.nl"
# #SBATCH --mail-type="ALL"
#SBATCH --mem=1G
#SBATCH --time=4:0:0
#SBATCH --partition=cpu-short
#SBATCH --nodes=1
#SBATCH --ntasks=20
# #SBATCH --hint=nomultithread
# #SBATCH --cpus-per-task=1
#SBATCH --constraint=ib

ml purge
conda activate clymene

export OMPI_MCA_plm=rsh
export OMPI_MCA_plm_rsh_agent=ssh
export OMPI_MCA_btl=self,vader,tcp
export OMPI_MCA_mtl=^ofi

echo "<slurm> [$SHELL] ## job id $SLURM_JOB_ID"
echo "<slurm> [$SHELL] ## host name $HOSTNAME"

DATE=$(date)
echo "<slurm> [$SHELL] ## Run starts at $DATE"

echo
echo
echo

mpirun -n 1 python bmain.py

echo
echo
echo

DATEE=$(date)
echo "<slurm> [$SHELL] ## Run ends at $DATEE"
