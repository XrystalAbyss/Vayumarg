"""Database backup and recovery utilities for Vayumarg.

Provides automated, verified snapshot and recovery procedures using PostgreSQL native
tools (pg_dump / psql) executed safely via the isolated PostGIS container.
"""

import os
import shutil
import subprocess
from pathlib import Path

from vayumarg.core.config import settings
from vayumarg.core.logging import get_logger
from vayumarg.database.engine import DestructiveOperationBlockedError

logger = get_logger("vayumarg.database.backup")


def _container_is_running(container_name: str) -> bool:
    """Return True if the named Docker container is currently running."""
    if shutil.which("docker") is None:
        return False
    probe = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", container_name],
        capture_output=True,
        text=True,
        check=False,
    )
    return probe.returncode == 0 and probe.stdout.strip().lower() == "true"


def _direct_pg_env() -> dict[str, str]:
    """Build subprocess environment carrying Postgres password for direct TCP tools."""
    env = os.environ.copy()
    if settings.POSTGRES_PASSWORD:
        env["PGPASSWORD"] = settings.POSTGRES_PASSWORD
    return env


def backup_database(
    db_name: str,
    output_file: Path | str,
    container_name: str = "vayumarg-postgis",
    user: str | None = None,
) -> Path:
    """Create a verified SQL dump of a specified database."""
    effective_user = user or settings.POSTGRES_USER
    out_path = Path(output_file).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if _container_is_running(container_name):
        logger.info("Executing pg_dump on database '%s' in container '%s'", db_name, container_name)
        container_dump_path = f"/tmp/{out_path.name}"

        dump_cmd = [
            "docker",
            "exec",
            container_name,
            "pg_dump",
            "-U",
            effective_user,
            "-d",
            db_name,
            "--clean",
            "--if-exists",
            "-f",
            container_dump_path,
        ]
        res = subprocess.run(dump_cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"pg_dump failed: {res.stderr}")

        cp_cmd = ["docker", "cp", f"{container_name}:{container_dump_path}", str(out_path)]
        cp_res = subprocess.run(cp_cmd, capture_output=True, text=True, check=False)
        if cp_res.returncode != 0:
            raise RuntimeError(f"docker cp failed: {cp_res.stderr}")
    elif shutil.which("pg_dump") is not None:
        logger.info(
            "Executing direct pg_dump on database '%s' (%s:%s)",
            db_name,
            settings.POSTGRES_HOST,
            settings.POSTGRES_PORT,
        )
        dump_cmd = [
            "pg_dump",
            "-h",
            settings.POSTGRES_HOST,
            "-p",
            str(settings.POSTGRES_PORT),
            "-U",
            effective_user,
            "-d",
            db_name,
            "--clean",
            "--if-exists",
            "-f",
            str(out_path),
        ]
        res = subprocess.run(dump_cmd, capture_output=True, text=True, env=_direct_pg_env(), check=False)
        if res.returncode != 0:
            raise RuntimeError(f"pg_dump failed: {res.stderr}")
    else:
        raise RuntimeError(
            f"pg_dump failed: container '{container_name}' is not running and local pg_dump binary was not found."
        )

    logger.info(
        "Backup successfully written to %s (size: %d bytes)", out_path, out_path.stat().st_size
    )
    return out_path


def restore_database(
    db_name: str,
    backup_file: Path | str,
    container_name: str = "vayumarg-postgis",
    user: str | None = None,
    allow_non_test: bool = False,
) -> bool:
    """Restore a database from a SQL dump with strict safety controls.

    Safety: Refuses to restore into a non-test database unless allow_non_test is explicitly True.
    """
    effective_user = user or settings.POSTGRES_USER
    in_path = Path(backup_file).resolve()
    if not in_path.is_file():
        raise FileNotFoundError(f"Backup file does not exist: {in_path}")

    # Safety validation
    is_test_db = "test" in db_name.lower() or db_name.endswith("_test")
    if not is_test_db and not allow_non_test:
        raise DestructiveOperationBlockedError(
            f"DESTRUCTIVE_OPERATION_BLOCKED: Cannot restore into non-test database '{db_name}' "
            "without explicit allow_non_test=True confirmation."
        )

    logger.info("Restoring backup '%s' into database '%s'", in_path, db_name)
    if _container_is_running(container_name):
        container_dump_path = f"/tmp/{in_path.name}"

        cp_cmd = ["docker", "cp", str(in_path), f"{container_name}:{container_dump_path}"]
        cp_res = subprocess.run(cp_cmd, capture_output=True, text=True, check=False)
        if cp_res.returncode != 0:
            raise RuntimeError(f"docker cp into container failed: {cp_res.stderr}")

        restore_cmd = [
            "docker",
            "exec",
            container_name,
            "psql",
            "-U",
            effective_user,
            "-d",
            db_name,
            "-f",
            container_dump_path,
        ]
        res = subprocess.run(restore_cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"psql restore failed: {res.stderr}")
    elif shutil.which("psql") is not None:
        restore_cmd = [
            "psql",
            "-h",
            settings.POSTGRES_HOST,
            "-p",
            str(settings.POSTGRES_PORT),
            "-U",
            effective_user,
            "-d",
            db_name,
            "-f",
            str(in_path),
        ]
        res = subprocess.run(restore_cmd, capture_output=True, text=True, env=_direct_pg_env(), check=False)
        if res.returncode != 0:
            raise RuntimeError(f"psql restore failed: {res.stderr}")
    else:
        raise RuntimeError(
            f"psql restore failed: container '{container_name}' is not running and local psql binary was not found."
        )

    logger.info("Database '%s' restored successfully from '%s'", db_name, in_path)
    return True
