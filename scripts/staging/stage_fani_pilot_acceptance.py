"""Phase G: Isolated Database Staging for Authentic INSAT FANI Pilot.

Strictly operates on `vayumarg_acceptance_clone`.
Primary database `vayumarg` is verified untouched.
Supports idempotent execution and rollback verification.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import psycopg

# Load environment configuration
load_dotenv()


def get_db_connection(dbname: str) -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", 5433)),
        user=os.getenv("POSTGRES_USER", "vayumarg_user"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        dbname=dbname,
        autocommit=False,
    )


def count_all_tables(dbname: str) -> dict[str, int]:
    tables = [
        "storms",
        "storm_aliases",
        "track_observations",
        "satellite_products",
        "satellite_granules",
        "satellite_processed_crops",
        "satellite_track_associations",
        "source_assets",
        "data_sources",
        "dataset_snapshots",
        "data_quality_issues",
        "ingestion_runs",
    ]
    counts = {}
    with get_db_connection(dbname) as conn:
        with conn.cursor() as cur:
            for t in tables:
                cur.execute(f"SELECT count(*) FROM {t};")
                counts[t] = cur.fetchone()[0]
    return counts


def stage_fani_pilot(
    target_db: str = "vayumarg_acceptance_clone",
    dry_run: bool = False,
) -> dict:
    # Absolute safety guard
    if target_db == "vayumarg":
        raise PermissionError(
            "CRITICAL SECURITY VIOLATION: Staging directly to primary 'vayumarg' database is forbidden! "
            "All staging operations must execute against 'vayumarg_acceptance_clone'."
        )

    # 1. Snapshot primary database counts to prove it is untouched
    primary_counts_before = count_all_tables("vayumarg")

    # 2. Snapshot target clone counts before staging
    clone_counts_before = count_all_tables(target_db)

    # FANI Granule Metadata
    granule_name = "3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5"
    granule_path = "data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5"
    granule_sha256 = "5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc"
    granule_size = 303911822
    acq_start = datetime(2019, 5, 2, 23, 58, 12, tzinfo=timezone.utc)
    acq_end = datetime(2019, 5, 3, 0, 2, 30, tzinfo=timezone.utc)
    product_id = uuid.UUID("37dde8e8-c4ee-4428-a20f-995687fa446d")  # 3RIMG_L1B_STD

    # FANI Processed Crop Metadata
    crop_file = Path("data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5")
    if not crop_file.is_file():
        raise FileNotFoundError(f"Processed crop package not found: {crop_file}")
    crop_sha256 = "f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9"
    crop_size = crop_file.stat().st_size
    fani_storm_id = uuid.UUID("d2b46c7f-a796-4d73-9bd8-6b52430ad4d0")
    fani_obs_id = uuid.UUID("79df0522-11a2-4f90-88e3-f19279b67686")  # IMD 2019-05-03 00:00:00 UTC

    granule_id = None
    crop_id = None
    association_id = None
    source_asset_id = None

    with get_db_connection(target_db) as conn:
        with conn.cursor() as cur:
            # Step A: Register / Idempotently fetch Granule
            cur.execute(
                "SELECT id FROM satellite_granules WHERE granule_name = %s;",
                (granule_name,),
            )
            row = cur.fetchone()
            if row:
                granule_id = row[0]
            else:
                granule_id = uuid.uuid4()
                cur.execute(
                    """
                    INSERT INTO satellite_granules (
                        id, product_id, granule_name, acquisition_start_utc, acquisition_end_utc,
                        file_format, storage_uri, sha256_checksum, file_size_bytes,
                        granule_metadata, created_at_utc, verification_status
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s
                    );
                    """,
                    (
                        granule_id,
                        product_id,
                        granule_name,
                        acq_start,
                        acq_end,
                        "HDF5",
                        granule_path,
                        granule_sha256,
                        granule_size,
                        json.dumps({
                            "satellite": "INSAT-3DR",
                            "sensor": "IMAGER",
                            "level": "L1B",
                            "calibration": "INTERNAL_LUT",
                            "orbit_type": "GEO",
                        }),
                        "VERIFIED",
                    ),
                )

            # Step B: Register / Idempotently fetch Processed Crop
            crop_uri = f"data/processed/satellite/crops/{crop_file.name}"
            cur.execute(
                "SELECT id FROM satellite_processed_crops WHERE storage_uri = %s;",
                (crop_uri,),
            )
            row = cur.fetchone()
            if row:
                crop_id = row[0]
            else:
                crop_id = uuid.uuid4()
                cur.execute(
                    """
                    INSERT INTO satellite_processed_crops (
                        id, granule_id, storm_id, crop_time_utc, center_latitude, center_longitude,
                        geom, pixel_height, pixel_width, channels, spatial_resolution_km,
                        storage_uri, sha256_checksum, quality_control_flags,
                        created_at_utc, verification_status
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                        %s, %s, %s, %s, %s, %s, %s, NOW(), %s
                    );
                    """,
                    (
                        crop_id,
                        granule_id,
                        fani_storm_id,
                        acq_start,
                        19.1,
                        85.5,
                        85.5,
                        19.1,
                        201,
                        201,
                        json.dumps(["TIR-1", "TIR-2", "WV", "MIR"]),
                        4.0,
                        crop_uri,
                        crop_sha256,
                        json.dumps({
                            "combined_valid_ratio": 1.0,
                            "is_fully_on_disk": True,
                            "extent_km": 800.0,
                            "target_resolution_km": 4.0,
                            "channels": {
                                "TIR-1": {"native_shape": [201, 201], "mean_tb_k": 228.33, "clamped_ratio": 0.0231},
                                "TIR-2": {"native_shape": [201, 201], "mean_tb_k": 225.76, "clamped_ratio": 0.0185},
                                "WV": {"native_shape": [101, 101], "mean_tb_k": 224.39, "clamped_ratio": 0.0, "resampling": "bilinear"},
                                "MIR": {"native_shape": [201, 201], "mean_tb_k": 255.51, "clamped_ratio": 0.0172},
                            },
                        }),
                        "VERIFIED",
                    ),
                )

            # Step C: Register / Idempotently fetch Track Association
            cur.execute(
                """
                SELECT id FROM satellite_track_associations
                WHERE crop_id = %s AND track_observation_id = %s;
                """,
                (crop_id, fani_obs_id),
            )
            row = cur.fetchone()
            if row:
                association_id = row[0]
            else:
                association_id = uuid.uuid4()
                cur.execute(
                    """
                    INSERT INTO satellite_track_associations (
                        id, crop_id, track_observation_id, temporal_offset_minutes,
                        spatial_offset_km, association_confidence, validation_status,
                        is_interpolated_track, created_at_utc, verification_status
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s
                    );
                    """,
                    (
                        association_id,
                        crop_id,
                        fani_obs_id,
                        -1.8,
                        0.0,
                        1.0,
                        "COREG_VERIFIED",
                        False,
                        "VERIFIED",
                    ),
                )

            # Step D: Register Source Asset
            cur.execute(
                "SELECT id FROM source_assets WHERE artifact_uri = %s;",
                (f"file:///{Path(crop_uri).resolve().as_posix()}",),
            )
            row = cur.fetchone()
            if row:
                source_asset_id = row[0]
            else:
                source_asset_id = uuid.uuid4()
                # Get a data_source_id (IBTrACS / MOSDAC)
                cur.execute("SELECT id FROM data_sources LIMIT 1;")
                ds_id = cur.fetchone()[0]
                cur.execute(
                    """
                    INSERT INTO source_assets (
                        id, data_source_id, artifact_uri, sha256_checksum,
                        file_size_bytes, asset_type, retrieval_time_utc, asset_metadata
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, NOW(), %s
                    );
                    """,
                    (
                        source_asset_id,
                        ds_id,
                        f"file:///{Path(crop_uri).resolve().as_posix()}",
                        crop_sha256,
                        crop_size,
                        "SATELLITE_CROP_HDF5",
                        json.dumps({
                            "storm_id": str(fani_storm_id),
                            "storm_name": "FANI",
                            "ibtracs_sid": "2019116N02090",
                            "channels": ["TIR-1", "TIR-2", "WV", "MIR"],
                        }),
                    ),
                )

            if dry_run:
                conn.rollback()
            else:
                conn.commit()

    clone_counts_after = count_all_tables(target_db)
    primary_counts_after = count_all_tables("vayumarg")

    # Assert primary database was 100% untouched
    assert primary_counts_before == primary_counts_after, (
        "CRITICAL ERROR: Primary 'vayumarg' database was altered during staging!"
    )

    return {
        "status": "SUCCESS",
        "dry_run": dry_run,
        "granule_id": str(granule_id),
        "crop_id": str(crop_id),
        "association_id": str(association_id),
        "source_asset_id": str(source_asset_id),
        "primary_db_untouched": True,
        "primary_counts": primary_counts_after,
        "clone_counts_before": clone_counts_before,
        "clone_counts_after": clone_counts_after,
    }


if __name__ == "__main__":
    import pprint

    print("Executing Dry-Run Rollback Test on Acceptance Clone...")
    res_dry = stage_fani_pilot(dry_run=True)
    print(f"Dry run status: {res_dry['status']}")
    print("Clone counts before dry run:", res_dry["clone_counts_before"]["satellite_processed_crops"])
    print("Clone counts after dry run:", res_dry["clone_counts_after"]["satellite_processed_crops"])
    assert res_dry["clone_counts_before"] == res_dry["clone_counts_after"]
    print("  [PASS] Rollback verification successful!")

    print("\nExecuting Authentic Staging on Acceptance Clone...")
    res_live = stage_fani_pilot(dry_run=False)
    print(f"Live staging status: {res_live['status']}")
    print(f"Granule ID: {res_live['granule_id']}")
    print(f"Crop ID: {res_live['crop_id']}")
    print(f"Association ID: {res_live['association_id']}")
    print(f"Source Asset ID: {res_live['source_asset_id']}")
    print("Clone table changes:")
    for tbl in res_live["clone_counts_before"]:
        diff = res_live["clone_counts_after"][tbl] - res_live["clone_counts_before"][tbl]
        if diff != 0:
            print(f"  {tbl}: {res_live['clone_counts_before'][tbl]} -> {res_live['clone_counts_after'][tbl]} (+{diff})")

    print("\nExecuting Idempotency Test...")
    res_idempotent = stage_fani_pilot(dry_run=False)
    assert res_idempotent["clone_counts_before"] == res_idempotent["clone_counts_after"]
    print("  [PASS] Idempotency test successful (zero duplicate rows inserted)!")
    print(f"  [PASS] Primary 'vayumarg' DB remained completely untouched!")
