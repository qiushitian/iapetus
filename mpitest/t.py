
# import os
# try:
#     print(os.environ['SLURM_JOB_CPUS_PER_NODE'])
# finally:
#     ...
# try:
#     print(os.environ['SLURM_CPUS_PER_TASK'])
# finally:
#     ...
import logging
logging.basicConfig(
    filename='log.log',
    format='%(asctime)s\t%(levelname)s\t%(name)s\t%(message)s',
    level=0
)
logger = logging.getLogger(__name__)

from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
ph4 = Ph4(redirection='none')
p = Symple(
    number_of_workers=4, redirection='none',
    # channel_type="sockets"
)

