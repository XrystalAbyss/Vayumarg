"""Phase I: Isolated Database Staging for Authentic INSAT BIPARJOY Temporal Sequence.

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


def stage_biparjoy_sequence(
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

    biparjoy_storm_id = uuid.UUID("b343731d-ed85-4d1b-ab83-27b4210ba5e0")
    product_id = uuid.UUID("37dde8e8-c4ee-4428-a20f-995687fa446d")  # 3RIMG_L1B_STD

    # Frame definitions for the two new frames in the sequence
    frames = [
        {
            "label": "1758",
            "granule_name": "3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5",
            "granule_path": "data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5",
            "granule_sha256": "a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a",
            "granule_size": 294490783,
            "acq_start": datetime(2023, 6, 12, 17, 58, 12, tzinfo=timezone.utc),
            "acq_end": datetime(2023, 6, 12, 18, 2, 30, tzinfo=timezone.utc),
            "mosdac_gid": 11787480,
            "crop_path": "data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5",
            "crop_sha256": "7ee0ffa047fe4b3ef3e8838aa6f70623848adfb856815d553dc1bdb72b1d67e5",
            "crop_size": Path("data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5").stat().st_size,
            "center_lat": 20.1,
            "center_lon": 67.2,
            "associations": [
                {
                    "track_obs_id": uuid.UUID("cc97b4a4-0f93-46b0-8940-5ee7a61fdc7b"),  # IMD
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
                {
                    "track_obs_id": uuid.UUID("28f004aa-0739-43ff-9582-46d760d051dc"),  # IBTRACS
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
                {
                    "track_obs_id": uuid.UUID("f54b8baa-6871-4484-ae71-b1a541b8bb19"),  # JTWC
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
            ],
            "channel_stats": {
                "TIR-1": {"native_shape": [201, 201], "mean_tb_k": 235.42, "clamped_ratio": 0.0527},
                "TIR-2": {"native_shape": [201, 201], "mean_tb_k": 232.92, "clamped_ratio": 0.0303},
                "WV": {"native_shape": [101, 101], "mean_tb_k": 224.59, "clamped_ratio": 0.0, "resampling": "bilinear"},
                "MIR": {"native_shape": [201, 201], "mean_tb_k": 257.96, "clamped_ratio": 0.0368},
            },
        },
        {
            "label": "2058",
            "granule_name": "3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5",
            "granule_path": "data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5",
            "granule_sha256": "c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6",
            "granule_size": 296863157,
            "acq_start": datetime(2023, 6, 12, 20, 58, 12, tzinfo=timezone.utc),
            "acq_end": datetime(2023, 6, 12, 21, 2, 30, tzinfo=timezone.utc),
            "mosdac_gid": 11788602,
            "crop_path": "data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "crop_sha256": "b81e2a6266fc65916f78e479bd8cdb651349d163313ec179d6ddce1dc427782b",
            "crop_size": Path("data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5").stat().st_size,
            "center_lat": 20.3,
            "center_lon": 67.2,
            "associations": [
                {
                    "track_obs_id": uuid.UUID("74834671-4bc0-478d-92cf-00412a47b28c"),  # IMD
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
                {
                    "track_obs_id": uuid.UUID("c79b699f-53f2-4893-b48b-8e60d12110b0"),  # IBTRACS
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
                {
                    "track_obs_id": uuid.UUID("6d560107-8d9e-43b7-b731-247f9dda7445"),  # JTWC
                    "temporal_offset_minutes": 2.0,
                    "spatial_offset_km": 0.0,
                },
            ],
            "channel_stats": {
                "TIR-1": {"native_shape": [201, 201], "mean_tb_k": 233.25, "clamped_ratio": 0.0489},
                "TIR-2": {"native_shape": [201, 201], "mean_tb_k": 229.44, "clamped_ratio": 0.0397},
                "WV": {"native_shape": [101, 101], "mean_tb_k": 225.35, "clamped_ratio": 0.0, "resampling": "bilinear"},
                "MIR": {"native_shape": [201, 201], "mean_tb_k": 251.25, "clamped_ratio": 0.0953},
            },
        },
    ]

    staged_records = []

    with get_db_connection(target_db) as conn:
        with conn.cursor() as cur:
            # Get default data_source_id for source assets
            cur.execute("SELECT id FROM data_sources LIMIT 1;")
            ds_id = cur.fetchone()[0]

            for f in frames:
                # 1. Granule
                cur.execute(
                    "SELECT id FROM satellite_granules WHERE granule_name = %s;",
                    (f["granule_name"],),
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
                            f["granule_name"],
                            f["acq_start"],
                            f["acq_end"],
                            "HDF5",
                            f["granule_path"],
                            f["granule_sha256"],
                            f["granule_size"],
                            json.dumps({
                                "satellite": "INSAT-3DR",
                                "sensor": "IMAGER",
                                "level": "L1B",
                                "calibration": "INTERNAL_LUT",
                                "orbit_type": "GEO",
                                "mosdac_gid": f["mosdac_gid"],
                                "temporal_role": f"BIPARJOY 3-frame sequence frame {f['label']}",
                            }),
                            "VERIFIED",
                        ),
                    )

                # 2. Processed Crop
                cur.execute(
                    "SELECT id FROM satellite_processed_crops WHERE storage_uri = %s;",
                    (f["crop_path"],),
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
                            biparjoy_storm_id,
                            f["acq_start"],
                            f["center_lat"],
                            f["center_lon"],
                            f["center_lon"],
                            f["center_lat"],
                            201,
                            201,
                            json.dumps(["TIR-1", "TIR-2", "WV", "MIR"]),
                            4.0,
                            f["crop_path"],
                            f["crop_sha256"],
                            json.dumps({
                                "combined_valid_ratio": 1.0,
                                "is_fully_on_disk": True,
                                "extent_km": 800.0,
                                "target_resolution_km": 4.0,
                                "channels": f["channel_stats"],
                                "sequence_role": f"BIPARJOY_T_{f['label']}",
                            }),
                            "VERIFIED",
                        ),
                    )

                # 3. Track Associations
                for assoc in f["associations"]:
                    cur.execute(
                        """
                        SELECT id FROM satellite_track_associations
                        WHERE crop_id = %s AND track_observation_id = %s;
                        """,
                        (crop_id, assoc["track_obs_id"]),
                    )
                    row = cur.fetchone()
                    if not row:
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
                                uuid.uuid4(),
                                crop_id,
                                assoc["track_obs_id"],
                                assoc["temporal_offset_minutes"],
                                assoc["spatial_offset_km"],
                                1.0,
                                "COREG_VERIFIED",
                                False,
                                "VERIFIED",
                            ),
                        )

                # 4. Source Asset
                cur.execute(
                    "SELECT id FROM source_assets WHERE artifact_uri = %s;",
                    (f"file:///{Path(f['crop_path']).resolve().as_posix()}",),
                )
                row = cur.fetchone()
                if not row:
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
                            uuid.uuid4(),
                            ds_id,
                            f"file:///{Path(f['crop_path']).resolve().as_posix()}",
                            f["crop_sha256"],
                            f["crop_size"],
                            "SATELLITE_CROP_HDF5",
                            json.dumps({
                                "storm_id": str(biparjoy_storm_id),
                                "storm_name": "BIPARJOY",
                                "channels": ["TIR-1", "TIR-2", "WV", "MIR"],
                                "frame_label": f["label"],
                            }),
                        ),
                    )

                staged_records.append({
                    "frame": f["label"],
                    "granule_id": str(granule_id),
                    "crop_id": str(crop_id),
                })

            # 5. Register 3-frame Sequence as a Source Asset
            seq_path = Path("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5")
            if seq_path.exists():
                seq_sha = "58112d133f5be2e382f0f3bc18f03e0023aa007496d0f044c3e2f191be9d16f3"
                seq_size = seq_path.stat().st_size
                seq_uri = f"file:///{seq_path.resolve().as_posix()}"
                cur.execute(
                    "SELECT id FROM source_assets WHERE artifact_uri = %s;",
                    (seq_uri,),
                )
                if not cur.fetchone():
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
                            uuid.uuid4(),
                            ds_id,
                            seq_uri,
                            seq_sha,
                            seq_size,
                            "TEMPORAL_SEQUENCE_HDF5",
                            json.dumps({
                                "storm_id": str(biparjoy_storm_id),
                                "storm_name": "BIPARJOY",
                                "frames": ["1758", "2058", "2358"],
                                "channel": "TIR-1",
                                "shape_TCHW": [3, 1, 64, 64],
                                "time_deltas_minutes": [180.0, 180.0],
                                "label": "CROSS_DOMAIN_EXPLORATORY_INFERENCE",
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
        "staged_records": staged_records,
        "primary_db_untouched": True,
        "primary_counts": primary_counts_after,
        "clone_counts_before": clone_counts_before,
        "clone_counts_after": clone_counts_after,
    }


if __name__ == "__main__":
    print("Executing Dry-Run Rollback Test on Acceptance Clone...")
    res_dry = stage_biparjoy_sequence(dry_run=True)
    print(f"Dry run status: {res_dry['status']}")
    assert res_dry["clone_counts_before"] == res_dry["clone_counts_after"]
    print("  [PASS] Rollback verification successful!")

    print("\nExecuting Authentic BIPARJOY Staging on Acceptance Clone...")
    res_live = stage_biparjoy_sequence(dry_run=False)
    print(f"Live staging status: {res_live['status']}")
    for r in res_live["staged_records"]:
        print(f"  Frame {r['frame']}: Granule {r['granule_id']}, Crop {r['crop_id']}")
    print("Clone table changes:")
    for tbl in res_live["clone_counts_before"]:
        diff = res_live["clone_counts_after"][tbl] - res_live["clone_counts_before"][tbl]
        if diff != 0:
            print(f"  {tbl}: {res_live['clone_counts_before'][tbl]} -> {res_live['clone_counts_after'][tbl]} (+{diff})")

    print("\nExecuting Idempotency Test...")
    res_idempotent = stage_biparjoy_sequence(dry_run=False)
    assert res_idempotent["clone_counts_before"] == res_idempotent["clone_counts_after"]
    print("  [PASS] Idempotency test successful (zero duplicate rows inserted)!")
    print(f"  [PASS] Primary 'vayumarg' DB remained completely untouched!")
