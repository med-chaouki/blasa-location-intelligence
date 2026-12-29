# Data strategy

The initial geographic scope is Casablanca and the initial category is cafés. No real café records or analytical results are included in Phase 0.

For each future dataset, record the provider, license, retrieval date, geographic coverage, coordinate reference system, preparation steps and known limitations. Review source terms before redistribution. Keep raw inputs in `data/raw`, derived outputs in `data/processed` and small documented examples in `data/samples`.

Define each indicator before implementation. Record its units, denominator where relevant, radius or boundary method, sources and limitations. Use an appropriate projected coordinate system for metric calculations or a documented PostGIS geography operation. Compare candidates using the same method and data version.

Check for missing coordinates, duplicate records and coverage gaps during preparation. Report uncertainty and avoid interpreting spatial indicators as predictions of business success.
