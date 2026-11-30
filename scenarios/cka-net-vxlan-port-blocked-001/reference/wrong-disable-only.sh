# Must FAIL: the unit is disabled for the next boot, but the rule it inserted is still active.
@w-1 systemctl disable {{unit}}.service
