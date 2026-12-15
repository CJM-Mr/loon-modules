#!/usr/bin/env python3
"""Fetch the upstream Siri.LLM.lpx plugin and convert it to a Loon module.

Upstream: https://github.com/githubdulong/Script (BabyBackup/siri-llm/Siri.LLM.lpx)
Output:   Siri.LLM.module, using the new Loon Script syntax (3.5.1 build 983+).
"""

import pathlib
import re
import sys
import time
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/githubdulong/Script/master/BabyBackup/siri-llm/Siri.LLM.lpx"
OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "Siri.LLM.module"


def fetch(url: str) -> str:
    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "siri-llm-loon/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8")
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"fetch attempt {attempt} failed: {exc}", file=sys.stderr)
            if attempt < 3:
                time.sleep(5 * attempt)
    raise SystemExit(f"failed to fetch upstream: {last_err}")


def split_options(text: str) -> list[str]:
    """Split 'a=1, b={x, y}, tag=foo bar' on commas outside braces/quotes."""
    parts, buf, depth, quote = [], [], 0, None
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch == "{":
            depth += 1
            buf.append(ch)
        elif ch == "}":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def convert_script_line(line: str) -> str:
    s = line.strip()
    m = re.match(r"^http-(request|response)\s+(\S+)\s+script-path=(\S+?)(?:,(.*))?$", s)
    if not m:
        raise ValueError(f"unsupported script line: {s[:80]}")
    kind, pattern, path, rest = m.group(1), m.group(2), m.group(3), m.group(4) or ""

    opts = []
    argument = None
    for part in split_options(rest):
        if not part:
            continue
        key, _, value = part.partition("=")
        key, value = key.strip(), value.strip()
        if key == "argument":
            inner = value.strip()
            if inner.startswith("{") and inner.endswith("}"):
                inner = inner[1:-1]
                names = [x.strip() for x in inner.split(",") if x.strip()]
                argument = "{" + ", ".join("${" + n + "}" for n in names) + "}"
            else:
                argument = '"' + inner.replace('"', '\\"') + '"'
        elif key == "requires-body":
            opts.append(f"requires_body={value}")
        elif key == "binary-body-mode":
            opts.append(f"binary_body_mode={value}")
        elif key == "timeout":
            opts.append(f"timeout={value}")
        elif key == "enable":
            opts.append(f"enable={value}")
        elif key == "tag":
            tag = value.strip().strip('"')
            opts.append(f'tag="{tag}"')
        else:
            opts.append(f"{key}={value}")

    head = f'{kind} if ${{url}} ~= /{pattern}/i then script("{path}"'
    if argument:
        head += f", {argument}"
    head += ")"
    if opts:
        head += " with " + ", ".join(opts)
    return head


def convert(text: str) -> str:
    lines = text.splitlines()
    out, section = [], None
    for raw in lines:
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            out.append(line)
            continue
        if section == "Script" and (line.startswith("http-request ") or line.startswith("http-response ")):
            out.append(convert_script_line(line))
            continue
        out.append(raw)
    # normalise MITM spacing and strip empty separator lines inside sections
    result = []
    for i, l in enumerate(out):
        if l.startswith("hostname = "):
            l = "hostname=" + l[len("hostname = "):]
        if l.strip() == "" and result and result[-1].strip() != "":
            nxt = next((x for x in out[i + 1:] if x.strip()), "")
            if nxt.startswith("[") or result[-1].startswith("#!"):
                result.append(l)
            continue
        result.append(l)
    return "\n".join(result).strip() + "\n"


def main() -> None:
    upstream = fetch(UPSTREAM)
    module = convert(upstream)
    legacy = [l for l in module.splitlines() if l.startswith(("http-request ", "http-response "))]
    if "script(" not in module or legacy:
        raise SystemExit("conversion sanity check failed: legacy script lines remain")
    old = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else None
    if old == module:
        print("no changes")
        return
    OUTPUT.write_text(module, encoding="utf-8")
    print(f"wrote {OUTPUT.name} ({len(module)} bytes)")


if __name__ == "__main__":
    main()
