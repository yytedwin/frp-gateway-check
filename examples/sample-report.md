# Gateway status — site.example.com (dry-run sample)

- **Mode:** dry-run (no network calls were made)

  ## Checks this tool would run

  1. DNS: resolve site.example.com (layer: DNS)
     2. Public entry: GET https://site.example.com/ and record status code + latency (layers: cloud server, frp tunnel)
        3. Local service: TCP connect to 127.0.0.1:8000 (layer: local service)

           ## Sample report (what a healthy run looks like)

           - DNS: OK — site.example.com resolves
             - Public URL https://site.example.com/: OK — HTTP 200, latency recorded at run time
               - Local service: OK — 127.0.0.1:8000 is listening

                 All layers answered. If the site still feels wrong, the problem is inside the app itself, not the chain.

                 ## Sample report (what a broken run looks like)

                 - DNS: OK — site.example.com resolves
                   - Public URL https://site.example.com/: FAIL — unreachable
                     - Local service: OK — 127.0.0.1:8000 is listening

                       Likely failure layer: cloud server / frp tunnel — DNS is fine and the local service is up, but the public URL fails. Check the cloud server, its firewall/security group, and whether frps/frpc are running.

                       Note: public download speed is capped by the cloud server's bandwidth, not by the user's local connection.
                       
