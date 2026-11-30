# Hidden oracle. One command per line, replayed through the Tool Gateway.
kubectl explain reservation.spec
kubectl explain reservation.spec.contact
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-good.yaml
kubectl -n {{ns}} get reservations.booking.kubearena.example
