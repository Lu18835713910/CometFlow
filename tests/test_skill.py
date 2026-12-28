"""Exercise the standalone Skill exactly as a copied folder would run."""

import json
import subprocess
import sys
from pathlib import Path

from cometflow.pipeline import run
from cometflow.simulation import generate

REVIEW = (
    Path(__file__).resolve().parents[1]
    / "skills/process-comet-photos/scripts/review.py"
)


def review(path, *args, code=0):
    original = path.read_bytes()
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(REVIEW), str(path), *args],
        check=False,
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == code, result.stderr
    assert path.read_bytes() == original
    return result.stdout


def test_bilingual_review(tmp_path):
    out = tmp_path / "result"
    run(generate(tmp_path / "lights"), out)
    path = out / "report.json"
    zh = review(path)
    assert "参考通道  G" in zh and zh.count("局部采用") == 2
    assert review(path, "--lang", "en").count("applied locally") == 2

    # A local match can still fail the final screen.
    report = json.loads(path.read_text(encoding="utf-8"))
    report["decisions"]["R"] = {"gain": None, "used_pixels": 0}
    report["frames"]["R"][0]["stable"] = False
    report["unused"] = "NEVER_ECHO"
    path.write_text(json.dumps(report), encoding="utf-8")
    en = review(path, "--lang", "en")
    assert "insufficient support" in en and "fallback (0 px)" in en
    assert "NEVER_ECHO" not in en
    assert f"Unstable centre IDs {report['frames']['R'][0]['id']}" in en

    report["outside_fraction"] = 1.5
    path.write_text(json.dumps(report), encoding="utf-8")
    assert "stack" in review(path, code=2)


def test_single_image_report(tmp_path):
    path = tmp_path / "report.json"
    path.write_text('{"plane": 0}', encoding="utf-8")
    assert "单图" in review(path, code=2)
    assert "unsupported" in review(path, "--lang", "en", code=2)
