import shutil
import subprocess
import tempfile
from urllib.parse import urlparse


CLONE_TIMEOUT_SECONDS = 180


def validate_repository_url(repo_url: str) -> str:
    """Validate and normalise a public Git repository URL.

    Only http(s) URLs with an owner/repo path are accepted. Credentials,
    query strings and fragments are rejected because they are not part of a
    clone URL and could be used to smuggle unexpected input into git.
    """
    if not isinstance(repo_url, str):
        raise ValueError("Repository URL must be a string.")

    cleaned = repo_url.strip()

    if not cleaned:
        raise ValueError("Repository URL is required.")

    if len(cleaned) > 2048:
        raise ValueError("Repository URL is too long.")

    if any(char.isspace() for char in cleaned):
        raise ValueError("Repository URL must not contain whitespace.")

    parsed = urlparse(cleaned)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Repository URL must start with http:// or https://.")

    if not parsed.hostname:
        raise ValueError("Repository URL must include a hostname.")

    if parsed.username or parsed.password:
        raise ValueError("Repository URL must not include credentials.")

    if parsed.query or parsed.fragment:
        raise ValueError("Repository URL must not include a query string or fragment.")

    path = parsed.path.rstrip("/")

    if path.endswith(".git"):
        path = path[:-4]

    segments = [segment for segment in path.split("/") if segment]

    if len(segments) < 2:
        raise ValueError("Repository URL must include an owner and a repository name.")

    allowed = set(
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "0123456789"
        "-_.~"
    )

    for segment in segments:
        if segment in (".", "..") or any(char not in allowed for char in segment):
            raise ValueError("Repository URL contains unsupported characters.")

    return f"{parsed.scheme}://{parsed.netloc}/{path.lstrip('/')}"


def clone_repo(repo_url: str):
    """Shallow-clone a repository into a temporary directory."""
    normalised_url = validate_repository_url(repo_url)

    temp_dir = tempfile.mkdtemp()

    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", normalised_url, temp_dir],
            check=True,
            capture_output=True,
            text=True,
            timeout=CLONE_TIMEOUT_SECONDS,
        )

        return temp_dir

    except subprocess.CalledProcessError as e:
        print("Git Clone Error:")
        print(e.stderr)

        shutil.rmtree(temp_dir, ignore_errors=True)

        detail = (e.stderr or "").strip() or "git clone failed."
        raise ValueError(detail)

    except subprocess.TimeoutExpired:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise ValueError(
            f"Cloning timed out after {CLONE_TIMEOUT_SECONDS} seconds. "
            "The repository may be too large or private."
        )

    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


def get_commit_hash(repo_path: str) -> str:
    """Return the checked-out commit SHA, or "unknown" when unavailable."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

        return result.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def cleanup_repo(path: str):
    shutil.rmtree(path, ignore_errors=True)
