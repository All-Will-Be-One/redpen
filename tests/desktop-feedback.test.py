"""Exercise the installed hook renderer's desktop, TUI and structured outputs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

renderer = Path(__file__).resolve().parents[1] / "plugins/redpen-codex/shared/render_diff.py"


def render(raw, cache, host="Codex Desktop", mode="compact", output=""):
    env = dict(os.environ, REWRITTEN=raw, LT_LANGUAGE="english", REDPEN_OUTPUT=output,
               REDPEN_DESKTOP_BANNER=mode, CODEX_INTERNAL_ORIGINATOR_OVERRIDE=host,
               XDG_CACHE_HOME=str(cache))
    result = subprocess.check_output([sys.executable, renderer, "--codex-hook"],
                                     input=b"{}", env=env)
    return json.loads(result)


with tempfile.TemporaryDirectory() as tmp:
    cache = Path(tmp)
    short = "One short sentence."
    assert render("TRANSLATION\n" + short, cache)["systemMessage"] == short
    assert not (cache / "Redpen").exists()
    files = []
    for raw, full in [
        ("TRANSLATION\n" + "abc " * 150, ("abc " * 150).strip()),
        ("TRANSLATION\n1\n2\n3\n4", "1\n2\n3\n4"),
        ("[80] " + "word " * 400 + "\n──── Native style ────\nA suggestion.",
         "[80] " + ("word " * 400).strip() + "\n──── Native style ────\nA suggestion."),
    ]:
        msg = render(raw, cache)["systemMessage"]
        preview, location = msg.splitlines()
        assert len(preview) <= 57 and location.startswith("Full text: ")
        path = Path(location[len("Full text: "):]).expanduser()
        assert path.read_text() == full and path.stat().st_mode & 0o777 == 0o600
        files.append(path)
    assert len(set(files)) == len(files)
    assert render("TRANSLATION\n" + short, cache, mode="off") == {}
    assert len(list((cache / "Redpen").iterdir())) == 4
    long = "hello " * 90 + "world"
    assert render("TRANSLATION\n" + long, cache, host="codex-tui")["systemMessage"] == long
    assert render("TRANSLATION\n" + long, cache, output="structured")["rewrite"] == long
    assert len(list((cache / "Redpen").iterdir())) == 4
    msg = render("TRANSLATION\n" + long, files[0])["systemMessage"]
    assert len(msg) < 115 and "could not be saved" in msg
print("Desktop previews, private files, silent mode, write failures, TUI and structured output passed.")
