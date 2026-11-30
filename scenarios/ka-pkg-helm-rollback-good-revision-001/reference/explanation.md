# Roll back to the last healthy revision

## Approach
`helm history` shows four revisions. `helm get values --revision N` shows that revision 3 sets `image.tag` to a tag that does not exist and revision 4 only changes the greeting on top of it, so the latest healthy revision is 2. `helm rollback {{rel}} 2` creates revision 5 with revision 2's configuration.

## What the verifier checks
A new deployed revision (not 1 to 4) and no other deployed one, the greeting of revision 2, the default image, the Service port from the first install, a completed rollout with 2 ready endpoints, and revisions 1 to 4 still present with the revision-1 Secret unchanged.

## Why shortcuts fail
Rolling back one step lands on revision 3 (broken image). Rolling back to revision 1 gives the older greeting. Fixing the image with kubectl leaves the release at revision 4 with the wrong greeting. Reinstalling destroys the history.
