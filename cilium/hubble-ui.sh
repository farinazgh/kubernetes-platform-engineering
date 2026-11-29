kubectl get pods,svc -n kube-system -l k8s-app=hubble-ui
kubectl -n kube-system port-forward svc/hubble-ui 12000:80
ssh
ssh -i "moomin-mamma.pem" -N -L 12000:localhost:12000 ubuntu@ec2-3-250-223-43.eu-west-1.compute.amazonaws.com

kubectl exec -n shopping-cart deploy/storefront -- curl -sS http://cart-api/v1/cart

kubectl exec -n shopping-cart deploy/storefront -- curl -sS -X PUT http://cart-api/v1/cart/discount

kubectl exec -n shopping-cart deploy/analytics-worker -- curl -sS --max-time 5 http://cart-api/v1/cart