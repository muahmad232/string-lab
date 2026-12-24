import pytest

from backend.settings import LOCAL_ORIGINS, cors_origins


def test_default_local_origins(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert cors_origins() == LOCAL_ORIGINS


def test_exact_production_origins(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://demo.vercel.app/, https://demo.example.com")
    assert cors_origins() == ["https://demo.vercel.app", "https://demo.example.com"]


@pytest.mark.parametrize("origin", ["*", "https://*.vercel.app", "https://demo.vercel.app/path", "demo.vercel.app", "https://demo.vercel.app?x=1"])
def test_invalid_origins_fail_fast(monkeypatch, origin):
    monkeypatch.setenv("CORS_ORIGINS", origin)
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        cors_origins()
