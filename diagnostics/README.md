# Collision and Lidov–Kozai diagnostics

Ankita Dasgupta — December 2026

This branch investigates why debris was not colliding with Iapetus and tests collision handling and timestep convergence.

## Files

| Script | Description |
|---|---|
| `collision_debug.py` | Collision detection with Ph4 |
| `collision_debug_symple.py` | Collision detection with Symple |
| `collision_debug_bridge.py` | Bridge synchronization test |
| `collision_debug_bridge_fixed.py` | Modified Bridge with collision handling |
| `collision_debug_bridge_control.py` | Test of surviving particle trajectories |
| `lk_debug_symple_convergence.py` | Symple timestep convergence |
| `lk_debug_bridge.py` | Bridge timestep convergence |
| `../population_pilot.py` | 100-particle test simulation |
| `../run_population.sh` | Batch script for ALICE |

## Collision detection

In our tests, Ph4 did not detect collisions with exactly massless debris, whereas Symple did. Ph4 detected collisions when a small nonzero mass was assigned to the debris.

We therefore use Ph4 for the Sun–Saturn system and Symple for the Iapetus–debris system.

## Bridge

When a collision occurs, Symple stops evolving but Bridge and Ph4 continue. After requesting 192 hours of evolution, we obtained:

| Code | Model time (h) |
|---|---:|
| Bridge | 192 |
| Ph4 | 192 |
| Symple | 1.7754 |

To deal with this, `CollisionBridge` overrides `drift_codes()` so that collisions are recorded and the collided particles are removed within each Bridge step. Symple then continues evolving until both solvers reach the same time.

This has been tested with individual massless debris particles. Population-level testing is ongoing.

## Timestep convergence

The default Symple settings were not reproducing the expected LK eccentricity growth in our test.

For a particle with a = 1200 km, e = 0.01 and i = 60 degrees:

| Symple eta | Collision time (yr) |
|---:|---:|
| 0.005 | 29.2949 |
| 0.0025 | 28.6260 |
| 0.001 | 28.6323 |
| 0.0005 | 28.6369 |

Using eta = 0.001:

| Configuration | Collision time (yr) |
|---|---:|
| Standalone Symple | 28.6323 |
| Bridge (48 h) | 29.2030 |
| Bridge (6 h) | 28.8313 |

For now, we use eta = 0.001 and a Bridge timestep of 6 hours. The latter gives a collision time within 0.7% of the standalone Symple result.

## Population test

Current parameters:

- 100 massless debris particles
- Inclination = 45 degrees
- Initial radii = 1000–1800 km
- Duration = 250 years
- Symple integrator = 2
- Symple eta = 0.001
- Bridge timestep = 6 hours
- Seed = 42

The adaptive timestep parameter is set after adding particles to Symple. Sockets are used instead of MPI spawning due to issues encountered on ALICE.

## Running the code

From the repository root, with the AMUSE environment activated:

```bash
python -u population_pilot.py 250
```

On ALICE:

```bash
sbatch run_population.sh /path/to/conda/environment 250
```

The second argument is the simulation duration in years (default = 250).

To monitor the job:

```bash
squeue -u $USER
tail -f population_JOBID.out
```

Collision data, if any, are saved to:

`output/pilot_100_45deg_250yr/infall_table.ecsv`

Rename the output directory before repeating an identical run.

The current pilot reached 20 simulated years in approximately 25 minutes, with no collisions so far.


