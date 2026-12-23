import sys

from jarvis import shell


def test_decode_turkish_oem(monkeypatch):
    monkeypatch.setattr(shell, "codepages", lambda: ["utf-8", "cp857", "cp1254"])
    raw = "C:\\Users\\Huawei\\OneDrive\\Masaüstü".encode("cp857")
    assert shell.decode(raw).endswith("Masaüstü")


def test_decode_empty():
    assert shell.decode(None) == ""
    assert shell.decode(b"") == ""


def test_run_returns_text():
    result = shell.run([sys.executable, "-c", "print('şğüİ')"])
    assert result.stdout.strip() == "şğüİ"
