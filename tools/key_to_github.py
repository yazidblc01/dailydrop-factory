"""Gives GitHub the Google voice key from .env, without ever showing it: through the gh app when it's there and signed in, otherwise the key goes
on the clipboard and the right GitHub page opens.

    python -m tools.key_to_github
"""
import re
import shutil
import subprocess

from config import ROOT

REPO, NAME = "yazidblc01/dailydrop-factory", "GEMINI_API_KEY"


def main():
    env = ROOT / ".env"
    m = re.findall(rf"^\s*(?:export\s+)?{NAME}\s*=\s*['\"]?([^\s'\"#]+)", env.read_text() if env.exists() else "", re.M)
    if not m:
        return print("      no Google key in .env, nothing done")
    key = m[-1]
    if shutil.which("gh") and subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0:
        if subprocess.run(["gh", "secret", "set", NAME, "--repo", REPO], input=key, text=True, capture_output=True).returncode == 0:
            return print("      ✅ GitHub has the Google key, nothing to do")
    subprocess.run(["pbcopy"], input=key, text=True, check=True)
    subprocess.run(["open", f"https://github.com/{REPO}/settings/secrets/actions/new"], check=True)
    print(f"      👉 A GitHub page just opened. Name: {NAME}   Secret: press Cmd+V   then click Add secret")


if __name__ == "__main__":
    main()
