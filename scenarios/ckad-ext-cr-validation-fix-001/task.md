A custom resource definition `reservations.booking.kubearena.example` is installed in the cluster. On your workstation, `~/reservation-lab/booking.yaml` is meant to create the Reservation `booking-{{tbl}}` in namespace `{{ns}}` for a party of {{size}} at the `dinner` slot, with the contact e-mail `{{email}}`, but `kubectl apply -f` does not accept it.

Fix the manifest so that it conforms to the resource's schema (use `kubectl explain` and the error messages), keep the name, namespace and `notes` as they are, and apply it. Do not change the CustomResourceDefinition.
