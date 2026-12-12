"""
Simulating Iapetus with AMUSE.

Authors: Qiushi Chris Tian
Updated: 2026-12-10

Copyright 2026 Ankita Dasgupta, Audrey Whitmer, and Qiushi Tian

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

import argparse
import os
from pathlib import Path

import astropy.units as u
from astropy.table import QTable
from celluloid import Camera
from matplotlib import patches
from matplotlib.animation import ArtistAnimation
from matplotlib.axes import Axes
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np

from amuse.datamodel import (
    Particle,
    Particles,
    ParticlesSubset,
    AbstractParticleSet
)
from amuse.plot import scatter, UnitlessArgs
from amuse.units import units
from amuse.units.quantities import as_vector_quantity

from deps import get_subplot_mosaic, get_tqdm, pbar
from utils import (
    ORBITAL_ELEMENT_SYMBOLS,
    get_index_from_name,
    get_orbiting_bodies,
    get_orbits_vectorized,
    get_particles_from_dir
)


__all__ = [  # TODO this doesn't solve ipython showing imported stuff when auto-complete
    'animate',
    'animate_3d',
    'get_artists_2d',
    'get_artists_3d',
    'get_tripane_fig_ax',
    'plot_major_orbits',
    'plot_system_energy',
    'plot_saturnian_system',
    'plot_sun_and_planets',
    'solar_saturnian_celluloid',
    'solar_saturnian_frame',
    'tripane_celluloid',
    'tripane_frame'
]


def animate(particlesets, times, figsize=(5, 5), interval=50):
    fig, ax = plt.subplots(figsize=figsize)
    l = []
    for p, t in zip(particlesets, times):
        l.append(get_artists_2d(p, t))

    return ArtistAnimation(fig=fig, artists=l, interval=interval)


def animate_3d(particle_set_list, radius, figsize=(5, 5), interval=50):
    fig = plt.figure(figsize=(5, 5), layout='constrained')
    ax = fig.add_subplot(projection='3d')

    u = np.linspace(0, 2 * np.pi, 30)
    v = np.linspace(0, np.pi, 20)
    x = radius * np.outer(np.cos(u), np.sin(v))
    y = radius * np.outer(np.sin(u), np.sin(v))
    z = radius * np.outer(np.ones_like(u), np.cos(v))

    iapetus_artist = ax.plot_wireframe(x, y, z, colors='navy', alpha=0.2)

    l = []
    for p in particle_set_list:
        l.append(get_artists_3d(p, ax))

    ax.set_aspect('equal')
    # ax.view_init(elev=90, azim=-90)

    return ArtistAnimation(fig=fig, artists=l, interval=50)


def get_artists_2d(particles, t=None):
    iap_x, iap_y = particles[2].x, particles[2].y
    # scatter(particles[0].x, particles[0].y, label='Sun')
    # scatter(particles[1].x, particles[1].y, label='Saturn')
    sca_iape = patches.Circle(
        (0, 0),
        radius=particles[2].radius.value_in(units.km),
        facecolor='r', linewidth=0, alpha=0.5
    )
    plt.gca().add_patch(sca_iape)
    sca_debr = scatter(
        particles[3:-1].x - iap_x, particles[3:-1].y - iap_y,
        label='Debris', c='b', s=1, marker='.',
        alpha=min(1, 2000 / len(particles))  # TODO need another alpha logic
    )
    # sca_test = scatter(
    #     particles[-1].x - iap_x, particles[-1].y - iap_y,
    #     label='Test particle', c='g'
    # )
    ti_artist = plt.text(-20, 150, f'{t.value_in(units.hour):.2f} hr')
    # lgd = plt.legend(bbox_to_anchor=[1.5, 0.6])
    return [
        sca_iape, sca_debr,
        # sca_test,
        ti_artist,
        # lgd
    ]


def get_artists_3d(particle_set, ax):
    index_iapetus = get_index_from_name(particle_set, 'iapetus')
    iapetus = particle_set[index_iapetus]

    disk_xyz = UnitlessArgs.strip(
        particle_set[index_iapetus :].x - iapetus.x,
        particle_set[index_iapetus :].y - iapetus.y,
        particle_set[index_iapetus :].z - iapetus.z,
    )
    disk_artist = ax.scatter(
        *UnitlessArgs.stripped_args,
        label='Debris', c='olive', s=1, marker='.',
        # TODO need another alpha logic
        alpha=min(1, 2000 / len(particle_set[index_iapetus :]))
    )
    
    text_artist = ax.text(
        0, 0, 0,
        f'{particle_set.get_timestamp().value_in(units.day):.0f} d',
        # transform=ax.transAxes
    )

    ax.set_xlabel(f'x {UnitlessArgs.x_label()}')
    ax.set_ylabel(f'y {UnitlessArgs.y_label()}')
    ax.set_zlabel(f'z {UnitlessArgs.z_label()}')

    return [disk_artist, text_artist]


def get_tripane_fig_ax(figsize=(9, 3), layout='constrained'):
    subplot_mosaic = get_subplot_mosaic()
    fig, ax_dict = subplot_mosaic(
        [['sun', 'saturn', 'iapetus']],
        per_subplot_kw={'iapetus': {'projection': '3d'}},
        figsize=figsize,
        layout=layout
    )
    return fig, ax_dict


def plot_major_orbits(
    particle_sets: list[Particles] | str | Path | os.PathLike,
    n: int = None,
) -> tuple[Figure, Axes]:
    if isinstance(particle_sets, (str, Path, os.PathLike)):
        particle_sets = get_particles_from_dir(particle_sets, n=n)
    
    n = len(particle_sets)
    line_width = 1 if n < 1000 else 1000 / n
    
    times = [p.get_timestamp() for p in particle_sets]
    times[0] = times[0].in_(units.s)
    times = as_vector_quantity(times).as_astropy_quantity().to(u.year)

    hosts = []
    if 'sun' in particle_sets[0].name: hosts.append('sun')
    if 'saturn' in particle_sets[0].name: hosts.append('saturn')

    orb_dict_dict = {}
    name_dict_dict = {}
    for host in hosts:
        orb_dict_dict[host], name_dict_dict[host] = get_orbits_vectorized(
            particle_sets, host, n=n
        )
    
    fig, axs = plt.subplots(
        8, len(hosts),
        sharex=True,
        layout='constrained',
        figsize=(4 * len(hosts), 10)
    )

    for i_col, (orb_dict, name_dict) in enumerate(
        zip(orb_dict_dict.values(), name_dict_dict.values())
    ):
        for i_row, (value_name, values) in enumerate(orb_dict.items()):
            axs[i_row, i_col].plot(times, values, linewidth=0.5)
            value_unit = getattr(values, 'unit', None)
            unit_str = f' [{value_unit}]' if value_unit is not None else ''
            if i_col == 0:
                axs[i_row, i_col].set_ylabel(
                    f'{ORBITAL_ELEMENT_SYMBOLS[value_name]}{unit_str}',
                    fontsize=10
                )
        axs[0, i_col].set_title(name_dict['name'])
        axs[-1, i_col].set_xlabel(f'Particle set timestamp [{times.unit}]')
    
    return fig, axs


def plot_system_energy(
    *args,
    time_unit: u.Quantity = u.year,
    energy_unit: u.Quantity = u.J,
    normalize: bool = True,
    xlim: tuple[float, float] | None = None,
) -> tuple[Figure, Axes]:
    table_dict = {}
    for p in args:
        p = Path(p)
        t = QTable.read(p)
        name = p.stem.replace('_', '').replace('solver', '').replace('table', '')
        table_dict[name] = t
    
    n_plots = 3 * len(table_dict)
    fig, axs = plt.subplots(
        n_plots + 1, 1,
        figsize=(4, 1.5 * (n_plots + 1)),
        sharex=True,
        layout='constrained'
    )

    total_across = None
    for i_table, (name, t) in enumerate(table_dict.items()):
        model_time = t['model_time'].to(time_unit)

        for c in t.colnames:
            if c != 'model_time': t[c] = t[c].to(energy_unit)

        t['total_energy'] = t['kinetic_energy'] + t['potential_energy']

        if total_across is None: total_across = t['total_energy']
        else: total_across += t['total_energy']
        
        kept_colnames = ['kinetic_energy', 'potential_energy', 'total_energy']
        if normalize:
            for c in kept_colnames.copy():
                if np.isclose(t[c][0], 0): kept_colnames.remove(c)
                else: t[c] = (t[c] - t[c][0]) / t[c][0]

        for i_col, colname in enumerate(kept_colnames):
            axs[i_table * 3 + i_col].plot(
                model_time, t[colname],
                linewidth=0.1
            )
            axs[i_table * 3 + i_col].set_title(
                f'{name} {colname.replace('_energy', '')}', y=0.8
            )

    if normalize:
        total_across = (total_across - total_across[0]) / total_across[0]

    axs[-1].plot(model_time, total_across, linewidth=0.1)
    axs[-1].set_title('total across')
    axs[-1].set_xlim(xlim)
    axs[-1].set_xlabel(f'Model time [{time_unit}]')
    fig.supylabel(
        '$(E - E_0)$ / $E_0$' if normalize else f'Energies [{energy_unit}]'
    )
    return fig, axs


def plot_saturnian_system(
    particle_set: AbstractParticleSet,
    ax: Axes,
    center_on_saturn: bool = True
) -> None:
    saturn: Particle = get_particle_by_name(particle_set, 'saturn')
    moons: ParticlesSubset = get_orbiting_bodies(particle_set, 'saturn')

    if center_on_saturn:
        saturn_x = 0
        saturn_y = 0
        moon_xs = (moons.x - saturn.x).value_in(units.km)
        moon_ys = (moons.y - saturn.y).value_in(units.km)
    else:
        saturn_x = saturn.x.value_in(units.km)
        saturn_y = saturn.y.value_in(units.km)
        moon_xs = moons.x.value_in(units.km)
        moon_ys = moons.y.value_in(units.km)

    ax.scatter(saturn_x, saturn_y, s=100, c='brown', marker='D', linewidth=0)
    ax.scatter(moon_xs, moon_ys, s=100, c='navy', marker='o', linewidth=0)
    ax.set_xlabel(r'$x$ [km]')
    ax.set_ylabel(r'$y$ [km]')


def plot_sun_and_planets(
    particle_set: AbstractParticleSet,
    ax: Axes,
    center_on_sun: bool = True
) -> None:
    sun: Particle = get_particle_by_name(particle_set, 'sun')
    planets: ParticlesSubset = get_orbiting_bodies(particle_set, 'sun')

    if center_on_sun:
        sun_x = 0
        sun_y = 0
        planet_xs = (planets.x - sun.x).value_in(units.au)
        planet_ys = (planets.y - sun.y).value_in(units.au)
    else:
        sun_x = sun.x.value_in(units.au)
        sun_y = sun.y.value_in(units.au)
        planet_xs = planets.x.value_in(units.au)
        planet_ys = planets.y.value_in(units.au)

    ax.scatter(sun_x, sun_y, s=300, c='orange', marker='*', linewidth=0)
    ax.scatter(planet_xs, planet_ys, s=100, c='brown', marker='D', linewidth=0)
    ax.set_xlabel(r'$x$ [au]')
    ax.set_ylabel(r'$y$ [au]')


def solar_saturnian_celluloid(
    particle_set_list: list[Particles],
    save_path: Path | str | None = None,
    drift: bool = False,
    skip: int = 1,
    interval: int = 200,
    repeat_delay: int = 0,
    repeat: bool = True,
    **save_kwargs
) -> ArtistAnimation | None:
    """
    Solar-saturnian animation with 'celluloid'. Either saved to file or returned.
    Calls `solar_saturnian_frame` for each particle set to update the axes.
    """
    fig, axs = plt.subplots(1, 2, figsize=(8.5, 4), layout='constrained')
    # camera = Camera(fig)

    # if drift:
    #     # Fake plot just to get axis lims
    #     _, fake_ax = plt.subplots()
    #     start_set, end_set = particle_set_list[0], particle_set_list[-1]
    #     diff = end_set.x - start_set.x
    #     diff_norm = np.linalg.norm(diff.value_in(units.km))

    for particle_set in pbar(
        particle_set_list[::skip],
        desc='Animating solar-saturnian system'
    ):
        solar_saturnian_frame(
            particle_set, axs[0], axs[1], center_on_sun=not drift, center_on_saturn=not drift
        )
        # camera.snap()

    return fig, axs  # TODO dev
    

    animation = camera.animate(
        interval=interval,
        repeat_delay=repeat_delay,
        repeat=repeat
    )

    if save_path is not None:
        animation.save(save_path, **save_kwargs)
        plt.close(fig)
    else:
        return camera


def solar_saturnian_frame(
    particle_set: Particles,
    solar_ax: Axes,
    saturnian_ax: Axes,
    center_on_sun: bool = True,
    center_on_saturn: bool = True
) -> None:
    """
    Updates the axes for a single frame of the solar-saturnian animation.
    """
    plot_sun_and_planets(particle_set, solar_ax, center_on_sun=center_on_sun)
    plot_saturnian_system(particle_set, saturnian_ax, center_on_saturn=center_on_saturn)


def tripane_celluloid(
    particle_set_list: list[Particles],
    save_path: Path | str | None = None,
    skip: int = 1,
    set_lim_iapetus: bool = True,
    interval: int = 200,
    repeat_delay: int = 0,
    repeat: bool = True,
    **save_kwargs
) -> ArtistAnimation | None:
    """
    Tripane animation with 'celluloid'. Either saved to file or returned. Calls
    `tripane_frame` for each particle set to update the axes.

    Parameters
    ----------
    particle_set_list : A list of `Particles` objects.
    save_path : Path or str, default=`None`
        The path to save the animation to. If `None`, the
        `ArtistAnimation` object is returned.
    skip : int, default=1
        The number of particle sets to skip between frames.
    set_lim_iapetus : bool, default=True
        Whether to set the x/y/z limits of the iapetus panel.
    interval : int, default=200
        The interval between frames in milliseconds. Passed into
        `matplotlib.animation.ArtistAnimation` through
        `celluloid.Camera.animate`.
    repeat_delay : int, default=0
        The delay between repeats in milliseconds. Passed into
        `matplotlib.animation.ArtistAnimation` through
        `celluloid.Camera.animate`.
    repeat : bool, default=True
        Whether to repeat the animation. Passed into
        `matplotlib.animation.ArtistAnimation` through
        `celluloid.Camera.animate`.
    **save_kwargs
        Additional keyword arguments to pass to
        `matplotlib.animation.Animation.save`: `writer`, `fps`, `dpi`,
        `codec`, `bitrate`, `extra_args`, `metadata`, `extra_anim`, and
        `savefig_kwargs`. See https://matplotlib.org/stable/api/_as_gen/matplotlib.animation.Animation.html#matplotlib.animation.Animation.save
    """
    tqdm = get_tqdm()
    # TODO better total logic?
    save_pbar = tqdm(total=len(particle_set_list[::skip])) if tqdm else None

    # TODO would this work if I move it outside or even into deps.py?
    def _save_progress_callback(current: int, total: int | None) -> None:
        nonlocal save_pbar
        done = current + 1
        if tqdm:
            save_pbar.update(done - save_pbar.n)
        else:
            if total:  # In case `total` is None
                percent = 100 * done / total if total else 100
                end = '\n' if done >= total else ''
                print(
                    f'\rSaving animation: {done}/{total} ({percent:.1f}%)',
                    end=end,
                    flush=True
                )

    fig, ax_dict = get_tripane_fig_ax()
    camera = Camera(fig)

    ax_dict['sun'].set_xlabel(r'$x$ [au]')
    ax_dict['sun'].set_ylabel(r'$y$ [au]')
    ax_dict['sun'].set_xlim(-11, 11)
    ax_dict['sun'].set_ylim(-11, 11)
    ax_dict['sun'].set_aspect('equal')

    ax_dict['saturn'].set_xlabel(r'$x$ [km]')
    ax_dict['saturn'].set_ylabel(r'$y$ [km]')
    ax_dict['saturn'].set_xlim(-4e6, 4e6)
    ax_dict['saturn'].set_ylim(-4e6, 4e6)
    ax_dict['saturn'].set_aspect('equal')

    ax_dict['iapetus'].set_xlabel(r'$x$ [km]')
    ax_dict['iapetus'].set_ylabel(r'$y$ [km]')
    ax_dict['iapetus'].set_zlabel(r'$z$ [km]')
    if set_lim_iapetus:
        ax_dict['iapetus'].set_xlim(-2500, 2500)  ### TODO
        ax_dict['iapetus'].set_ylim(-1800, 1800)
        ax_dict['iapetus'].set_zlim(-1800, 1800)
    ax_dict['iapetus'].set_aspect('equal')

    for p in particle_set_list[::skip]:
        tripane_frame(p, ax_dict)
        camera.snap()

    animation = camera.animate(
        interval=interval,
        repeat_delay=repeat_delay,
        repeat=repeat
    )

    if save_path:
        try:  # TODO move try to include everything after save_pbar creation?
            print(f'Saving animation to: {save_path}')
            animation.save(
                save_path,
                progress_callback=_save_progress_callback,
                **save_kwargs
            )
        finally:
            if save_pbar is not None:
                save_pbar.close()
    else:
        return animation


def tripane_frame(
    particle_set: Particles,
    ax_dict: dict[str, Axes] | None = None,
    disk_bins: int = 40
):
    if ax_dict is None:
        _, ax_dict = get_tripane_fig_ax()

    i_iapetus = get_index_from_name(particle_set, 'iapetus')

    sun = particle_set[get_index_from_name(particle_set, 'sun')]
    saturn = particle_set[get_index_from_name(particle_set, 'saturn')]
    iapetus = particle_set[i_iapetus]
    debris_disk = particle_set[i_iapetus :]
    
    # ----- Sun-centered -----
    ax_dict['sun'].scatter(0, 0, s=300, c='orange', marker='*', linewidth=0)
    ax_dict['sun'].scatter(
        (saturn.x - sun.x).value_in(units.au),
        (saturn.y - sun.y).value_in(units.au),
        s=150, c='brown', marker='D', linewidth=0
    )

    # ----- Saturn-centered -----
    ax_dict['saturn'].scatter(0, 0, s=150, c='brown', marker='D', linewidth=0)
    ax_dict['saturn'].scatter(
        (iapetus.x - saturn.x).value_in(units.km),
        (iapetus.y - saturn.y).value_in(units.km),
        s=250, c='navy', marker='o', alpha=0.5, linewidth=0
    )
    ax_dict['saturn'].text(
        0.5, 1.1,
        f'{particle_set.get_timestamp().value_in(units.day):.1f} d',
        transform=ax_dict['saturn'].transAxes, fontsize=14
    )

    # ----- Iapetus and debris disk in 3D -----
    # Iapetus wireframe calculation
    u = np.linspace(0, 2 * np.pi, 30)
    v = np.linspace(0, np.pi, 20)
    x = iapetus.radius.value_in(units.km) * np.outer(np.cos(u), np.sin(v))
    y = iapetus.radius.value_in(units.km) * np.outer(np.sin(u), np.sin(v))
    z = iapetus.radius.value_in(units.km) * np.outer(np.ones_like(u), np.cos(v))

    # Disk density plotting
    # Relative debris positions (km)
    dx = (debris_disk.x - iapetus.x).value_in(units.km)
    dy = (debris_disk.y - iapetus.y).value_in(units.km)
    dz = (debris_disk.z - iapetus.z).value_in(units.km)

    # Calculate 3D particle density
    positions = np.column_stack((dx, dy, dz))
    H, edges = np.histogramdd(positions, bins=disk_bins)

    # Find the voxel containing each particle
    indices = [
        np.clip(np.digitize(positions[:, i], edges[i]) - 1, 0, H.shape[i] - 1)
        for i in range(3)
    ]
    density = H[indices[0], indices[1], indices[2]]

    # Convert density to alpha
    alpha = 0.05 + 0.95 * density / density.max()

    # Create RGBA colours
    colors = np.zeros((len(dx), 4))
    colors[:, :3] = [0.5, 0.5, 0.0]  # Olive
    colors[:, 3] = alpha

    ax_dict['iapetus'].plot_wireframe(x, y, z, colors='navy', alpha=0.2)
    ax_dict['iapetus'].scatter(dx, dy, dz, c=colors, s=1, marker='.')


##############################################################################

def plot_disk(particles, time=None):
    moon = particles[0]
    debris = particles[1:]

    x = (debris.x - moon.x).value_in(units.km)
    y = (debris.y - moon.y).value_in(units.km)
    R = moon.radius.value_in(units.km)

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(x, y, s=8, label="Debris")
    ax.add_patch(plt.Circle((0, 0), R, color="gray"))

    ax.set_aspect("equal")
    ax.set_xlabel("x rel to Iapetus(km)")
    ax.set_ylabel("y rel to Iapetus(km)")
    ax.set_title(f"Debris disk at t = {time} days" if time is not None
                 else "Debris disk")
    ax.legend()
    plt.show()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='You can make some plots')
    parser.add_argument(
        '-e', '--energy', action='store_true',
        help='Plot the energy of the system'
    )
    parser.add_argument(
        '-m', '--major-orbits', action='store_true',
        help='Plot the orbital elements of the major bodies in the system'
    )
    parser.add_argument(
        '-t', '--tripane', action='store_true',
        help='Plot the tripane views of the system'
    )
    parser.add_argument(
        '-n', '--n-frame', default=None, type=int,
        help='Number of frames'
    )
    parser.add_argument('args', nargs='+', help='Positional argument')
    args = parser.parse_args()

    def _paths_and_save_dir(args):
        paths = [Path(path) for path in args.args]
        return paths, paths[-1].parent

    if args.energy:
        paths, save_dir = _paths_and_save_dir(args)
        energy_fig, energy_ax = plot_system_energy(
            *paths, normalize=True,
            # xlim=[0, 1]
        )
        energy_fig.savefig(save_dir / 'energy.pdf')
        plt.show()
        plt.close(energy_fig)
    
    if args.major_orbits:
        paths, save_dir = _paths_and_save_dir(args)
        major_bodies_fig, major_bodies_ax = plot_major_orbits(
            *paths, n=args.n_frame
        )
        major_bodies_fig.savefig(save_dir / 'major-orbits.pdf')
        plt.show()
        plt.close(major_bodies_fig)
    
    if args.tripane:
        paths, save_dir = _paths_and_save_dir(args)
        particle_set_list = get_particles_from_dir(paths[0], n=args.n_frame)
        tripane_celluloid(
            particle_set_list,
            save_path=save_dir / 'tripane.mp4',
            skip=max(1, len(particle_set_list) // 200),
            fps=18
        )
        print(f'Tripane animation saved to: {save_dir / "tripane.mp4"}')
