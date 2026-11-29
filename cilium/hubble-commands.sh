#!/usr/bin/env bash
# Install hubble CLI and hubble relay, then observe L3/L4 and L7 flows in the shopping-cart namespace.
HUBBLE_VERSION=$(curl -fsSL https://raw.githubusercontent.com/cilium/hubble/main/stable.txt)
curl -L --fail --remote-name-all https://github.com/cilium/hubble/releases/download/${HUBBLE_VERSION}/hubble-linux-amd64.tar.gz{,.sha256sum}
sha256sum --check hubble-linux-amd64.tar.gz.sha256sum && tar -xzf hubble-linux-amd64.tar.gz -C /usr/local/bin
hubble version
hubble status

# Original label filters retained: verify org=analytics and org=commerce match current pod labels.
# L3/L4 — Show the last five dropped analytics-to-cart-api flows to inspect expected denials.
hubble observe --from-label "org=analytics" --to-label "class=cart-api" --verdict DROPPED --last 5

# L3/L4 — Show the last five forwarded commerce-to-cart-api flows to inspect permitted traffic.
hubble observe --from-label "org=commerce" --to-label "class=cart-api" --verdict FORWARDED --last 5

# L3/L4 — Inspect the latest matching dropped flow as full JSON to diagnose the denial.
hubble observe --from-label "org=analytics" --to-label "class=cart-api" --verdict DROPPED --last 1 -o json | jq .

# L3/L4 — Extract endpoints, verdict, drop reason, direction and transport to diagnose the drop.
hubble observe --from-label "org=analytics" --to-label "class=cart-api" --verdict DROPPED --last 1 -o json | jq '.flow | {
  time,
  source: .source.pod_name,
  destination: .destination.pod_name,
  verdict,
  drop_reason_desc,
  traffic_direction,
  l4
}'

# Run in a separate terminal while issuing the Kubernetes policy tests; stop with Ctrl-C.
# L7 — Stream live shopping-cart HTTP flows to correlate requests with observed policy verdicts.
hubble observe --namespace shopping-cart --protocol http --follow

# Generate a successful storefront GET before querying HTTP 200 flows.
# L7 — Extract the latest matching HTTP 200 flow's application-layer data to inspect the response.
hubble observe --namespace shopping-cart --protocol http --http-status 200 --last 1 -o json | jq '.flow.l7'

# L7 — Extract HTTP method, URL, status and latency in milliseconds to summarize the response.
hubble observe --namespace shopping-cart --protocol http --http-status 200 --last 1 -o json | jq '.flow.l7 | {
  method: .http.method,
  url: .http.url,
  status: .http.code,
  latency_ms: (.latency_ns | tonumber / 1000000)
}'
