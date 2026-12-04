import sys
sys.path.insert(0, '.')
from core.findings import run as run_findings
from core.spotcheck_annotate import annotate_dxf

for jid in ['147164755609', 'af11fff9ce01']:
    print(f"Running pipeline for job {jid}...")
    run_findings(jid)
    annotate_dxf(jid)
    print(f"Job {jid} updated successfully.")
