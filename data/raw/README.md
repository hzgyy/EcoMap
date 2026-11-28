# Raw data

Place original iNaturalist CSV files here. The application never overwrites or modifies them.
Large files and documentation included with exports are excluded from Git.

The real data file provided in this workspace is `wallace_falls_obs.csv/observations-823049.csv`.
Note that `wallace_falls_obs.csv` is a directory containing the actual CSV. Its `README.txt` contains metadata, not observation rows.

Register each CSV in the `sources` list in `../trails/trails.json`, specifying its `file` path relative to this directory, a unique `source_id`, `exported_at` (null if unknown), and any known query bounds and parameters.
If an observation appears in multiple CSV files, the observations table is deduplicated while all source associations are retained.

If a repository copy has no real CSV files, the app explicitly reports that no real data is available. Synthetic test data is never automatically imported into the app.
