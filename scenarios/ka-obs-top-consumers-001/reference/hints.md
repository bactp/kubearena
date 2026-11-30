# Hints
1. `kubectl top pods -n {{ns}}` shows what each pod uses now, as reported by metrics-server. `kubectl describe node` and the pod specs show requests and limits, which are something else.
2. `kubectl top pods` takes `--sort-by=cpu` or `--sort-by=memory`; the first line after the header is the answer.
3. `kubectl -n {{ns}} top pods --sort-by=cpu --no-headers | head -1 | awk '{print $1}' > ~/top/cpu.txt` (create `~/top` first), and the same with `memory`.
