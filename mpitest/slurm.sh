#!/bin/bash -l
#SBATCH --job-name=testmpi
# #SBATCH --mail-user="s4371585@vuw.leidenuniv.nl"
# #SBATCH --mail-type="ALL"
#SBATCH --output=%j
##SBATCH --output=%x_%j.out
#SBATCH --time=0:2:0
#SBATCH --partition=cpu-short
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --hint=nomultithread
# #SBATCH --cpus-per-task=1
#SBATCH --constraint=ib

ml purge
#ml ALICE AMUSE
conda activate clymene

# echo $(which python)

# export OMP_NUM_THREADS=2
# export OMPI_MCA_rmaps_base_oversubscribe=yes
# export OMPI_MCA_mpi_warn_on_fork=0

# export OMPI_MCA_pml=ob1
# export OMPI_MCA_btl=tcp,self,vader
# export OMPI_MCA_mtl=^ofi

# echo $(set | grep "OMPI_")
# echo
# echo

# ompi_info | grep -E "pml|btl|mtl"
# echo
# echo

mpirun --report-bindings -n 1 python t.py
