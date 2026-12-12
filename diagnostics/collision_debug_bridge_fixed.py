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
particles = Particles(3)
particles.mass = [1.81e21, 0, 0] | units.kg
particles.radius = [735, 0, 0] | units.km

particles.position = [
    [0, 0, 0],
    [1400, 0, 0],
    [1800, 0, 0]
] | units.km

particles.velocity = np.zeros((3, 3)) | units.kms

# Initialize surface-crossing debris orbit
particles[1].vy = 0.7 * (
    constants.G * particles[0].mass /
    (1400 | units.km)
).sqrt()

# Initialize a stable circular debris orbit
particles[2].vy = (
    constants.G * particles[0].mass /
    (1800 | units.km)
).sqrt()

# Place Iapetus and debris around Saturn
particles.x += solar[1].x + (3.56e6 | units.km)

particles.vy += solar[1].vy + (
    constants.G * (solar[1].mass + particles[0].mass) /
    (3.56e6 | units.km)
).sqrt()

survivor_key = particles[2].key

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

# Initialize collision-aware Bridge
iapetus_key = particles[0].key


class CollisionBridge(Bridge):

    def drift_codes(self, tend):

        solar_solver.evolve_model(tend)

        while True:

            iapetian_solver.evolve_model(tend)

            if not detector.is_set():
                break

            collision_time = iapetian_solver.model_time

            first = detector.particles(0)
            second = detector.particles(1)

            # This diagnostic expects one Iapetus-debris collision
            if len(first) != 1 or len(second) != 1:
                raise RuntimeError("Unexpected collision count")

            p0 = first[0]
            p1 = second[0]

            if p0.key == iapetus_key:
                debris = p1
            elif p1.key == iapetus_key:
                debris = p0
            else:
                raise RuntimeError("Unexpected collision pair")

            print("Collision at:", collision_time.in_(units.hour))
            print("Removing debris:", debris.key)

            iapetian_solver.particles.remove_particle(debris)

            if collision_time >= tend:
                break

        # Check synchronization before returning to Bridge
        for solver in [solar_solver, iapetian_solver]:

            difference = abs(
                (solver.model_time - tend).value_in(units.s)
            )

            if difference > 1:
                raise RuntimeError("Solver failed to synchronize")


gravity = CollisionBridge(use_threading=False)

gravity.add_system(solar_solver, (iapetian_solver,))
gravity.add_system(iapetian_solver, (solar_solver,))

gravity.timestep = 1 | units.hour

# Evolve one Bridge step at a time
try:
    for t in range(1, 25):

        gravity.evolve_model(t | units.hour)

        survivor = iapetian_solver.particles[
            iapetian_solver.particles.key == survivor_key
        ][0]

        moon = iapetian_solver.particles[
            iapetian_solver.particles.key == iapetus_key
        ][0]

        r = survivor.position - moon.position
        v = survivor.velocity - moon.velocity

        print(
            "Bridge:", gravity.model_time.in_(units.hour),
            "| Solar:", solar_solver.model_time.in_(units.hour),
            "| Iapetian:", iapetian_solver.model_time.in_(units.hour),
            "| Remaining debris:", len(iapetian_solver.particles) - 1
        )

        print("Relative position:", r.in_(units.km))
        print("Relative velocity:", v.in_(units.kms))

finally:
    gravity.stop()