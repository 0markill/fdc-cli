"""Check that internal URLs and HTML fragments resolve under the Pages base."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit


DIST = Path(__file__).resolve().parents[1] / "dist"
SITE = "https://0markill.github.io"
BASE = "/fdc-cli/"


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.anchors = set()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        for name, value in attributes:
            if not value:
                continue
            if name == "id" or (tag == "a" and name == "name"):
                self.anchors.add(value)
            if name in ("href", "src", "poster") or (tag == "object" and name == "data"):
                self.links.append((self.getpos()[0], value))


def published_path(file):
    relative = file.relative_to(DIST).as_posix()
    return BASE + relative.removesuffix("index.html")


def target_file(url_path):
    if url_path == BASE.rstrip("/"):
        return DIST / "index.html"
    if not url_path.startswith(BASE):
        return None
    path = (DIST / url_path.removeprefix(BASE)).resolve()
    if not path.is_relative_to(DIST):
        return None
    if path.is_dir():
        return path / "index.html"
    return path


def main():
    pages = {file: Document(file) for file in sorted(DIST.rglob("*.html"))}
    if DIST / "index.html" not in pages:
        raise SystemExit("Missing built site. Run npm run build first.")

    failures = []
    count = 0
    for source, document in pages.items():
        origin = SITE + published_path(source)
        for line, reference in document.links:
            url = urlsplit(urljoin(origin, reference))
            if url.scheme not in ("http", "https") or url.netloc != urlsplit(SITE).netloc:
                continue
            count += 1
            target = target_file(unquote(url.path))
            fragment = unquote(url.fragment)
            reason = None
            if target is None or not target.is_file():
                reason = "missing target under the site base"
            elif fragment and target in pages and fragment not in pages[target].anchors:
                reason = "missing fragment"
            if reason:
                relative = source.relative_to(DIST)
                failures.append(f"{relative}:{line}: {reference} ({reason})")

    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Checked {count} internal references across {len(pages)} HTML files. All resolve.")


if __name__ == "__main__":
    main()
