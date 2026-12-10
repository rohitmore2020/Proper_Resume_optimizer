from fastapi import Depends
from app.api.deps import require_role
from app.main import app
from app.models.user import User, UserRole


def _register(client, email: str, role: str = "job_seeker", full_name: str = "Test User"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": full_name,
            "role": role,
        },
    )


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_refresh_and_logout(client):
    res = _register(client, "seeker@example.com", "job_seeker", "Aarav Sharma")
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["user"]["email"] == "seeker@example.com"
    assert data["user"]["role"] == "job_seeker"
    assert data["user"]["profile"]["full_name"] == "Aarav Sharma"
    assert "access_token" in data
    assert "refresh_token" in data

    # Duplicate registration fails
    dup = _register(client, "seeker@example.com", "job_seeker")
    assert dup.status_code == 409

    # Login succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "seeker@example.com", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()

    # Protected /me endpoint
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "seeker@example.com"

    # Refresh token rotation
    ref_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert ref_res.status_code == 200
    new_tokens = ref_res.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Old refresh token is now revoked
    revoked_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert revoked_res.status_code == 401

    # Logout revokes current refresh token
    logout_res = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_res.status_code == 200


def test_invalid_login_and_unauthorized_access(client):
    _register(client, "user@example.com")
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401


def test_profile_update(client):
    res = _register(client, "profile@example.com", "job_seeker", "Priya Patel")
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    upd = client.put(
        "/api/v1/users/profile",
        json={
            "headline": "Full-Stack Software Engineer",
            "location": "Bengaluru, India",
            "years_of_experience": 2,
        },
        headers=headers,
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["headline"] == "Full-Stack Software Engineer"
    assert body["years_of_experience"] == 2


def test_role_based_access_control(client):
    @app.get("/api/v1/_test_recruiter_only")
    def _recruiter_only(user: User = Depends(require_role(UserRole.RECRUITER))):
        return {"ok": True, "user_id": user.id}

    seeker_res = _register(client, "seeker_rbac@example.com", "job_seeker")
    recruiter_res = _register(client, "recruiter_rbac@example.com", "recruiter")

    seeker_token = seeker_res.json()["access_token"]
    recruiter_token = recruiter_res.json()["access_token"]

    denied = client.get(
        "/api/v1/_test_recruiter_only",
        headers={"Authorization": f"Bearer {seeker_token}"},
    )
    assert denied.status_code == 403

    allowed = client.get(
        "/api/v1/_test_recruiter_only",
        headers={"Authorization": f"Bearer {recruiter_token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["ok"] is True
