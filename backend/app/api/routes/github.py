import json
import secrets
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.config import get_settings
from app.core.database import get_db
from app.integrations.github_service import GitHubIntegrationHook
from app.models.models import StudentProfile
from app.models.phase5_models import (
    GitHubConnection,
    GitHubRepository,
    RepositoryAnalysis,
    RepositoryAnalysisFinding,
)
from app.services.github_analyzer import (
    analyze_repository_contents,
    decrypt_token,
    encrypt_token,
    fetch_github_repositories,
    fetch_github_user,
    fetch_repository_snapshot,
)

settings = get_settings()
router = APIRouter(prefix="/github", tags=["GitHub Intelligence"])


@router.get("/connect")
def github_connect(
    include_private: bool = Query(False),
    profile: StudentProfile = Depends(get_current_student_profile),
):
    hook = GitHubIntegrationHook()
    state = f"{profile.id}:{secrets.token_urlsafe(12)}"
    url = hook.get_oauth_authorize_url(state=state)
    if include_private:
        url = url.replace("read%3Auser+public_repo", "read%3Auser+repo")
    return {"authorize_url": url, "state": state, "scope": "read:user repo" if include_private else "read:user public_repo"}


@router.get("/callback")
async def github_callback(
    code: str = Query(...),
    state: Optional[str] = Query(None),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured on this server.",
        )
    async with httpx.AsyncClient(timeout=10.0) as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub OAuth exchange failed")

    user_info = await fetch_github_user(access_token)
    conn = db.query(GitHubConnection).filter(GitHubConnection.student_id == profile.id).first()
    if not conn:
        conn = GitHubConnection(
            student_id=profile.id,
            github_username=user_info["login"],
            encrypted_access_token=encrypt_token(access_token),
            granted_scopes=token_data.get("scope", "read:user public_repo"),
            connection_status="Connected",
            avatar_url=user_info.get("avatar_url"),
            profile_url=user_info.get("html_url"),
        )
        db.add(conn)
    else:
        conn.github_username = user_info["login"]
        conn.encrypted_access_token = encrypt_token(access_token)
        conn.granted_scopes = token_data.get("scope", "read:user public_repo")
        conn.connection_status = "Connected"
        conn.disconnected_at = None
        conn.avatar_url = user_info.get("avatar_url")
        conn.profile_url = user_info.get("html_url")
    db.commit()
    return {"status": "Connected", "github_username": conn.github_username}


@router.get("/status")
def github_status(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    conn = db.query(GitHubConnection).filter(GitHubConnection.student_id == profile.id).first()
    if not conn or conn.connection_status != "Connected":
        return {"connected": False, "github_username": None}
    return {
        "connected": True,
        "github_username": conn.github_username,
        "granted_scopes": conn.granted_scopes,
        "avatar_url": conn.avatar_url,
        "profile_url": conn.profile_url,
        "connected_at": conn.connected_at.isoformat(),
    }


@router.delete("/disconnect")
def github_disconnect(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    conn = db.query(GitHubConnection).filter(GitHubConnection.student_id == profile.id).first()
    if not conn:
        return {"status": "Disconnected"}
    conn.connection_status = "Disconnected"
    conn.encrypted_access_token = ""
    conn.disconnected_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "Disconnected"}


@router.get("/repositories")
async def list_github_repositories(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    conn = db.query(GitHubConnection).filter(GitHubConnection.student_id == profile.id).first()
    if conn and conn.connection_status == "Connected" and conn.encrypted_access_token:
        try:
            token = decrypt_token(conn.encrypted_access_token)
            repos_data = await fetch_github_repositories(token)
            for r in repos_data:
                existing = (
                    db.query(GitHubRepository)
                    .filter(
                        GitHubRepository.student_id == profile.id,
                        GitHubRepository.github_repository_id == str(r["id"]),
                    )
                    .first()
                )
                if not existing:
                    db.add(
                        GitHubRepository(
                            student_id=profile.id,
                            github_repository_id=str(r["id"]),
                            repository_name=r["name"],
                            full_name=r["full_name"],
                            repository_url=r["html_url"],
                            description=r.get("description"),
                            primary_language=r.get("language"),
                            stars_count=r.get("stargazers_count", 0),
                            visibility="private" if r.get("private") else "public",
                            default_branch=r.get("default_branch", "main"),
                        )
                    )
            db.commit()
        except Exception:
            pass

    repos = (
        db.query(GitHubRepository)
        .filter(GitHubRepository.student_id == profile.id)
        .order_by(GitHubRepository.last_synced_at.desc())
        .all()
    )
    return [
        {
            "id": str(r.id),
            "github_repository_id": r.github_repository_id,
            "repository_name": r.repository_name,
            "full_name": r.full_name,
            "repository_url": r.repository_url,
            "description": r.description,
            "primary_language": r.primary_language,
            "stars_count": r.stars_count,
            "visibility": r.visibility,
            "default_branch": r.default_branch,
            "last_synced_at": r.last_synced_at.isoformat(),
        }
        for r in repos
    ]


@router.post("/repositories/{repository_id}/sync")
def sync_repository(
    repository_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    repo = (
        db.query(GitHubRepository)
        .filter(GitHubRepository.id == repository_id, GitHubRepository.student_id == profile.id)
        .first()
    )
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    repo.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": str(repo.id), "last_synced_at": repo.last_synced_at.isoformat()}


class AnalyzeRepositoryRequest(BaseModel):
    files: Optional[dict[str, str]] = None


def _serialize_analysis(a: RepositoryAnalysis) -> dict:
    return {
        "id": str(a.id),
        "repository_id": str(a.repository_id),
        "analysis_status": a.analysis_status,
        "files_inspected": json.loads(a.files_inspected),
        "technologies_detected": json.loads(a.technologies_detected),
        "readme_score": a.readme_score,
        "structure_score": a.structure_score,
        "tests_detected": a.tests_detected,
        "analysis_summary": a.analysis_summary,
        "created_at": a.created_at.isoformat(),
        "findings": [
            {
                "id": str(f.id),
                "finding_type": f.finding_type,
                "title": f.title,
                "severity": f.severity.value,
                "description": f.description,
                "supporting_file": f.supporting_file,
                "recommendation": f.recommendation,
            }
            for f in a.findings
        ],
    }


@router.post("/repositories/{repository_id}/analyze")
async def analyze_repository(
    repository_id: UUID,
    payload: Optional[AnalyzeRepositoryRequest] = None,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    repo = (
        db.query(GitHubRepository)
        .filter(GitHubRepository.id == repository_id, GitHubRepository.student_id == profile.id)
        .first()
    )
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    files: dict[str, str] = {}
    if payload and payload.files:
        files = payload.files
    else:
        conn = db.query(GitHubConnection).filter(GitHubConnection.student_id == profile.id).first()
        if not conn or conn.connection_status != "Connected" or not conn.encrypted_access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GitHub account not connected and no files provided for inspection.",
            )
        token = decrypt_token(conn.encrypted_access_token)
        files = await fetch_repository_snapshot(token, repo.full_name, repo.default_branch)

    result = analyze_repository_contents(files)
    analysis = RepositoryAnalysis(
        student_id=profile.id,
        repository_id=repo.id,
        analysis_status="Completed",
        files_inspected=json.dumps(result["files_inspected"]),
        technologies_detected=json.dumps(result["technologies_detected"]),
        readme_score=result["readme_score"],
        structure_score=result["structure_score"],
        tests_detected=result["tests_detected"],
        analysis_summary=result["analysis_summary"],
        completed_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.flush()

    for f in result["findings"]:
        db.add(
            RepositoryAnalysisFinding(
                analysis_id=analysis.id,
                finding_type=f["finding_type"],
                title=f["title"],
                severity=f["severity"],
                description=f["description"],
                supporting_file=f["supporting_file"],
                recommendation=f["recommendation"],
            )
        )
    db.commit()
    db.refresh(analysis)
    return _serialize_analysis(analysis)


@router.get("/repositories/{repository_id}/analysis")
def get_latest_repository_analysis(
    repository_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(RepositoryAnalysis)
        .filter(
            RepositoryAnalysis.repository_id == repository_id,
            RepositoryAnalysis.student_id == profile.id,
        )
        .order_by(RepositoryAnalysis.created_at.desc())
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _serialize_analysis(analysis)


@router.get("/analysis/{analysis_id}")
def get_analysis_by_id(
    analysis_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(RepositoryAnalysis)
        .filter(RepositoryAnalysis.id == analysis_id, RepositoryAnalysis.student_id == profile.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _serialize_analysis(analysis)


@router.get("/analysis/{analysis_id}/findings")
def get_analysis_findings(
    analysis_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(RepositoryAnalysis)
        .filter(RepositoryAnalysis.id == analysis_id, RepositoryAnalysis.student_id == profile.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _serialize_analysis(analysis)["findings"]
