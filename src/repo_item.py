import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GObject

class RepoItem(GObject.Object):
    """Class holding repository information"""
    __gtype_name__ = "RepoItem"

    def __init__(self, repo_data: dict):
        super().__init__()
        self.data = repo_data
        self.name: str = repo_data["name"]
        self.owner: str = repo_data.get("owner", {}).get("login", "")
        self.full_name: str = f"{self.owner}/{self.name}" if self.owner else self.name
        self.html_url: str = repo_data.get("html_url", "")
        self.clone_url: str = repo_data.get("clone_url", "")
        self.ssh_url: str = repo_data.get("ssh_url", "")
        self.private: bool = repo_data.get("private", False)
        self.default_branch: str = repo_data.get("default_branch", "main")
        self.selected: bool = False
        self.branches: list = []
        self.chosen_branch: str = self.default_branch
        self.branches_loaded: bool = False
        self.loading: bool = False
        
        # UI components (will be set by MainWindow)
        self._check_widget = None
        self._branch_combo = None
        self._branch_spinner = None

    def _normalize_repo_text(self, value: str) -> str:
        """Normalize repo text for URL-friendly comparisons"""
        normalized = (value or "").strip().lower()
        if normalized.startswith("git@github.com:"):
            normalized = "github.com/" + normalized[len("git@github.com:"):]
        if normalized.startswith("https://"):
            normalized = normalized[8:]
        elif normalized.startswith("http://"):
            normalized = normalized[7:]
        if normalized.endswith(".git"):
            normalized = normalized[:-4]
        return normalized.rstrip("/")

    def _query_variants(self, query: str) -> set[str]:
        """Generate equivalent search variants for GitHub URLs"""
        variants = set()
        normalized_query = self._normalize_repo_text(query)

        if query:
            variants.add(query)
        if normalized_query:
            variants.add(normalized_query)

        github_prefix = "github.com/"
        if normalized_query.startswith(github_prefix):
            path = normalized_query[len(github_prefix):].strip("/")
            if path:
                variants.add(path)
                segments = [segment for segment in path.split("/") if segment]
                if segments:
                    variants.add(segments[0])
                if len(segments) >= 2:
                    variants.add(f"{segments[0]}/{segments[1]}")
                    variants.add(segments[1])

        return {variant for variant in variants if variant}

    def matches_query(self, query: str) -> bool:
        """Return True if query matches repository name, owner, or URL"""
        clean_query = query.strip().lower()
        if not clean_query:
            return True

        query_variants = self._query_variants(clean_query)
        owner_url = f"github.com/{self.owner}" if self.owner else ""
        full_name_url = f"github.com/{self.full_name}" if self.full_name else ""
        candidates = [
            self.name,
            self.owner,
            self.full_name,
            self.html_url,
            self.clone_url,
            self.ssh_url,
            owner_url,
            full_name_url,
        ]

        for candidate in candidates:
            candidate_lower = (candidate or "").lower()
            normalized_candidate = self._normalize_repo_text(candidate)
            for variant in query_variants:
                if variant in candidate_lower or variant in normalized_candidate:
                    return True

        return False