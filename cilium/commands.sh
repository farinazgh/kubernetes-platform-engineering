#!/usr/bin/env bash
# 01 — Policy and Service inventory
# Management (L3/L4/L7) — List namespaced Cilium policies to inspect configured rules.
kubectl get cnp -A

# Management (L3/L4/L7) — List cluster-wide Cilium policies to inspect global rules.
kubectl get ccnp

# Management (L3/L4) — List Kubernetes NetworkPolicies to check for additional restrictions.
kubectl get networkpolicy -A

# Management (L3/L4) — List EndpointSlices to identify Service backend IPs and ports.
kubectl get endpointslices -n shopping-cart

# 02 — L3/L4 source connectivity and Service load balancing
# L3/L4 + L7 — Send storefront GET to verify permitted connectivity and establish an HTTP baseline.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i http://cart-api/v1/cart

# L3/L4 — Send analytics-worker GET to verify the expected source-policy denial.
kubectl exec -n shopping-cart deploy/analytics-worker -- curl -sS --max-time 5 -i http://cart-api/v1/cart

# L3/L4 — Send analytics-worker POST to check that source restrictions apply regardless of method.
kubectl exec -n shopping-cart deploy/analytics-worker -- curl -sS --max-time 5 -i -X POST http://cart-api/v1/cart/items

# L3/L4 — Send analytics-worker PUT to check that source restrictions apply regardless of path.
kubectl exec -n shopping-cart deploy/analytics-worker -- curl -sS --max-time 5 -i -X PUT http://cart-api/v1/cart/discount

# L4 — Send 10 separate HTTP requests to check Service backend distribution if responses identify pods.
kubectl exec -n shopping-cart deploy/storefront -- \
  sh -c 'for i in $(seq 1 10); do
    curl -sS --max-time 5 http://cart-api/v1/cart
    echo
  done'

# 03 — Direct pod IP and port connectivity

# Management (L3) — Retrieve the cart-api pod IP to bypass the Service virtual IP.
CART_IP=$(kubectl get pod -n shopping-cart cart-api-f9775db54-b4d22 -o jsonpath='{.status.podIP}')

# L3/L4 — Access the pod IP on TCP/8080 to test connectivity without Service port translation.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i "http://$CART_IP:8080"

# L4 test setup — Start an HTTP listener on TCP/8080 only if the port is free and Python is installed.
# Optional: foreground command; use a separate terminal if needed.
kubectl exec -n shopping-cart cart-api-f9775db54-b4d22 -- python -m http.server 8080 --bind 0.0.0.0

# 04 — L7 HTTP method and path policy
# Reuse the storefront GET baseline from section 02.

# L7 — Send POST /v1/cart/items to verify permitted item additions.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i -X POST http://cart-api/v1/cart/items

# 05 — L7 HTTP header policy

# L7 — Send PUT without X-Internal-Request to verify denial when the header is missing.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i -X PUT http://cart-api/v1/cart/discount

# L7 — Send PUT with X-Internal-Request: False to verify denial for a mismatched value.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i -X PUT -H "X-Internal-Request: False" http://cart-api/v1/cart/discount

# L7 — Send PUT with X-Internal-Request: True to verify access with the required header value.
kubectl exec -n shopping-cart deploy/storefront -- curl -sS --max-time 5 -i -X PUT -H "X-Internal-Request: True" http://cart-api/v1/cart/discount
