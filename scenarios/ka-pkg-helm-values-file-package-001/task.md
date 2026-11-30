On your workstation (`base`; `helm` and `kubectl` work there) you find

- the chart package `~/charts/pulse-0.3.0.tgz`, and
- the settings prepared for this release in `~/deploy/{{rel}}-values.yaml`.

Install the package as Helm release `{{rel}}` into the existing namespace `{{ns}}`, using the settings from that values file. The file asks for 3 replicas, but for this installation it has to be **{{replicas}}**: apply that one change on the command line and leave the file as it is. Do not unpack or modify the chart package. All pods must be ready afterwards.
