# Hints
1. `helm history RELEASE -n NS` lists the revisions; all of them may say `deployed`/`superseded`, so the list alone does not tell which one was healthy.
2. `helm get values RELEASE -n NS --revision N` (and `helm get manifest --revision N`) show what a given revision configured. Find the last one with an image tag that exists, and look at its greeting.
3. `helm rollback RELEASE REVISION -n NS --wait` creates a new revision with the configuration of REVISION. Without a REVISION number it goes back only one step.
