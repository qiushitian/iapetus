import os
import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from amuse.community.ph4 import Ph4
from amuse.community.symple import Symple
from amuse.community.huayno import Huayno
from amuse.datamodel import Particles, ParticleInformationChannel
from amuse.units.quantities import ScalarQuantity
from amuse.units import units, constants, nbody_system
from amuse.io import read_set_from_file, write_set_to_file

try:
    from tqdm import tqdm
    NOTQ = False
except ModuleNotFoundError:
    tqdm = lambda x: x
    NOTQ = True


def save_snapshot(particles, time, index, outdir, prefix=''):
    """
    Write a time-stamped particle snapshot to a unique file.

    Parameters
    ----------
    particles : amuse.datamodel.Particles
        Particle set to save.
    time : amuse.units.quantities.ScalarQuantity
        Simulation time, attached via `savepoint`.
    index : int
        Snapshot index, used for the unique file name.
    outdir : str
        Output directory. Created if missing.
    prefix : str, optional, default=''
        File name prefix.

    Returns
    -------
    path : str
        Path of the written file.
    """
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f'{prefix}snapshot_{index:06d}.amuse')
    write_set_to_file(
        particles.savepoint(time), path,
        format='amuse',
        overwrite_file=True,
    )
    return path

def make_system_simple(
    N: int = 300,
    iapetus_mass=1.81e21 | units.kg,
    iapetus_radius=735 | units.km,
    test_mass=0 | units.kg,
    tangential_fraction: float = 0.1,
    seed: int = 42,
) -> Particles:
    a = Particles(1 + N)
    a.name = ['iapetus'] + [f'debris_{i}' for i in range(N)]
    a.mass = ([iapetus_mass.value_in(units.kg)] + [test_mass.value_in(units.kg)] * N) | units.kg
    a.radius = ([iapetus_radius.value_in(units.km)] + [0] * N) | units.km
    a.collided = False

    a.position = [[0, 0, 0]] * (1 + N) | units.km
    a.velocity = [[0, 0, 0]] * (1 + N) | units.kms

    rng = np.random.default_rng(seed)
    r = rng.uniform(1000, 1800, N) | units.km
    theta = rng.uniform(0, 2 * np.pi, N)

    # circular speed at r, scaled down -> nearly radial plunge, pericenter << R
    v = tangential_fraction * (constants.G * iapetus_mass / r).sqrt()

    d = a[1:]
    d.x = r * np.cos(theta)
    d.y = r * np.sin(theta)
    d.z = 0 | units.km
    d.vx = -v * np.sin(theta)
    d.vy = v * np.cos(theta)
    d.vz = 0 | units.kms
    # Iapetus is the only massive body, so it stays at the origin; no recentering needed
    return a


if __name__ == '__main__':
    fn = 'para_test.log'
    log_path = Path(fn)
    if log_path.exists(): log_path.unlink()
    logging.basicConfig(
        filename=fn,
        format='%(asctime)s\t%(levelname)s\t%(name)s\t%(message)s',
        level=0
    )
    logger = logging.getLogger(__name__)

    outdir = 'output/elko-para-ph4'

    system = make_system_simple(
        N=10,
        test_mass=0 | units.kg,
        # tangential_fraction=1
    )
    converter = nbody_system.nbody_to_si(system.mass.sum(), 1000 | units.km)

    grav = Symple(
        convert_nbody=converter, redirection='none',
        # mode="SHARED2_COLLISION",
        # number_of_workers=2,
        # channel_type='sockets',
        # hostname="127.0.0.56"
    )
    # grav.parameters.timestep_parameter = 0.01
    grav.particles.add_particles(system)
    # grav.commit_particles()

    cd = grav.stopping_conditions.collision_detection
    cd.enable()

    channel = grav.particles.new_channel_to(system)

    dt = 30 | units.minute
    end_time = 2.5 | units.hour
    n_steps = round(end_time.value_in(units.s) / dt.value_in(units.s))

    save_snapshot(system, 0 | units.s, 0, outdir)

    for i in tqdm(range(1, n_steps + 1)):
        time = i * dt
        # if NOTQ: print(time)
        while grav.model_time < time:
            grav.evolve_model(time)
            if cd.is_set():
                p1, p2 = cd.particles(0), cd.particles(1)
                for a_, b_ in zip(p1, p2):
                    debris = b_ if a_.mass > b_.mass else a_
                    # print(f'hit: {debris.key} at {grav.model_time.in_(units.s)}')
                    system[system.key == debris.key].collided = True
                    grav.particles.remove_particle(debris)
                channel = grav.particles.new_channel_to(system)  # rebuild after removal
        channel.copy()
        save_snapshot(system, time, i, outdir)

    # print('collided:', system.collided.sum(), 'of', len(system) - 1)
    grav.stop()
