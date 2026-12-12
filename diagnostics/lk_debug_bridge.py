import numpy as np
import sys
import time

from amuse.units import units, constants, nbody_system
from amuse.datamodel import Particles
from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
from amuse.couple.bridge import Bridge

# Simulation parameters
bridge_hours = float(sys.argv[1]) if len(sys.argv) > 1 else 48
duration = float(sys.argv[2]) if len(sys.argv) > 2 else 250
eta = 0.001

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

# Initial debris orbital parameters
a0 = 1200 | units.km
e0 = 0.01
i0 = np.radians(60)

# Initialize Iapetus and debris
particles = Particles(2)
particles.mass = [1.81e21, 0] | units.kg
particles.radius = [735, 0] | units.km

particles.position = np.zeros((2, 3)) | units.km
particles.velocity = np.zeros((2, 3)) | units.kms

# Initialize debris at apocentre
particles[1].x = a0 * (1 + e0)

v_apo = (
    constants.G * particles[0].mass / a0
    * (1 - e0) / (1 + e0)
).sqrt()

particles[1].vy = v_apo * np.cos(i0)
particles[1].vz = v_apo * np.sin(i0)

# Place Iapetus and debris around Saturn
particles.x += solar[1].x + (3.56e6 | units.km)

particles.vy += solar[1].vy + (
    constants.G * (solar[1].mass + particles[0].mass) /
    (3.56e6 | units.km)
).sqrt()

saturn_key = solar[1].key
iapetus_key = particles[0].key
debris_key = particles[1].key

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

iapetian_solver.parameters.integrator = 2
iapetian_solver.parameters.timestep_parameter = eta

# Enable collision detection
detector = iapetian_solver.stopping_conditions.collision_detection
detector.enable()


# Calculate debris orbital elements relative to Iapetus
def get_orbital_elements():

    solar_state = solar_solver.particles.copy()
    state = iapetian_solver.particles.copy()

    saturn = solar_state[solar_state.key == saturn_key][0]
    moon = state[state.key == iapetus_key][0]
    debris = state[state.key == debris_key][0]

    r = (debris.position - moon.position).value_in(units.km)
    v = (debris.velocity - moon.velocity).value_in(units.kms)

    mu = (constants.G * moon.mass).value_in(
        units.km**3 / units.s**2
    )

    a = 1 / (
        2 / np.linalg.norm(r) - np.dot(v, v) / mu
    )

    h = np.cross(r, v)

    e_vector = (
        np.cross(v, h) / mu
        - r / np.linalg.norm(r)
    )

    e = np.linalg.norm(e_vector)

    r_outer = (moon.position - saturn.position).value_in(units.km)
    v_outer = (moon.velocity - saturn.velocity).value_in(units.kms)

    h_outer = np.cross(r_outer, v_outer)

    cos_i = np.dot(h, h_outer) / (
        np.linalg.norm(h) * np.linalg.norm(h_outer)
    )

    i = np.degrees(np.arccos(np.clip(cos_i, -1, 1)))

    q = a * (1 - e)

    return a, e, i, q


# Collision-aware Bridge
class CollisionBridge(Bridge):

    collision_time = None

    def drift_codes(self, tend):

        solar_solver.evolve_model(tend)

        while True:

            iapetian_solver.evolve_model(tend)

            if not detector.is_set():
                break

            self.collision_time = iapetian_solver.model_time

            first = detector.particles(0)
            second = detector.particles(1)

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

            distance = (p0.position - p1.position).length()

            print("Collision detected!")
            print("Collision time:", self.collision_time.in_(units.yr))
            print("Impact distance:", distance.in_(units.km))

            iapetian_solver.particles.remove_particle(debris)

            if self.collision_time >= tend:
                break

        # Check synchronization
        for solver in [solar_solver, iapetian_solver]:

            difference = abs(
                (solver.model_time - tend).value_in(units.s)
            )

            if difference > 1:
                raise RuntimeError("Solver failed to synchronize")


# Initialize Bridge
gravity = CollisionBridge(use_threading=False)

gravity.add_system(solar_solver, (iapetian_solver,))
gravity.add_system(iapetian_solver, (solar_solver,))

gravity.timestep = bridge_hours | units.hour

# Output approximately every 90 days
duration_days = (duration | units.yr).value_in(units.day)
step_days = bridge_hours / 24

n_steps = int(np.ceil(duration_days / step_days))
output_every = max(1, int(round(90 / step_days)))

print("Bridge timestep:", gravity.timestep.in_(units.hour))
print("Actual timestep parameter:",
      iapetian_solver.parameters.timestep_parameter)
print("Fixed timestep:", iapetian_solver.parameters.timestep)
print("Integrator:", iapetian_solver.parameters.integrator)

start = time.perf_counter()

# Evolve the system
try:
    print("Time (yr) | a (km) | e | i (deg) | q (km)")

    a, e, i, q = get_orbital_elements()

    print(
        f"0.000000 | {a:.4f} | "
        f"{e:.6f} | {i:.4f} | {q:.4f}"
    )

    for step in range(
        output_every, n_steps + output_every, output_every
    ):

        target = min(step, n_steps) * bridge_hours | units.hour

        gravity.evolve_model(target)

        if gravity.collision_time is not None:

            print("Bridge time:", gravity.model_time.in_(units.yr))
            print("Solar time:", solar_solver.model_time.in_(units.yr))
            print("Iapetian time:", iapetian_solver.model_time.in_(units.yr))

            break

        a, e, i, q = get_orbital_elements()

        actual_time = gravity.model_time.value_in(units.yr)

        print(
            f"{actual_time:.6f} | "
            f"{a:.4f} | "
            f"{e:.6f} | "
            f"{i:.4f} | "
            f"{q:.4f}"
        )

finally:
    gravity.stop()

    print("Runtime (seconds):", time.perf_counter() - start)