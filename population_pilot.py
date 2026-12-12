import numpy as np
import sys
import time

from pathlib import Path
from astropy.table import QTable
import astropy.units as u

from amuse.units import units, nbody_system
from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
from amuse.couple.bridge import Bridge

from initialization import (
    make_system_anki,
    make_debris_disk,
    add_particles_centered_on
)

from stopping_condition import detect_infall


# Simulation parameters
N_DEBRIS = 100
INCLINATION = 45
DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 250
BRIDGE_TIMESTEP = 6 | units.hour
ETA = 0.001

save_dir = Path(
    f"output/pilot_{N_DEBRIS}_{INCLINATION}deg_{DURATION:g}yr"
)

save_dir.mkdir(parents=True, exist_ok=False)

# Initialize Sun, Saturn and Iapetus
system = make_system_anki()

rotate_x = np.radians(INCLINATION)

# Initialize the debris disk
debris_disk = make_debris_disk(
    N_DEBRIS,
    rotate_x=rotate_x,
    test_particles=True,
    seed=42
)

add_particles_centered_on(system, "iapetus", debris_disk)

solar = system[:2]
iapetian = system[2:]

iapetus_key = system[2].key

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
    system[2].mass,
    1000 | units.km
)

iapetian_solver = Symple(
    iapetian_converter,
    number_of_workers=1,
    channel_type="sockets"
)

iapetian_solver.particles.add_particles(iapetian)

iapetian_solver.parameters.integrator = 2
iapetian_solver.parameters.timestep_parameter = ETA

# Initialize channels
solar_channel = solar_solver.particles.new_channel_to(system)

iapetian_channel = (
    iapetian_solver.particles.new_channel_to(system)
)

# Enable collision detection
detector = iapetian_solver.stopping_conditions.collision_detection
detector.enable()


# Collision-aware Bridge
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

            # Only handle collisions involving Iapetus
            if len(first) == 0:
                raise RuntimeError("Empty collision detector")

            for p0, p1 in zip(first, second):

                if iapetus_key not in (p0.key, p1.key):
                    raise RuntimeError("Unexpected collision pair")

            # Copy the impact state before removing debris
            iapetian_channel.copy()

            n_before = len(iapetian_solver.particles)

            # Use the group's existing collision handler
            self.collision_table = detect_infall(
                evolvable=iapetian_solver,
                evolve_to=collision_time,
                particle_set=system,
                stopping_condition=detector,
                channels_to_framework=(iapetian_channel,),
                table=self.collision_table,
                save_dir=save_dir,
                metadata_conflicts="error"
            )

            n_after = len(iapetian_solver.particles)

            if n_after >= n_before:
                raise RuntimeError("Collided debris was not removed")

            print(
                "Collision time:", collision_time.in_(units.yr),
                "| Total impacts:", len(self.collision_table)
            )

            if collision_time >= tend:
                break

        # Check solver synchronization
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

gravity.timestep = BRIDGE_TIMESTEP
gravity.collision_table = QTable()

print("Initial debris:", N_DEBRIS)
print("Inclination:", INCLINATION)
print("Duration:", DURATION, "yr")
print("Bridge timestep:", gravity.timestep)
print("Actual timestep parameter:",
      iapetian_solver.parameters.timestep_parameter)

# Diagnostic outputs approximately every 10 years
step_days = BRIDGE_TIMESTEP.value_in(units.day)

n_steps = int(np.ceil(
    (DURATION | units.yr).value_in(units.day) / step_days
))

output_every = int(round(3652.5 / step_days))

start = time.perf_counter()

# Evolve the debris population
try:

    for step in range(
        output_every,
        n_steps + output_every,
        output_every
    ):

        target = min(step, n_steps) * BRIDGE_TIMESTEP

        gravity.evolve_model(target)

        solar_channel.copy()
        iapetian_channel.copy()

        remaining = len(iapetian_solver.particles) - 1
        impacts = len(gravity.collision_table)

        print(
            "Time:", gravity.model_time.in_(units.yr),
            "| Remaining debris:", remaining,
            "| Total impacts:", impacts,
            "| Collision fraction:", impacts / N_DEBRIS
        )

        if remaining + impacts != N_DEBRIS:
            raise RuntimeError("Particle count mismatch")

        if remaining == 0:
            break

finally:

    # Save the collision table and simulation parameters
    table = gravity.collision_table

    if len(table) > 0:

        table.meta["rotate_x"] = rotate_x * u.rad
        table.meta["rotate_y"] = 0 * u.rad
        table.meta["rotate_z"] = 0 * u.rad

        table.meta["config_dict"] = dict(
            N_DEBRIS=N_DEBRIS,
            INCLINATION=INCLINATION,
            DURATION=DURATION * u.yr,
            BRIDGE_TIMESTEP=BRIDGE_TIMESTEP.as_astropy_quantity(),
            IAPETIAN_TIMESTEP_PARAM=ETA,
            TEST_PARTICLES=True
        )

        table.write(
            save_dir / "infall_table.ecsv",
            overwrite=True
        )

    print("Total impacts:", len(table))
    print("Collision fraction:", len(table) / N_DEBRIS)
    print("Runtime (seconds):", time.perf_counter() - start)

    gravity.stop()