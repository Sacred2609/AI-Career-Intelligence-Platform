import base64
import hashlib
import hmac
import json
from typing import Any
import httpx
from app.core.config import get_settings
from app.models.phase5_models import FindingSeverity

settings = get_settings()

MAX_FILES_INSPECTED = 40
MAX_FILE_SIZE_BYTES = 100_000

IGNORED_DIRS = (
    "node_modules/",
    ".venv/",
    "venv/",
    ".git/",
    "dist/",
    "build/",
    ".next/",
    "__pycache__/",
)

IGNORED_FILES_EXACT = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
IGNORED_EXTENSIONS = (".pem", ".key", ".p12", ".pfx", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".exe", ".dll")


def _derive_key() -> bytes:
    return hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()


def encrypt_token(plain_token: str) -> str:
    key = _derive_key()
    data = plain_token.encode("utf-8")
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))
    sig = hmac.new(key, xored, hashlib.sha256).digest()[:16]
    return base64.urlsafe_b64encode(sig + xored).decode("ascii")


def decrypt_token(encrypted_token: str) -> str:
    raw = base64.urlsafe_b64decode(encrypted_token.encode("ascii"))
    sig, xored = raw[:16], raw[16:]
    key = _derive_key()
    expected_sig = hmac.new(key, xored, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(sig, expected_sig):
        raise ValueError("Invalid encrypted token signature")
    data = bytes(b ^ key[i % len(key)] for i, b in enumerate(xored))
    return data.decode("utf-8")


def is_safe_inspectable_file(path: str, size_bytes: int = 0) -> bool:
    norm = path.replace("\\", "/").lstrip("/")
    lower = norm.lower()
    if any(lower.startswith(d) or f"/{d}" in lower for d in IGNORED_DIRS):
        return False
    filename = lower.split("/")[-1]
    if filename in IGNORED_FILES_EXACT or filename.startswith(".env."):
        return False
    if any(lower.endswith(ext) for ext in IGNORED_EXTENSIONS):
        return False
    if size_bytes > MAX_FILE_SIZE_BYTES:
        return False
    return True


def analyze_repository_contents(files: dict[str, str]) -> dict[str, Any]:
    """
    Static Repository Intelligence Engine.
    Inspects only the provided files (up to MAX_FILES_INSPECTED).
    Never claims tests were executed.
    """
    inspected_paths: list[str] = []
    findings: list[dict[str, Any]] = []
    technologies: set[str] = set()

    for path, content in list(files.items())[:MAX_FILES_INSPECTED]:
        if not is_safe_inspectable_file(path, len(content.encode("utf-8", errors="ignore"))):
            continue
        inspected_paths.append(path)

    # 1. README Quality
    readme_key = next((p for p in inspected_paths if p.lower().endswith("readme.md")), None)
    readme_score = 0
    if not readme_key:
        findings.append(
            {
                "finding_type": "README Quality",
                "title": "Missing README.md",
                "severity": FindingSeverity.HIGH,
                "description": "No README.md was found among the inspected repository files.",
                "supporting_file": None,
                "recommendation": "Add a README.md with project overview, setup instructions, tech stack, and usage examples.",
            }
        )
    else:
        readme_text = files[readme_key].lower()
        checks = {
            "installation": any(k in readme_text for k in ("install", "setup", "getting started")),
            "usage": any(k in readme_text for k in ("usage", "run", "example")),
            "tech_stack": any(k in readme_text for k in ("tech", "stack", "built with", "requirements")),
        }
        readme_score = 40 + sum(20 for ok in checks.values() if ok)
        if readme_score < 100:
            missing_sections = [k for k, ok in checks.items() if not ok]
            findings.append(
                {
                    "finding_type": "README Quality",
                    "title": "Incomplete README sections",
                    "severity": FindingSeverity.MEDIUM,
                    "description": f"README.md is missing clear sections for: {', '.join(missing_sections)}.",
                    "supporting_file": readme_key,
                    "recommendation": "Document installation steps, usage examples, and technology stack clearly.",
                }
            )

    # 2. Technology & Dependency Detection
    lower_paths = [p.lower() for p in inspected_paths]
    if any(p.endswith(".py") for p in lower_paths) or "requirements.txt" in lower_paths:
        technologies.add("Python")
    if any(p.endswith((".ts", ".tsx")) for p in lower_paths):
        technologies.add("TypeScript")
    if any(p.endswith((".js", ".jsx")) for p in lower_paths) or "package.json" in lower_paths:
        technologies.add("JavaScript")
    if any("dockerfile" in p for p in lower_paths):
        technologies.add("Docker")

    # 3. Repository Structure & Testing Presence
    has_tests = any("test" in p for p in lower_paths)
    has_gitignore = any(p.endswith(".gitignore") for p in lower_paths)
    structure_score = 50 + (25 if has_tests else 0) + (25 if has_gitignore else 0)

    if not has_tests:
        findings.append(
            {
                "finding_type": "Testing",
                "title": "No test files detected",
                "severity": FindingSeverity.MEDIUM,
                "description": "No test files were found in the inspected repository paths. (Note: Static inspection only; tests were not executed.)",
                "supporting_file": None,
                "recommendation": "Add automated unit/integration tests (e.g., pytest or Jest) to verify core behavior.",
            }
        )
    else:
        findings.append(
            {
                "finding_type": "Testing",
                "title": "Test files present (not executed)",
                "severity": FindingSeverity.INFORMATIONAL,
                "description": "Test files were detected in the repository. Static inspection does not execute untrusted repository code.",
                "supporting_file": next((p for p in inspected_paths if "test" in p.lower()), None),
                "recommendation": "Ensure tests run in CI (e.g., GitHub Actions) on every pull request.",
            }
        )

    if not has_gitignore:
        findings.append(
            {
                "finding_type": "Repository Structure",
                "title": "Missing .gitignore",
                "severity": FindingSeverity.LOW,
                "description": "No .gitignore file was found in the inspected files.",
                "supporting_file": None,
                "recommendation": "Add a .gitignore to prevent committing .env files, build artifacts, or dependencies.",
            }
        )

    summary = (
        f"Inspected {len(inspected_paths)} file(s). "
        f"README score: {readme_score}/100. Structure score: {structure_score}/100. "
        f"Tests detected: {'Yes (not executed)' if has_tests else 'No'}."
    )

    return {
        "files_inspected": inspected_paths,
        "technologies_detected": sorted(technologies),
        "readme_score": readme_score,
        "structure_score": structure_score,
        "tests_detected": has_tests,
        "analysis_summary": summary,
        "findings": findings,
    }


async def fetch_github_user(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"},
        )
        if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
            raise RuntimeError("GitHub API rate limit exceeded")
        resp.raise_for_status()
        return resp.json()


async def fetch_github_repositories(access_token: str) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.github.com/user/repos?sort=updated&per_page=30",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"},
        )
        if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
            raise RuntimeError("GitHub API rate limit exceeded")
        resp.raise_for_status()
        return resp.json()


async def fetch_repository_snapshot(access_token: str, full_name: str, branch: str = "main") -> dict[str, str]:
    """Fetch repository tree and up to MAX_FILES_INSPECTED safe text files."""
    files: dict[str, str] = {}
    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        tree_resp = await client.get(
            f"https://api.github.com/repos/{full_name}/git/trees/{branch}?recursive=1",
            headers=headers,
        )
        if tree_resp.status_code == 403 and tree_resp.headers.get("X-RateLimit-Remaining") == "0":
            raise RuntimeError("GitHub API rate limit exceeded")
        tree_resp.raise_for_status()
        tree = tree_resp.json().get("tree", [])

        candidates = [
            item for item in tree
            if item.get("type") == "blob" and is_safe_inspectable_file(item["path"], item.get("size", 0))
        ][:MAX_FILES_INSPECTED]

        for item in candidates:
            blob_resp = await client.get(
                f"https://api.github.com/repos/{full_name}/contents/{item['path']}?ref={branch}",
                headers=headers,
            )
            if blob_resp.status_code != 200:
                continue
            data = blob_resp.json()
            if data.get("encoding") == "base64" and data.get("content"):
                try:
                    files[item["path"]] = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
                except Exception:
                    continue
    return files
