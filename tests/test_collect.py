# ///////////////////////////////////////////////////////////////
# TEST_COLLECT
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import hashlib
import io
from pathlib import Path

# Third-party
import pytest

# Local
from trading_framework.infrastructure.data import collect
from trading_framework.infrastructure.data.sources import SOURCES

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

CONTENT = b"date,open\n"
SOURCE = {
    "file": "sample.csv",
    "url": "https://example.invalid/sample.csv",
    "sha256": hashlib.sha256(CONTENT).hexdigest(),
}
DATA = Path(__file__).resolve().parents[1] / ".tmp" / "dukascopy"


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def serve(monkeypatch, content):
    calls = []

    def urlopen(request, timeout):  # noqa: ARG001
        calls.append(request.full_url)
        return io.BytesIO(content)

    monkeypatch.setattr(collect.urllib.request, "urlopen", urlopen)
    return calls


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_matching_download(tmp_path, monkeypatch):
    calls = serve(monkeypatch, CONTENT)
    assert collect.download(SOURCE, tmp_path).read_bytes() == CONTENT
    collect.download(SOURCE, tmp_path)
    assert calls == [SOURCE["url"]]


def test_diverging_download_not_kept(tmp_path, monkeypatch):
    serve(monkeypatch, b"another version")
    with pytest.raises(collect.FingerprintMismatch):
        collect.download(SOURCE, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_diverging_local_file_reported(tmp_path, monkeypatch):
    calls = serve(monkeypatch, CONTENT)
    (tmp_path / "sample.csv").write_bytes(b"modified")
    with pytest.raises(collect.FingerprintMismatch):
        collect.download(SOURCE, tmp_path)
    assert calls == []


def test_non_https_url_refused(tmp_path):
    with pytest.raises(ValueError, match="HTTPS"):
        collect.download({**SOURCE, "url": "http://example.invalid/x"}, tmp_path)


def test_manifest_complete():
    for source in SOURCES.values():
        assert source["url"].startswith("https://")
        assert len(source["sha256"]) == 64
        assert all(day.year == source["year"] for day in source.get("closures", []))


@pytest.mark.integration
@pytest.mark.parametrize("name", SOURCES)
def test_local_files_match(name):
    path = DATA / SOURCES[name]["file"]
    if not path.exists():
        pytest.skip(f"{path.name} missing")
    collect.verify(path.read_bytes(), SOURCES[name])
