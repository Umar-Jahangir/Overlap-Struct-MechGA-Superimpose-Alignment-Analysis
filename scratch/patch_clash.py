with open('core/mismatch/checks/mech_str_clash.py', 'rb') as f:
    c = f.read()

old = b'''        bearing = abs(off) < part.width / 2.0
        extra["pad_bearing"] = bearing
        return ("support_off_centre", "WARNING" if bearing else "REVIEW",
                abs(off) * mm, extra)'''

new = b'''        bearing = abs(off) < part.width / 2.0
        if not bearing:
            # Centre beyond the member's edge: neighbouring geometry, not a bearing issue
            return None
        extra["pad_bearing"] = bearing
        return ("support_off_centre", "WARNING", abs(off) * mm, extra)'''

assert old in c, "Old block not found"
c = c.replace(old, new)
with open('core/mismatch/checks/mech_str_clash.py', 'wb') as f:
    f.write(c)
print('Updated mech_str_clash.py')
