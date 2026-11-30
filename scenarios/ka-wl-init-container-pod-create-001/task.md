In namespace `{{ns}}` create a Pod named `{{app}}` (write the manifest on your workstation and apply it):

- An **init container** named `prep`, image `busybox:1.36.1`, that writes the line `token={{token}}` into the file `/work/ready.txt`.
- A main container named `app`, image `busybox:1.36.1`, running `sh -c 'cat /work/ready.txt; exec sleep 3600'`.
- One Pod-level scratch volume named `work` (an `emptyDir`), mounted at `/work` in both containers.

The Pod must become Ready, and the log of container `app` must show the line written by the init container.
