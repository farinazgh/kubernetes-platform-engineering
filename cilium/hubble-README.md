# Hubble CLI and Relay

## Objectives

- Move from Cilium network policy enforcement to network flow observability.
- Verify the existing Cilium agent, Hubble Relay and Hubble UI.
- Install the standalone Hubble CLI on the EC2 host (v1.20.4).
- Understand local node-level observation versus cluster-wide observation through Hubble Relay.
- Establish and verify access to Hubble Relay through localhost:4245.

## Commands

```bash
cilium status
hubble version
kubectl -n kube-system exec ds/cilium -c cilium-agent -- hubble status
```

Start port forwarding only if it is not already running:

```bash
cilium hubble port-forward &
```

If port 4245 is occupied, inspect the listener and reuse the existing connection if healthy:

```bash
ss -ltnp 'sport = :4245'
hubble status
```

## Results

- Cilium and Hubble Relay healthy.
- Hubble UI running.
- Hubble CLI v1.20.4 installed.
- Existing Cilium port-forward reused successfully.
- Hubble Relay health check: OK.
- Connected nodes: 1/1.
- Flow buffer: 4,095/4,095 (100%); normal circular buffer operation, not a measure of node overload.
- No new Kubernetes workloads or AWS resources required.


# Hubble HTTP and JSON Flow Observability

## L7 HTTP observability

Observe HTTP method, path, policy verdict, response status and latency without TCP-level noise. Keep the Lab 05 policy active.

```bash
hubble observe --namespace shopping-cart --protocol http --follow
```

### Observed results

| Operation | Request verdict | HTTP status | Latency |
|---|---|---|---|
| GET `/v1/cart` | FORWARDED | 200 | 20 ms |
| POST `/v1/cart/items` | FORWARDED | 200 | 3 ms |
| PUT `/v1/cart/discount` without header | DROPPED | 403 | 0 ms (reported) |
| PUT `/v1/cart/discount` with correct header | FORWARDED | 200 | 4 ms |

For the denied HTTP operation, Hubble recorded:

```text
http-request  DROPPED   (PUT /v1/cart/discount)
http-response FORWARDED (HTTP 403)
```

Envoy rejects the request and returns a 403 response to the client. The response itself is forwarded successfully. The denied operation does not reach the application.

## JSON flow inspection

### Objective

Pick one denied network flow and **zoom in** to understand who was communicating, where the packet was dropped and why.

Generate an unauthorized request:

```bash
kubectl exec -n shopping-cart deploy/analytics-worker -- \
  curl -sS --max-time 5 http://cart-api/v1/cart
```

Observed result: curl exit code 28 (connection timeout).

### Command

```bash
hubble observe \
  --from-label "org=analytics" \
  --to-label "class=cart-api" \
  --verdict DROPPED \
  --last 1 \
  -o json | jq .
```

| Argument | Purpose |
|---|---|
| `--from-label` | Select source workloads labeled `org=analytics` |
| `--to-label` | Select destination workloads labeled `class=cart-api` |
| `--verdict DROPPED` | Select dropped flow events |
| `--last 1` | Retrieve the most recent matching event |
| `-o json` | Return the event as structured JSON |
| `jq .` | Format JSON for readability |

### Observed network information

| OSI layer | JSON attribute | Observed value |
|---|---|---|
| L2 — Data Link | `ethernet` | Source and destination MAC addresses |
| L3 — Network | `IP.source` | `10.245.0.33` |
| L3 — Network | `IP.destination` | `10.245.0.49` |
| L4 — Transport | `l4.TCP.source_port` | 42210 |
| L4 — Transport | `l4.TCP.destination_port` | 80 |
| L4 — Transport | `l4.TCP.flags` | SYN |

### Observed Kubernetes and security context

| Attribute | Observed value |
|---|---|
| Source workload | analytics-worker |
| Source security identity | 434 |
| Destination workload | cart-api |
| Destination security identity | 61350 |
| Namespace | shopping-cart |
| Cluster | kubernetes |
| Node | ip-172-31-39-134 |
| Verdict | DROPPED |
| Drop reason | POLICY_DENIED (133) |
| Traffic direction | INGRESS |
| Flow type | L3_L4 |
| eBPF source file | bpf_lxc.c |
| Source line | 2401 |

The analytics-worker's TCP SYN was dropped by the cart-api ingress policy. The TCP connection was never established, so there was no HTTP request to inspect.

## Architectural takeaway

| Enforcement | Component | Observed outcome |
|---|---|---|
| L3/L4 — Unauthorized workload | eBPF | TCP timeout |
| L7 — Missing required HTTP header | Envoy | HTTP 403 |
| L7 — Correct HTTP header | Envoy | HTTP 200 |
| Network observability | Hubble | Visibility into all three scenarios |

- Text output: live, human-readable troubleshooting.
- JSON output: detailed investigation, programmatic filtering and automation.
- AWS parallel: VPC Flow Logs queried through Athena, with Hubble additionally providing Kubernetes identities, labels and policy context.
- No new infrastructure, network policies or AWS resources were required.
- JSON inspection of HTTP latency remains optional; the dropped-flow JSON was verified.

# Lab 06.5 — Hubble UI & Service Map

## Objective

Visualize workload communication, network dependencies and policy enforcement through Hubble UI.

##  Lessons Learned

- Hubble dynamically constructs a Service Map from observed network flows rather than static Kubernetes manifests.
- L3/L4 denial occurs in the eBPF dataplane before TCP connection establishment, resulting in a connection timeout.
- L7 denial occurs in Envoy after TCP connection establishment, resulting in HTTP 403 Forbidden.
- HTTP methods and paths are visible only when the HTTP traffic reaches the L7 inspection layer.
- Hubble provides unified visibility into both eBPF and Envoy policy enforcement.
- Service Map line styles represent observed traffic verdicts, not OSI layers directly.

##  Observed Service Map

```text
Line style      | Observed verdicts
----------------|--------------------------------
Grey solid      | No abnormal verdicts
Red dotted      | Mixed verdicts including drops
Red solid       | Exclusively dropped traffic
```

##  Architectural Responsibilities

```text
Component | Responsibility
----------|--------------------------------
Cilium    | Policy management
eBPF      | L3/L4 policy enforcement
Envoy     | L7 policy enforcement
Hubble    | Network observability
```

##  AWS Parallel

- **Security Groups:** Network-level filtering, comparable to L3/L4 enforcement.
- **AWS WAF:** HTTP-level filtering, comparable to L7 enforcement.

##  Results

Successfully visualized allowed traffic, L3/L4 drops and L7 denials without modifying existing infrastructure or network policies.

DNS dependency visualization remains for the next exercise.

