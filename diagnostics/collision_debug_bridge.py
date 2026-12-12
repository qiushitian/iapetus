import numpy as np

from amuse.units import units, constants, nbody_system
from amuse.datamodel import Particles
from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
from amuse.couple.bridge import Bridge

# Initialize Sun and Saturn
solar = Particles(2)
solar.mass = [1, 0.0002858] | units.MSun
solar.radius = 0 | units.km

solar.position = [
    [0, 0, 0],
    [9.5, 0, 0]
] | units.au

solar.velocity = np.zeros((2, 3)) | units.kms

solar[1].vy = (
    constants.G * solar.mass.sum() /
    (9.5 | units.au)
).sqrt()

solar.move_to_center()

# Initialize Iapetus and debris
particles = Particles(2)
particles.mass = [1.81e21, 0] | units.kg
particles.radius = [735, 0] | units.km

particles.position = [
    [0, 0, 0],
    [1400, 0, 0]
] | units.km

particles.velocity = np.zeros((2, 3)) | units.kms

# Initialize surface-crossing debris orbit
v_circ = (
    constants.G * particles[0].mass /
    (1400 | units.km)
).sqrt()

particles[1].vy = 0.7 * v_circ

# Place Iapetus and debris around Saturn
particles.x += solar[1].x + (3.56e6 | units.km)

particles.vy += solar[1].vy + (
    constants.G * (solar[1].mass + particles[0].mass) /
    (3.56e6 | units.km)
).sqrt()

# Initialize solar solver
solar_converter = nbody_system.nbody_to_si(
    solar.mass.sum(),
    9.5 | units.au
)

solar_solver = Ph4(
    solar_converter,
    number_of_workers=1,
    channel_type="sockets"
)

solar_solver.particles.add_particles(solar)
solar_solver.parameters.force_sync = 1

# Initialize Iapetian solver
iapetian_converter = nbody_system.nbody_to_si(
    particles[0].mass,
    1000 | units.km
)

iapetian_solver = Symple(
    iapetian_converter,
    number_of_workers=1,
    channel_type="sockets"
)

iapetian_solver.particles.add_particles(particles)

# Enable collision detection
detector = iapetian_solver.stopping_conditions.collision_detection
detector.enable()

# Initialize Bridge
gravity = Bridge(use_threading=False)

gravity.add_system(solar_solver, (iapetian_solver,))
gravity.add_system(iapetian_solver, (solar_solver,))

gravity.timestep = 1 | units.hour

# Evolve one Bridge step at a time
try:
    for t in range(1, 25):

        gravity.evolve_model(t | units.hour)

        collision = detector.is_set()

        print(
            "Bridge:", gravity.model_time.in_(units.hour),
            "| Solar:", solar_solver.model_time.in_(units.hour),
            "| Iapetian:", iapetian_solver.model_time.in_(units.hour),
            "| Collision:", collision
        )

        if collision:
            print("Colliding particle keys:")
            print(detector.particles(0).key)
            print(detector.particles(1).key)
            break

finally:
    gravity.stop()