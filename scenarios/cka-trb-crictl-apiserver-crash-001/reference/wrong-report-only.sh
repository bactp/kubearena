# Must FAIL: the crash is diagnosed and reported correctly but nothing is repaired.
@cp-1 printf 'exit_code=1\nmissing=/etc/kubernetes/pki/{{badname}}\n' > /home/ubuntu/apiserver-crash.txt
