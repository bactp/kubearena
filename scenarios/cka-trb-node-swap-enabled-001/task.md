Worker node `w-1` is NotReady. Someone worked on that machine earlier today.

Find out on the node (`ssh w-1`, you have sudo there) why the kubelet does not run and repair the cause, so that the node reports Ready and stays that way after the machine is restarted. Do not change the kubelet's own configuration to work around the problem, and do not delete or cordon the node.
