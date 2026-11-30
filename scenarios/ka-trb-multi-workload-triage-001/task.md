Namespace `{{ns}}` runs four independent applications, each as a Deployment with 2 replicas and a Service on port 80:
`{{a}}`, `{{b}}`, `{{c}}` and `{{d}}`. After a bad release exactly one of them is not working.

Find the broken application and repair it so that it is fully available and answers HTTP requests on its Service.

Constraints:
- Keep all four Deployments at 2 replicas and do not delete any of them.
- Do not modify nodes.
- Do not touch the applications that are already healthy.
