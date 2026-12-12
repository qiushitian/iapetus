import numpy as np

from amuse.units import units, constants, nbody_system
from amuse.datamodel import Particles
from amuse.community.symple import Symple

# Initialize Iapetus and debris
particles = Particles(2)
particles.mass = [1.81e21, 0] | units.kg
particles.radius = [735, 0] | units.km

particles.position = [
    [0, 0, 0],
    [1400, 0, 0]
] | units.km

particles.velocity = np.zeros((2, 3)) | units.kms

# Initialize a surface-crossing orbit
v_circ = (
    constants.G * particles[0].mass /
    (1400 | units.km)
).sqrt()

particles[1].vy = 0.7 * v_circ

# Initialize Symple
converter = nbody_system.nbody_to_si(
    particles[0].mass,
    1000 | units.km
)

gravity = Symple(
    converter,
    number_of_workers=1,
    channel_type="sockets"
)

gravity.particles.add_particles(particles)

# Enable collision detection
detector = gravity.stopping_conditions.collision_detection
detector.enable()

# Evolve the system
evolve_to = 1 | units.day

try:
    gravity.evolve_model(evolve_to)

    print("Requested time:", evolve_to.in_(units.hour))
    print("Actual model time:", gravity.model_time.in_(units.hour))
    print("Collision detected:", detector.is_set())

    distance = (
        gravity.particles[1].position -
        gravity.particles[0].position
    ).length()

    print("Final distance:", distance.in_(units.km))

    if detector.is_set():
        print("Colliding particle keys:")
        print(detector.particles(0).key)
        print(detector.particles(1).key)

finally:
    gravity.stop()