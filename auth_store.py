import hashlib
import hmac
import os
import re
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st


DATABASE_PATH = Path(__file__).resolve().parent / "canopy_users.db"
PASSWORD_ITERATIONS = 600_000
PASSWORD_SALT_BYTES = 16
ROLE_OPTIONS = (
    "Field Ecologist",
    "Conservation Scientist",
    "Reserve Manager",
    "Data Analyst",
)
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DEMO_EMAIL = "researcher@canopyai.org"
_DEMO_PASSWORD = "canopy2026"
_DUMMY_SALT = b"canopyai-auth-verification-salt"
_DUMMY_DIGEST = bytes(32)
_INITIALIZE_LOCK = threading.Lock()


def _connect():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def _derive_password(password, salt, iterations=PASSWORD_ITERATIONS):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=32,
    )


def _profile_from_row(row):
    return {
        "id": row["id"],
        "full_name": row["full_name"],
        "organization": row["organization"],
        "email": row["email"],
        "role": row["role"],
        "created_at": row["created_at"],
    }


@st.cache_resource(show_spinner=False)
def initialize_auth_store():
    with _INITIALIZE_LOCK:
        with closing(_connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    organization TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    password_iterations INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()
            demo = connection.execute(
                "SELECT id FROM users WHERE email = ?",
                (_DEMO_EMAIL,),
            ).fetchone()
            if demo is None:
                salt = os.urandom(PASSWORD_SALT_BYTES)
                password_hash = _derive_password(_DEMO_PASSWORD, salt)
                connection.execute(
                    """
                    INSERT OR IGNORE INTO users (
                        full_name, organization, email, password_salt,
                        password_hash, password_iterations, role, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "Demo Researcher",
                        "CanopyAI Research",
                        _DEMO_EMAIL,
                        salt.hex(),
                        password_hash.hex(),
                        PASSWORD_ITERATIONS,
                        "Conservation Scientist",
                        datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    ),
                )
                connection.commit()
    return True


def _validated_registration(full_name, organization, email, password, role):
    full_name = str(full_name or "").strip()
    organization = str(organization or "").strip()
    email = str(email or "").strip().casefold()
    if not 2 <= len(full_name) <= 120:
        raise ValueError("Enter a name between 2 and 120 characters.")
    if not 2 <= len(organization) <= 160:
        raise ValueError("Enter an organization or reserve name.")
    if len(email) > 254 or not _EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    if not isinstance(password, str) or not 8 <= len(password) <= 256:
        raise ValueError("Password must contain between 8 and 256 characters.")
    if role not in ROLE_OPTIONS:
        raise ValueError("Select a valid role.")
    return full_name, organization, email, password, role


def register_user(full_name, organization, email, password, role):
    initialize_auth_store()
    full_name, organization, email, password, role = _validated_registration(
        full_name,
        organization,
        email,
        password,
        role,
    )
    salt = os.urandom(PASSWORD_SALT_BYTES)
    password_hash = _derive_password(password, salt)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    try:
        with closing(_connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if existing is not None:
                raise ValueError("An account with this email already exists.")
            cursor = connection.execute(
                """
                INSERT INTO users (
                    full_name, organization, email, password_salt,
                    password_hash, password_iterations, role, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    full_name,
                    organization,
                    email,
                    salt.hex(),
                    password_hash.hex(),
                    PASSWORD_ITERATIONS,
                    role,
                    created_at,
                ),
            )
            connection.commit()
            row = connection.execute(
                """
                SELECT id, full_name, organization, email, role, created_at
                FROM users WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
            return _profile_from_row(row)
    except sqlite3.IntegrityError as error:
        raise ValueError("An account with this email already exists.") from error


def authenticate_user(email, password):
    initialize_auth_store()
    email = str(email or "").strip().casefold()
    if len(email) > 254 or not _EMAIL_PATTERN.fullmatch(email):
        return None
    if not isinstance(password, str) or not 8 <= len(password) <= 256:
        return None

    with closing(_connect()) as connection:
        row = connection.execute(
            """
            SELECT id, full_name, organization, email, password_salt,
                   password_hash, password_iterations, role, created_at
            FROM users WHERE email = ?
            """,
            (email,),
        ).fetchone()
    if row is None:
        candidate = _derive_password(password, _DUMMY_SALT)
        hmac.compare_digest(candidate, _DUMMY_DIGEST)
        return None

    salt = bytes.fromhex(row["password_salt"])
    expected_hash = bytes.fromhex(row["password_hash"])
    candidate_hash = _derive_password(
        password,
        salt,
        int(row["password_iterations"]),
    )
    if not hmac.compare_digest(candidate_hash, expected_hash):
        return None
    return _profile_from_row(row)
