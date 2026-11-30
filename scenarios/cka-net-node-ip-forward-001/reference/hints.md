# Hints
1. The probe asks the Service, so the packets leave `w-1`. Try to reach the server pod's IP from the client pod directly; then look at what the host does with traffic that is not addressed to itself (`sysctl net.ipv4.ip_forward`).
2. Forwarding is off. Find where the value is set so that it also holds after a reboot: `grep -rn ip_forward /etc/sysctl.conf /etc/sysctl.d`.
3. Change the value to 1 in the file that sets it, apply it with `sudo sysctl --system`, and wait for the client pod to turn Ready.
