# frp Gateway Check

A tiny, zero-dependency checker for one specific setup: **my front end and back end run on a machine at home, and the public internet reaches them through a cheap cloud server, an frp tunnel, and a domain name.** When the site stops responding, this tool tells me which layer of that chain broke.

## Why this exists

The chain has four layers, and each fails differently:

```
visitor → domain (DNS) → cloud server (public entry) → frp tunnel → local service
```

- DNS stops resolving → nobody can find the server at all
- Cloud server down, or its firewall/security group blocks the port → the domain resolves but nothing answers
- frp client/server (frpc/frps) not running → the public port answers nothing even though the local app is fine
- Local service not started → the tunnel is up but there is nothing at the other end

Checking these by hand means `nslookup`, `curl`, and `netstat` in some order, every time. This tool just does that sequence and prints a plain-language report that names the likely failure layer.

One honest caveat about this setup: **public speed is capped by the cloud server's bandwidth**, not by my local connection. A bargain cloud plan with a few Mbps of bandwidth is fine as an entry point, but video or large files served through it will never be faster than that cap — the checker reports reachability and latency, it cannot widen the pipe.

## What it does

```bash
# No network calls at all — see the checks it would run and a sample report
python3 check.py --config config.example.json --dry-run

# Real check (copies of config.example.json with your real values)
python3 check.py --config my-site.json
```

The report covers:

1. **DNS** — does the domain resolve, and to what?
2. **Public URL** — reachable? status code? latency of one request
3. **Local service** — is anything listening on the configured local port?
4. **Diagnosis** — one sentence naming the likely failure layer (DNS / cloud server / frp tunnel / local service) and what to look at first

Config is a small JSON file — see `config.example.json`:

```json
{
  "domain": "site.example.com",
  "public_url": "https://site.example.com/",
  "local_host": "127.0.0.1",
  "local_port": 8000
}
```

## Project structure

```
check.py               # CLI entry point (zero dependencies, stdlib only)
config.example.json    # Example config with placeholder values
examples/
  sample-report.md     # A real dry-run output using the example config
```

## Roadmap

- [x] Dry-run mode (no network calls)
- [x] DNS / public URL / local port checks with failure-layer diagnosis
- [ ] Optional frpc process check on the local machine
- [ ] Simple history log so intermittent failures leave a trace

## 中文说明

我自己的前后端都跑在本地，靠一台国内云服务器 + frp 隧道 + 域名做公网入口。这个小工具就是给这条链路做体检的：域名解析、公网 URL 是否可达（状态码+延迟）、本地端口是否在监听，哪一层挂了就直接在报告里点名（DNS / 云服务器 / frp 隧道 / 本地服务）。也要说清这套方案的硬伤：公网速度被云服务器的带宽封顶，本地再快也没用，检查工具只能报可达性和延迟，拓宽不了管道。

## License

MIT
