#!/usr/bin/env python3
"""Create a working local Lightdash project from a clean instance."""

import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
LIGHTDASH_DIR = ROOT / "lightdash"
ENV_PATH = ROOT / ".env"
CATALOG_PATH = ROOT / "data" / "ducklake" / "catalog.sqlite"
DATA_PATH = ROOT / "data" / "ducklake" / "files"

load_dotenv(ENV_PATH)

BASE_URL = os.getenv("LIGHTDASH_URL", "http://localhost:8080").rstrip("/")
ADMIN_EMAIL = os.getenv("LIGHTDASH_ADMIN_EMAIL", "local@lightdash.test")
ADMIN_PASSWORD = os.getenv("LIGHTDASH_ADMIN_PASSWORD", "lightdash-local")
ORGANIZATION_NAME = "Orange Theory"
PROJECT_NAME = "Orange Theory"
SPACE_NAME = "otf"
CLI = ["npx", "--yes", "@lightdash/cli@3.414.1"]


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def wait_for_health(timeout: int = 120) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            response = requests.get(f"{BASE_URL}/api/v1/health", timeout=5)
            if response.ok:
                return
        except requests.RequestException:
            pass
        time.sleep(2)
    fail(f"Lightdash did not become healthy at {BASE_URL}")


def login_or_register(session: requests.Session) -> None:
    credentials = {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    response = session.post(f"{BASE_URL}/api/v1/login", json=credentials, timeout=30)
    if response.ok:
        return

    response = session.post(
        f"{BASE_URL}/api/v1/user",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "firstName": "Local",
            "lastName": "Admin",
        },
        timeout=30,
    )
    if not response.ok:
        fail(
            "could not log in or register the Lightdash admin "
            f"({response.status_code}): {response.text[:300]}"
        )

    response = session.post(f"{BASE_URL}/api/v1/login", json=credentials, timeout=30)
    if not response.ok:
        fail(f"registered the admin but could not log in ({response.status_code})")


def ensure_organization(session: requests.Session) -> None:
    response = session.get(f"{BASE_URL}/api/v1/user", timeout=30)
    if not response.ok:
        fail(f"could not read the current user ({response.status_code})")
    if response.json()["results"].get("organizationUuid"):
        return

    response = session.put(
        f"{BASE_URL}/api/v1/org",
        json={"name": ORGANIZATION_NAME},
        timeout=30,
    )
    if not response.ok:
        fail(f"could not create the organization ({response.status_code}): {response.text[:300]}")

    # Creating the organization rotates the session.
    response = session.post(
        f"{BASE_URL}/api/v1/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        timeout=30,
    )
    if not response.ok:
        fail(f"created the organization but could not log back in ({response.status_code})")


def complete_setup(session: requests.Session) -> None:
    response = session.get(f"{BASE_URL}/api/v1/user", timeout=30)
    if not response.ok:
        fail(f"could not read the current user ({response.status_code})")
    if response.json()["results"].get("isSetupComplete"):
        return

    response = session.patch(
        f"{BASE_URL}/api/v1/user/me/complete",
        json={
            "organizationName": ORGANIZATION_NAME,
            "jobTitle": "",
            "isMarketingOptedIn": False,
            "isTrackingAnonymized": True,
        },
        timeout=30,
    )
    if not response.ok:
        fail(f"could not complete the admin setup ({response.status_code}): {response.text[:300]}")


def get_or_create_project(session: requests.Session) -> dict:
    response = session.get(f"{BASE_URL}/api/v1/org/projects", timeout=30)
    if not response.ok:
        fail(f"could not list projects ({response.status_code}): {response.text[:300]}")

    for project in response.json().get("results", []):
        if project.get("name") == PROJECT_NAME:
            return project

    payload = {
        "name": PROJECT_NAME,
        "type": "DEFAULT",
        "dbtConnection": {"type": "none"},
        "dbtVersion": "latest",
        "warehouseConnection": {
            "type": "duckdb",
            "connectionType": "ducklake",
            "schema": "marts",
            "catalogAlias": "ducklake",
            "threads": 1,
            "catalog": {"type": "sqlite", "path": str(CATALOG_PATH)},
            "dataPath": {"type": "local", "path": str(DATA_PATH)},
        },
    }
    response = session.post(f"{BASE_URL}/api/v1/org/projects", json=payload, timeout=60)
    if not response.ok:
        fail(f"could not create the project ({response.status_code}): {response.text[:500]}")
    return response.json()["results"]["project"]


def ensure_space(session: requests.Session, project_uuid: str) -> None:
    url = f"{BASE_URL}/api/v1/projects/{project_uuid}/spaces"
    response = session.get(url, timeout=30)
    if not response.ok:
        fail(f"could not list spaces ({response.status_code}): {response.text[:300]}")

    spaces = response.json().get("results", [])
    if any(space.get("slug") == SPACE_NAME for space in spaces):
        return

    response = session.post(url, json={"name": SPACE_NAME}, timeout=30)
    if not response.ok:
        fail(f"could not create the '{SPACE_NAME}' space ({response.status_code})")


def get_or_create_token(session: requests.Session) -> str:
    existing = os.getenv("LIGHTDASH_API_KEY")
    if existing:
        response = requests.get(
            f"{BASE_URL}/api/v1/user",
            headers={"Authorization": f"ApiKey {existing}"},
            timeout=10,
        )
        if response.ok:
            return existing

    expires_at = (datetime.now(timezone.utc) + timedelta(days=3650)).isoformat()
    response = session.post(
        f"{BASE_URL}/api/v1/user/me/personal-access-tokens",
        json={
            "description": "otf-local",
            "expiresAt": expires_at,
            "autoGenerated": True,
        },
        timeout=30,
    )
    if not response.ok:
        fail(f"could not create a Lightdash API token ({response.status_code})")
    return response.json()["results"]["token"]


def update_env(values: dict) -> None:
    lines = ENV_PATH.read_text().splitlines() if ENV_PATH.exists() else []
    keys = {line.split("=", 1)[0].strip() for line in lines if "=" in line}
    for index, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if key in values:
            lines[index] = f"{key}={values[key]}"
    for key, value in values.items():
        if key not in keys:
            lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n")


def run_cli(args: list, env: dict) -> None:
    subprocess.run(CLI + args, cwd=LIGHTDASH_DIR, env=env, check=True)


def main() -> None:
    if not CATALOG_PATH.exists():
        fail(f"missing {CATALOG_PATH}; run `make run` first")

    wait_for_health()
    session = requests.Session()
    login_or_register(session)
    ensure_organization(session)
    complete_setup(session)

    project = get_or_create_project(session)
    project_uuid = project["projectUuid"]
    ensure_space(session, project_uuid)
    token = get_or_create_token(session)

    lightdash_env = {
        "LIGHTDASH_URL": BASE_URL,
        "LIGHTDASH_API_KEY": token,
        "LIGHTDASH_PROJECT": project_uuid,
    }
    update_env(lightdash_env)

    env = {**os.environ, **lightdash_env, "CI": "true"}
    run_cli(["deploy", "--no-warehouse-credentials"], env)
    run_cli(["upload", "-p", ".", "--force"], env)

    print(f"Lightdash is ready at {BASE_URL}/projects/{project_uuid}")
    print(f"Login: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")


if __name__ == "__main__":
    main()
