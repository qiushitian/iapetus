#!/bin/bash -l
#SBATCH --job-name=50k_real135deg
#SBATCH --output=%x_%j.out
# #SBATCH --mail-user="s4371585@vuw.leidenuniv.nl"
# #SBATCH --mail-type="ALL"
#SBATCH --mem=1G
#SBATCH --time=4:0:0
#SBATCH --partition=cpu-short
#SBATCH --nodes=1
#SBATCH --ntasks=12
# #SBATCH --hint=nomultithread
# #SBATCH --cpus-per-task=1
#SBATCH --constraint=ib

ml purge
conda activate clymene
# export OMPI_MCA_pml=ucx
# export OMPI_MCA_mtl=^ofi

export OMPI_MCA_plm=rsh
export OMPI_MCA_plm_rsh_agent=ssh
export OMPI_MCA_btl=self,vader,tcp
export OMPI_MCA_mtl=^ofi

# echo "[$SHELL] #### Starting Python test"
# echo "[$SHELL] ## I'm $SLURM_JOB_USER on $HOSTNAME and job id $SLURM_JOB_ID"
echo "<slurm> [$SHELL] ## job id $SLURM_JOB_ID"
echo "<slurm> [$SHELL] ## host name $HOSTNAME"
# get the current working directory
# export CWD=$(pwd)
# echo "[$SHELL] ## current working directory: "$CWD

DATE=$(date)
echo "<slurm> [$SHELL] ## Run starts at $DATE"

echo
echo
echo

mpirun -n 1 python nmain.py

echo
echo
echo

DATEE=$(date)
echo "<slurm> [$SHELL] ## Run ends at $DATEE"

# echo "[$SHELL] #### Finished Python test. Have a nice day"
