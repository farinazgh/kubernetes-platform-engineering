# Lab 06.1 — Hubble CLI and Relay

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

## Next

- Lab 06.2 — Generate Shopping Cart traffic and observe forwarded and dropped L3/L4 flows.
