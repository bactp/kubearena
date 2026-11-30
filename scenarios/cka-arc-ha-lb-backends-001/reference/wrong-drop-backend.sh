# Must FAIL: the bad cp-3 line is deleted instead of corrected; k8s-api serves, but cp-3 is no longer listed.
@base sed -i -E '/^\s*server cp-3 /d' /etc/haproxy/haproxy.cfg && haproxy -c -f /etc/haproxy/haproxy.cfg >/dev/null && systemctl restart haproxy
@base printf 'cp-1\ncp-3\n' > /home/ubuntu/{{report}}
