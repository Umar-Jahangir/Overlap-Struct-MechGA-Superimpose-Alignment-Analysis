import sys
sys.path.insert(0, '.')
import core.mismatch as mismatch
import core.findings as findings
import core.spotcheck_annotate as spotcheck_annotate

for jid in ['147164755609', 'af11fff9ce01']:
    print(f"Running mismatch check for {jid}...")
    mismatch.run(jid)
    print(f"Running findings for {jid}...")
    findings.run(jid)
    print(f"Running spotcheck annotate for {jid}...")
    spotcheck_annotate.annotate_dxf(jid)
    print(f"Completed {jid} successfully!")
