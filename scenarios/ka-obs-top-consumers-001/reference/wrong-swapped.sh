# Must FAIL: the two answers are swapped (the memory consumer is reported as the CPU consumer and vice versa).
@base mkdir -p /home/ubuntu/top && echo {{pre}}-{{mem}} > /home/ubuntu/top/cpu.txt && echo {{pre}}-{{cpu}} > /home/ubuntu/top/memory.txt
