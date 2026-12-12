
import numpy as np
import sys
import time

from amuse.units import units, constants, nbody_system
from amuse.datamodel import Particles
from amuse.community.symple import Symple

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

# Combine all particles
system = solar.copy()
system.add_particles(particles)

saturn_key = solar[1].key
iapetus_key = particles[0].key
debris_key = particles[1].key

# Initialize standalone Symple
converter = nbody_system.nbody_to_si(
    particles[0].mass,
    1000 | units.km
)

gravity = Symple(
    converter,
    number_of_workers=1,
    channel_type="sockets"
)

gravity.particles.add_particles(system)

# Set the adaptive timestep parameter after adding particles
eta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.005

gravity.parameters.timestep_parameter = eta

print("Requested timestep parameter:", eta)
print("Actual timestep parameter:",
      gravity.parameters.timestep_parameter)
print("Fixed timestep:", gravity.parameters.timestep)
print("Integrator:", gravity.parameters.integrator)

# Enable collision detection
detector = gravity.stopping_conditions.collision_detection
detector.enable()

# Calculate debris orbital elements relative to Iapetus
def get_orbital_elements():

    state = gravity.particles.copy()

    saturn = state[state.key == saturn_key][0]
    moon = state[state.key == iapetus_key][0]
    debris = state[state.key == debris_key][0]

    r = (debris.position - moon.position).value_in(units.km)
    v = (debris.velocity - moon.velocity).value_in(units.kms)

    mu = (constants.G * moon.mass).value_in(
        units.km**3 / units.s**2
    )

    # Semi-major axis
    a = 1 / (
        2 / np.linalg.norm(r) - np.dot(v, v) / mu
    )

    # Eccentricity
    h = np.cross(r, v)

    e_vector = (
        np.cross(v, h) / mu
        - r / np.linalg.norm(r)
    )

    e = np.linalg.norm(e_vector)

    # Angular momentum of Iapetus around Saturn
    r_outer = (moon.position - saturn.position).value_in(units.km)
    v_outer = (moon.velocity - saturn.velocity).value_in(units.kms)

    h_outer = np.cross(r_outer, v_outer)

    # Mutual inclination
    cos_i = np.dot(h, h_outer) / (
        np.linalg.norm(h) * np.linalg.norm(h_outer)
    )

    i = np.degrees(np.arccos(np.clip(cos_i, -1, 1)))

    # Pericentre distance
    q = a * (1 - e)

    return a, e, i, q


# Simulation duration in years
duration = float(sys.argv[1]) if len(sys.argv) > 1 else 1

output_times = np.linspace(
    0, duration, int(np.ceil(duration / 0.25)) + 1
)

start = time.perf_counter()

# Evolve the system
try:
    print("Time (yr) | a (km) | e | i (deg) | q (km)")

    for t in output_times:

        if t > 0:
            gravity.evolve_model(t | units.yr)

        a, e, i, q = get_orbital_elements()

        actual_time = gravity.model_time.value_in(units.yr)

        print(
            f"{actual_time:.6f} | "
            f"{a:.4f} | "
            f"{e:.6f} | "
            f"{i:.4f} | "
            f"{q:.4f}"
        )

        if detector.is_set():
            print("Collision detected!")
            print("Collision time:", gravity.model_time.in_(units.yr))
            print("Colliding particle keys:")
            print(detector.particles(0).key)
            print(detector.particles(1).key)
            break

finally:
    gravity.stop()

    print("Runtime (seconds):", time.perf_counter() - start)
