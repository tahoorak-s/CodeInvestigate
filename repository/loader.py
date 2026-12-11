
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from git import Repo
import os
import stat
import time


class RepositoryLoader:

    def __init__(self):
        self.temp_dir = None

    def load_github_repository(self, github_url):

        parsed = urlparse(github_url)

        if parsed.scheme not in ("https", "http"):
            raise ValueError("Invalid GitHub URL")

        if parsed.netloc.lower() not in ("github.com", "www.github.com"):
            raise ValueError("Only GitHub repositories are supported")

        parts = parsed.path.strip("/").split("/")

        if len(parts) != 2:
            raise ValueError("Enter a valid GitHub repository URL")

        owner, repository = parts

        if not all(parts) or not repository.endswith(".git") and "." in repository:
            raise ValueError("Invalid repository name")

        repository = repository.removesuffix(".git")

        if not owner or not repository:
            raise ValueError("Invalid GitHub repository URL")

        self.cleanup()

        self.temp_dir = tempfile.mkdtemp(
            prefix="codeinvestigate_"
        )

        clone_url = (
            f"https://github.com/{owner}/{repository}.git"
        )

        try:
            Repo.clone_from(
                clone_url,
                self.temp_dir,
                depth=1
            )

            return Path(self.temp_dir)

        except Exception:
            self.cleanup()
            raise

    def cleanup(self):
        if self.temp_dir and Path(self.temp_dir).exists():

            def handle_remove_error(func, path, exc_info):
                try:
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                except Exception:
                    pass

            for attempt in range(3):
                try:
                    shutil.rmtree(
                        self.temp_dir,
                        onerror=handle_remove_error
                    )
                    break
                except PermissionError:
                    time.sleep(1)

        self.temp_dir = None


