"""Prepare an explicitly authorized local Ed25519 review identity."""

import argparse
import csv
import os
import re
import subprocess
from datetime import date
from pathlib import Path

from rsec.datasets.review_security import Reviewers, openssl
from rsec.errors import RsecError
from rsec.utils import identifier, read_json, sha256, write_json


def restrict(directory):
    if os.name != "nt":
        directory.chmod(0o700)
        return
    response = subprocess.run(
        ["whoami.exe", "/user", "/fo", "csv", "/nh"],
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )
    sid = next(csv.reader(response.stdout.splitlines()))[1]
    if not re.fullmatch(r"S-1-(?:\d+-)*\d+", sid):
        raise RsecError("Cannot resolve current Windows identity")
    subprocess.run(
        ["icacls.exe", str(directory), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"],
        capture_output=True,
        check=True,
        timeout=10,
    )


def setup(root, reviewer_id, display_name, domains):
    identifier(reviewer_id)
    domain_map = read_json("configs/taxonomy.json")["domains"]
    if (
        not display_name.strip()
        or len(display_name.strip()) > 120
        or not domains
        or len(set(domains)) != len(domains)
        or not set(domains).issubset(domain_map)
    ):
        raise RsecError("Provide a real display name and valid distinct review domains")
    root = Path(root)
    if root.is_symlink() or root.parent.is_symlink():
        raise RsecError("Local reviewer directory must not be a symlink")
    root.mkdir(parents=True, exist_ok=True)
    directory = root / reviewer_id
    directory.mkdir(mode=0o700, exist_ok=False)
    restrict(directory)
    private = directory / "private.pem"
    public = directory / "public.pem"
    private.write_bytes(openssl(["genpkey", "-algorithm", "ED25519"]))
    if os.name != "nt":
        private.chmod(0o600)
    public.write_bytes(openssl(["pkey", "-in", str(private), "-pubout"]))
    registry = directory / "reviewers.json"
    write_json(
        registry,
        {
            "reviewers": [
                {
                    "id": reviewer_id,
                    "display_name": display_name.strip(),
                    "domains": sorted(domains),
                    "active": True,
                    "added_on": date.today().isoformat(),
                    "public_key": public.name,
                    "key_sha256": sha256(public),
                    "permissions": ["review"],
                }
            ]
        },
    )
    Reviewers(registry)
    return registry, private


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--domain", required=True, action="append")
    parser.add_argument("--create-key", action="store_true")
    args = parser.parse_args()
    if not args.create_key:
        parser.error("Provide --create-key only with the reviewer's explicit authorization")
    registry, private = setup(".rsec-local/reviewers", args.id, args.display_name, args.domain)
    print(f"Registry: {registry}\nPrivate key: {private}")


if __name__ == "__main__":
    main()
