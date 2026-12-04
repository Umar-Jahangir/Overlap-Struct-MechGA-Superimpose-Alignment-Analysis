with open('core/mismatch/render.py', 'rb') as f:
    c = f.read()
old = b'if sev == "INFO" and not draw_info:'
new = b'if sev in ("INFO", "REVIEW") and not draw_info:'
assert old in c
c = c.replace(old, new)
with open('core/mismatch/render.py', 'wb') as f:
    f.write(c)
print('Updated core/mismatch/render.py')
