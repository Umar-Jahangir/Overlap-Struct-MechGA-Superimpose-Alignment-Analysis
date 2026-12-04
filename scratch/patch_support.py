with open('core/mismatch/checks/support.py', 'rb') as f:
    c = f.read()

idx = c.find(b'def _missing(env, item, mech_fam, str_fam, search_mm) -> list[Finding]:')
insert_after = b'"""No member within the search radius \xe2\x80\x94 the support has nothing to sit on."""\r\n'
idx2 = c.find(insert_after, idx) + len(insert_after)

patch = b'    if str_fam == "str_plate":\r\n        return []\r\n'
c = c[:idx2] + patch + c[idx2:]

with open('core/mismatch/checks/support.py', 'wb') as f:
    f.write(c)
print('Updated support.py successfully')
