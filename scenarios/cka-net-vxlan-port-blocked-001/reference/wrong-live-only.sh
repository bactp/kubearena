# Must FAIL: the rule is deleted now, but the enabled unit inserts it again at the next boot.
@w-1 iptables -t raw -D PREROUTING -p udp --dport 4789 -j DROP
