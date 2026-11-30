The `client` Deployment in namespace `{{ns}}` is meant to call the `{{svc}}` Service by its short name
(`http://{{svc}}/`), and the backend is healthy, but the client reports a failure on every request.

Make the client able to reach the Service again using that same short name.

Constraints:
- Do not change the client's image or command.
- Do not modify the `{{svc}}` Deployment or Service.
