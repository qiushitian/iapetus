import sys

import logging
logging.basicConfig(
    filename='log.log',
    format='%(asctime)s\t%(levelname)s\t%(name)s\t%(message)s',
    level=0
)
logger = logging.getLogger(__name__)

from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
from amuse.units import units, constants, nbody_system

from initialization import (
    add_particles_centered_on,
    # make_bridge,
    make_debris_disk,
    # make_solver_and_channel,
    make_system_anki
)

system = make_system_anki(
    sun_mass = 1 | units.MSun,
    saturn_mass = 5.683e26 | units.kg,
    iapetus_mass = 1.81e21 | units.kg,
    sun_saturn_distance = 9.5 | units.au,
    saturn_iapetus_distance = 3.56e6 | units.km
)
debris_disk = make_debris_disk(
    1000,
    test_particles=True
)
add_particles_centered_on(system, 'iapetus', debris_disk)

solar_system = system[:2]
iap_system = system[2:]


converter = nbody_system.nbody_to_si(system[0].mass, 10 | units.au)
solar_solver = Ph4(converter, redirection='none', channel_type='sockets')

converter = nbody_system.nbody_to_si(system[2].mass, 2000 | units.km)
iap_solver = Symple(converter, number_of_workers=10, redirection='none', channel_type='sockets')
print(iap_solver)

print('add sun sat to solar solve')
solar_solver.particles.add_particles(solar_system)
solar_solver.commit_particles()
print('done')

print('add disk to iap solve')
iap_solver.particles.add_particles(iap_system)
iap_solver.commit_particles()
print('done')


print('make sol channel')
from_solar = solar_solver.particles.new_channel_to(system)

print('make moon channel')
from_iap = iap_solver.particles.new_channel_to(system)

print('channels done')

solar_solver.stop()
iap_solver.stop()

sys.exit(0)
