# Hints
1. `helm install --help` documents `-f/--values` (a YAML file) and `--set`. Read the values file first; it contains more than the three values mentioned in the task.
2. A chart package (`.tgz`) can be installed directly: `helm install RELEASE ./file.tgz`. `helm show values PACKAGE` lists what it accepts.
3. When a value is given both in a file and with `--set`, the command line wins. Check what was applied with `helm get values RELEASE -n NS`.
