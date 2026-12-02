#!/usr/bin/env python3
"""Check that each <name>-topology-arm64.yaml differs from its <name>-topology.yaml only in arch settings.

An arm64 variant may change metadata.name (adding -arm64), hardware.cpu, a drive's inject_partition,
the image's arch suffix (bennu.qc2 or opc-amd64.qc2 -> bennu-arm64.qc2 or opc-arm64.qc2), and the
node's advanced and overrides blocks. Anything else (nodes, networks, addresses, injections) must match.

Usage: tools/check_arch_variants.py [repo root]   (needs pyyaml)
"""

import copy
import pathlib
import sys

import yaml


def image_role(image):
    name = image.removesuffix(".qc2")
    for suffix in ("-arm64", "-amd64"):
        name = name.removesuffix(suffix)
    return name


def normalize(doc):
    doc = copy.deepcopy(doc)
    doc["metadata"]["name"] = doc["metadata"]["name"].removesuffix("-arm64")
    for node in doc["spec"]["nodes"]:
        node.pop("advanced", None)
        node.pop("overrides", None)
        hardware = node.get("hardware", {})
        hardware.pop("cpu", None)
        for drive in hardware.get("drives", []):
            drive.pop("inject_partition", None)
            drive["image"] = image_role(drive["image"])
    return doc


def diff(a, b, path="$"):
    if type(a) is not type(b):
        return [f"{path}: {a!r} != {b!r}"]
    if isinstance(a, dict):
        out = []
        for key in sorted(set(a) | set(b), key=str):
            if key not in a or key not in b:
                out.append(f"{path}.{key}: only in {'arm64' if key in b else 'x86-64'}")
            else:
                out += diff(a[key], b[key], f"{path}.{key}")
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)} items != {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a!r} != {b!r}"]


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    failed = False
    for arm in sorted(root.glob("*/*-topology-arm64.yaml")):
        base = arm.with_name(arm.name.replace("-topology-arm64.yaml", "-topology.yaml"))
        if not base.exists():
            print(f"{arm}: no {base.name} next to it")
            failed = True
            continue
        problems = diff(normalize(yaml.safe_load(base.read_text())), normalize(yaml.safe_load(arm.read_text())))
        for problem in problems:
            print(f"{arm} vs {base.name}: {problem}")
        failed |= bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
