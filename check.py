#!/usr/bin/env python3
"""frp Gateway Check: is my local site reachable through the tunnel?

The chain being checked: domain -> cloud server (public entry) -> frp
tunnel -> local service. This tool tests each layer it can reach and
names the likely broken layer when something fails.

Zero dependencies: socket, urllib, json, time only. Dry-run performs
NO network calls.
"""
import argparse, json, socket, sys, time, urllib.request, urllib.error

LAYERS = ["DNS", "cloud server / public entry", "frp tunnel",
          "local service"]


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    for field in ("domain", "public_url", "local_host", "local_port"):
        if field not in cfg:
            raise ValueError(f"config is missing required field: {field}")
    return cfg


def check_dns(domain: str) -> tuple[bool, str]:
    try:
        infos = socket.getaddrinfo(domain, None)
        addrs = sorted({info[4][0] for info in infos})
        return True, "resolves to " + ", ".join(addrs)
    except socket.gaierror as e:
        return False, f"does not resolve ({e})"


def check_public(url: str, timeout: float) -> tuple[bool, str, float]:
    start = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "frp-gateway-check"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            latency = (time.monotonic() - start) * 1000
            return True, f"HTTP {resp.status}", latency
    except urllib.error.HTTPError as e:
        latency = (time.monotonic() - start) * 1000
        return False, f"HTTP {e.code} (server answered, app layer problem?)", latency
    except Exception as e:  # URLError, timeout, TLS, ...
        latency = (time.monotonic() - start) * 1000
        return False, f"unreachable ({e})", latency


def check_local(host: str, port: int, timeout: float) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"{host}:{port} is listening"
    except OSError as e:
        return False, f"{host}:{port} not reachable ({e})"


def diagnose(results: dict) -> str:
    """Name the likely failure layer from which checks failed."""
    if not results["dns"][0]:
        return "Likely failure layer: DNS — the domain does not resolve. " \
               "Check the DNS record and registrar first."
    if not results["local"][0]:
        return "Likely failure layer: local service — nothing is " \
               "listening on the local port. Start the local app, then " \
               "check the frp client."
    if not results["public"][0]:
        return "Likely failure layer: cloud server / frp tunnel — DNS " \
               "is fine and the local service is up, but the public URL " \
               "fails. Check the cloud server, its firewall/security " \
               "group, and whether frps/frpc are running."
    return "All layers answered. If the site still feels wrong, the " \
           "problem is inside the app itself, not the chain."


def run_checks(cfg: dict, timeout: float) -> str:
    results = {
        "dns": check_dns(cfg["domain"]),
        "public": check_public(cfg["public_url"], timeout),
        "local": check_local(cfg["local_host"], int(cfg["local_port"]), timeout),
    }
    lines = [f"# Gateway status — {cfg['domain']}", ""]
    lines.append(f"- DNS: {'OK' if results['dns'][0] else 'FAIL'} — {results['dns'][1]}")
    ok, detail, latency = results["public"]
    lines.append(f"- Public URL {cfg['public_url']}: "
                 f"{'OK' if ok else 'FAIL'} — {detail}, {latency:.0f} ms")
    lines.append(f"- Local service: {'OK' if results['local'][0] else 'FAIL'} "
                 f"— {results['local'][1]}")
    lines.append("")
    lines.append(diagnose(results))
    lines.append("")
    lines.append("Note: latency here is one request from this machine; "
                 "public download speed is capped by the cloud server's "
                 "bandwidth, not by your local connection.")
    return "\n".join(lines) + "\n"


def dry_run(cfg: dict) -> str:
    lines = [f"# Gateway status — {cfg['domain']} (dry-run sample)", "",
             "- **Mode:** dry-run (no network calls were made)", "",
             "## Checks this tool would run", ""]
    lines.append(f"1. DNS: resolve {cfg['domain']} (layer: DNS)")
    lines.append(f"2. Public entry: GET {cfg['public_url']} and record "
                 f"status code + latency (layers: cloud server, frp tunnel)")
    lines.append(f"3. Local service: TCP connect to "
                 f"{cfg['local_host']}:{cfg['local_port']} "
                 f"(layer: local service)")
    lines += ["", "## Sample report (what a healthy run looks like)", "",
              f"- DNS: OK — {cfg['domain']} resolves",
              f"- Public URL {cfg['public_url']}: OK — HTTP 200, latency recorded at run time",
              f"- Local service: OK — {cfg['local_host']}:{cfg['local_port']} is listening",
              "",
              "All layers answered. If the site still feels wrong, the "
              "problem is inside the app itself, not the chain.",
              "",
              "## Sample report (what a broken run looks like)", "",
              f"- DNS: OK — {cfg['domain']} resolves",
              f"- Public URL {cfg['public_url']}: FAIL — unreachable",
              f"- Local service: OK — {cfg['local_host']}:{cfg['local_port']} is listening",
              "",
              "Likely failure layer: cloud server / frp tunnel — DNS is "
              "fine and the local service is up, but the public URL fails. "
              "Check the cloud server, its firewall/security group, and "
              "whether frps/frpc are running.",
              "",
              "Note: public download speed is capped by the cloud "
              "server's bandwidth, not by your local connection."]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="frp Gateway Check")
    ap.add_argument("--config", required=True, help="path to JSON config")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the checks and a sample report; "
                         "makes NO network calls")
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    try:
        cfg = load_config(args.config)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"Cannot load config {args.config}: {e}", file=sys.stderr)
        return 2

    result = dry_run(cfg) if args.dry_run else run_checks(cfg, args.timeout)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"Wrote {args.out}")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
