import os
import sys
from pathlib import Path
import sqlalchemy
from sqlalchemy import text

from vayumarg.core.config import settings

db_url = os.getenv("DATABASE_URL") or settings.DATABASE_URL
engine = sqlalchemy.create_engine(db_url)

with engine.connect() as conn:
    tables = conn.execute(
        text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;")
    ).fetchall()
    print("Tables in public schema:")
    for t in tables:
        print(f"  - {t[0]}")

    storms_count = conn.execute(text("SELECT count(*) FROM storms;")).scalar()
    print(f"\nTotal storms in DB: {storms_count}")

    # Check storm_identifiers or similar
    for tname in ["storm_identifiers", "storm_names", "source_assets", "track_observations"]:
        if any(t[0] == tname for t in tables):
            cols = conn.execute(
                text(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{tname}' ORDER BY ordinal_position;")
            ).fetchall()
            print(f"\nSchema of {tname}:")
            for c, d in cols:
                print(f"  - {c}: {d}")

    # Inspect agency wind coverage in track_observations
    wind_stats = conn.execute(
        text("""
        SELECT 
            count(*) as total_obs,
            count(wind_speed_knots) as has_wind_speed,
            count(original_wind_speed) as has_original_wind,
            count(averaging_period) as has_averaging_period,
            count(central_pressure_hpa) as has_pressure,
            count(wmo_agency) as has_wmo_agency
        FROM track_observations;
        """)
    ).fetchone()
    print(f"\nObservation wind stats:\n  total={wind_stats[0]}, wind_speed_knots={wind_stats[1]}, original_wind={wind_stats[2]}, averaging_period={wind_stats[3]}, pressure={wind_stats[4]}, wmo_agency={wind_stats[5]}")

    # Inspect averaging_period breakdown
    avg_periods = conn.execute(
        text("SELECT averaging_period, count(*) FROM track_observations GROUP BY averaging_period ORDER BY count(*) DESC;")
    ).fetchall()
    print("\nAveraging period breakdown:")
    for p, c in avg_periods:
        print(f"  - {p}: {c}")

    # Inspect source agency distribution
    agencies = conn.execute(
        text("SELECT source_agency, count(*) FROM track_observations GROUP BY source_agency ORDER BY count(*) DESC;")
    ).fetchall()
    print("\nSource agency breakdown in track_observations:")
    for agency, count in agencies:
        print(f"  - {agency}: {count}")

    # Inspect storm_aliases
    cols = conn.execute(
        text("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'storm_aliases' ORDER BY ordinal_position;")
    ).fetchall()
    print("\nstorm_aliases schema:")
    for c, d in cols:
        print(f"  - {c}: {d}")

    sample_aliases = conn.execute(text("SELECT * FROM storm_aliases LIMIT 5;")).fetchall()
    print("Sample storm_aliases:")
    for a in sample_aliases:
        print(f"  {a}")

    focal_aliases = conn.execute(
        text("SELECT sa.agency_storm_id, sa.agency_storm_name, sa.source_agency, s.canonical_name FROM storm_aliases sa JOIN storms s ON sa.storm_id=s.id WHERE s.canonical_name IN ('BIPARJOY', 'AMPHAN');")
    ).fetchall()
    print("Focal storm aliases:")
    for a in focal_aliases:
        print(f"  {a}")

    # Inspect observations for Biparjoy and Amphan by agency
    for storm_name in ['AMPHAN', 'BIPARJOY']:
        print(f"\n--- Observation breakdown for {storm_name} ---")
        rows = conn.execute(
            text("""
            SELECT o.source_agency, o.averaging_period, count(*), 
                   count(o.wind_speed_knots) as has_wind,
                   min(o.observation_time_utc), max(o.observation_time_utc)
            FROM track_observations o
            JOIN storms s ON o.storm_id = s.id
            WHERE s.canonical_name = :sname
            GROUP BY o.source_agency, o.averaging_period
            ORDER BY o.source_agency;
            """),
            {"sname": storm_name}
        ).fetchall()
        for r in rows:
            print(f"  Agency: {r[0]}, Averaging: {r[1]}, Total: {r[2]}, Valid Wind: {r[3]}, Range: {r[4]} to {r[5]}")



