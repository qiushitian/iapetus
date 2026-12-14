Presentation material
This folder has the plots and results from our Iapetus simulations. You don't need to rerun anything on ALICE to use the figures in the slides.
- figures/: final plots for the presentation (extra plots are in figures/backup/).
- data/: collision tables, reconstruction results and convergence tests.
Simulations
We looked at three ways of getting debris onto Iapetus:
- Lidov–Kozai (LK): started with a disk inclined by 45 degrees and looked at eccentricity growth due to Saturn. Including Iapetus's oblateness in the J2 diagnostic strongly suppresses the oscillations. The inclined impacts are also not necessarily equatorial.
- Eccentric debris: started with an equatorial disk and reduced the tangential velocity to 90% of the circular velocity (e = 0.19). Most of the particles that hit Iapetus were already on surface-crossing orbits.
- Subsatellite: started with a circular equatorial disk and added a subsatellite with 1% of Iapetus's mass at 2242.2 km. Its gravitational perturbations cause some of the debris to fall onto Iapetus.
Both equatorial runs use 10,000 massless tracers, initially 1000–1800 km from the centre of Iapetus. We use a spherical radius of 735 km, eta = 0.0005 and a Bridge timestep of 1 hour.
	Eccentric	Subsatellite
Run duration	1 day	7 days
Iapetus impacts	981	1223
Subsatellite impacts	0	2420
Grazing impacts (<=10 degrees)	96.43%	25.18%
Median impact angle	7.50 degrees	17.78 degrees
Largest gap between impact longitudes	2.61 degrees	55.57 degrees


The impact angles and longitudes above assume a 16 h rotation period. We also tested the current synchronous period (79.33 days) in post-processing. The subsatellite impacts become more evenly distributed in longitude for the slower spin.
Ridge reconstruction
We assigned masses to the tracers after the gravity simulations. We tried equal masses and a power-law fragment distribution based on Stickle & Roberts (2018), with diameters of 1 m–1 km and cumulative mass distribution N(>m) proportional to m^(-0.8).

The main plots use the power-law weights (seed 42), a baseline disk mass of 1.81e18 kg, and a deposited bulk density of 644 kg/m^3 (30% porosity). We bin the impacts on the surface, convert the retained mass to volume, redistribute it using a Gaussian kernel (sigma in km), and calculate the elevation using spherical shell volumes. The smoothing conserves volume.

We compare retaining all impacts with retaining only grazing impacts (<=10 degrees). These are two simplified retention assumptions, not a physical impact model.
Same initial disk mass
16 h spin, sigma = 10 km, all impacts retained:
	Eccentric	Subsatellite
Initial disk mass (10^18 kg)	1.81	1.81
Deposited mass (10^17 kg)	1.779	2.232
Peak height (km)	6.46	16.61
Mean-profile FWHM (km)	23.60	23.66
Maximum slope	21.25 degrees	44.91 degrees


The eccentric model produces a more continuous ridge, while the subsatellite produces higher but more localized peaks. With grazing-only retention the peaks are 6.29 and 6.75 km respectively, so the difference in height becomes much smaller.
Same peak height
We also varied disk mass and sigma to see what would be needed to reach a peak of 20 km. For the main comparison we chose sigma = 20 km (broader ridge and less steep slopes). The masses below are calculated from the 20 km target; the trajectories are unchanged.
	Eccentric	Subsatellite
Initial disk mass (10^18 kg)	13.38	5.24
Deposited mass (10^18 kg)	1.32	0.65
Peak height (km)	20	20
Median crest height (km)	8.54	1.14
Mean-profile FWHM (km)	47.35	47.40
Maximum slope	31.05 degrees	31.05 degrees
Coverage above 1 km	100%	51.92%
Coverage above 5 km	85.94%	29.00%
Longest arc above 1 km	360 degrees	115.6 degrees


These are for complete retention, 16 h spin and seed 42. For grazing-only retention the required masses are 14.90e18 and 12.98e18 kg.

Even when the maximum heights are the same, the longitudinal structure is quite different. The subsatellite needs less mass to reach 20 km under complete retention, but this advantage is much smaller for grazing-only retention.
Which figures to use
Plot	What it shows
[Impact statistics](figures/equatorial_impact_statistics.png)	When the debris hits and how grazing the impacts are.
[Impact longitudes](figures/equatorial_landing_longitudes.png)	Where the debris lands.
[Baseline topography](figures/topography_baseline_all_full.png)	Both models at the same disk mass.
[Baseline 3D relief](figures/relief_3d_baseline.png)	3D view of the baseline maps.
[Required disk mass](figures/required_mass_comparison.png)	Mass and slope as a function of sigma for a 20 km peak.
[Height-matched topography](figures/topography_matched_all_full.png)	Both models adjusted to a 20 km peak.
[Height-matched 3D relief](figures/relief_3d_matched.png)	3D view of the height-matched maps.
[Ridge profiles](figures/ridge_profiles.png)	Height along the equator and cross-sections across it.
[Ridge coverage](figures/ridge_coverage.png)	Fraction of the equator above different height thresholds.
[Globes](figures/globes_matched.png)	Reconstructed deposits on a sphere, with true-scale and 5x exaggerated relief.


Cyan = eccentric, orange = subsatellite in the comparison graphs. The terrain colours represent elevation. The unwrapped plots exaggerate the display aspect ratio.
Checks and limitations
- The LK convergence runs gave 29, 27 and 27 impacts out of 100. The impact counts are similar but the timing is sensitive to the numerical settings. See [LK convergence](data/lk_convergence.txt).
- For the 1000-particle equatorial convergence tests we got 94 vs 95 eccentric impacts and 129 vs 129 subsatellite impacts. See [equatorial convergence](data/equatorial_convergence.txt). This does not establish full convergence of the topography.
- We tested 10 random mass assignments with the same impact coordinates. Peak heights vary, but the difference in longitudinal coverage between the two models remains. See [seed results](data/seed_summary.csv).
- The equatorial disk is an initial condition. We don't model how the eccentric disk originally formed, or the full tidal evolution of the subsatellite.
- No debris self-gravity, debris-debris collisions or hydrodynamics in these equatorial runs. The redistribution scale and retention criterion are assumptions. Width and slope mostly depend on the chosen Gaussian kernel.
- The 20 km height is a target, not a prediction. We haven't fitted the models to Cassini topography. The observed ridge width is not necessarily the same as our FWHM, and observed coverage is defined differently from our height-threshold coverage.
Data and scripts
The data/eccentric/ and data/subsatellite/ folders contain initial orbits, collisions and impact geometries for both spin periods. The CSVs contain the ridge summaries and required masses for the different parameters. For the height-matched results, filter the required-mass CSVs by target == 'peak20', spin_h == 16, sigma_km == 20 and the retention model.

The main analysis scripts are compare_equatorial_impacts.py, reconstruct_equatorial_ridge_v2.py, ridge_mass_parameter_study.py and make_presentation_figures.py. The scripts expect the original output/ directory on ALICE; this folder is only a selection of the results for the slides, not the full simulation archive.
Papers
- Ip (2006) — ring origin of the ridge.
- Levison et al. (2011) — infall driven by a subsatellite.
- Dombard et al. (2012) — delayed formation from a disrupted subsatellite.
- Lopez Garcia et al. (2014) — observed ridge heights, widths, slopes and morphology.
- Stickle & Roberts (2018) — fragment sizes and grazing impacts.
For the slides, credit the Cassini images to NASA/JPL-Caltech and cite the relevant AMUSE solvers.