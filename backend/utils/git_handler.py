import tempfile
import subprocess
import shutil

def clone_repo(repo_url: str):
    temp_dir = tempfile.mkdtemp()

    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, temp_dir],
            check=True,
            capture_output=True,
            text=True,
            timeout=120
        )

        return temp_dir

    except subprocess.CalledProcessError as e:
        print("Git Clone Error:")
        print(e.stderr)

        shutil.rmtree(temp_dir, ignore_errors=True)

        raise Exception(e.stderr)

def cleanup_repo(path:str):
    shutil.rmtree(path, ignore_errors=True)