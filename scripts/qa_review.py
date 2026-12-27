"""Evidence ledger for manual G1–G4; does not independently authenticate reviews."""
from qa_engine import digest
GATES=('G1','G2','G3','G4')
def adjudicate(report,review):
    if review.get('artifact_sha256')!=report['artifact_sha256'] or review.get('report_sha256')!=digest(report):raise ValueError('review bound to different artifact/report')
    gates={};rows=review.get('gates',{});decisions=review.get('findings',{});findings={f['id']:f for f in report['findings']}
    if not set(decisions)<=set(findings):raise ValueError('unknown finding decision')
    unresolved=[];confirmed=[]
    for fid,f in findings.items():
        d=decisions.get(fid,{})
        if f['status']=='FAIL' or d.get('decision')=='confirmed':confirmed.append(fid)
        elif d.get('decision')!='resolved' or not str(d.get('reason','')).strip() or not str(d.get('evidence','')).strip():unresolved.append(fid)
    reasons = {}
    critique = report.get('deliverable_type') == 'critique'
    for gate in GATES:
        row=rows.get(gate,{});status=row.get('status','NOT RUN')
        if status not in ('PASS','FAIL','NOT RUN','N/A'):raise ValueError('invalid gate state')
        if gate not in rows:
            reasons[gate] = 'Independent gate review not supplied.'
        elif status == 'NOT RUN':
            if not isinstance(row.get('reason'), str) or not row['reason'].strip():
                raise ValueError(f'{gate} NOT RUN requires a reason')
            reasons[gate] = row['reason']
        if status == 'N/A' and not (critique and gate == 'G4'):
            raise ValueError(f'{gate} is required for this deliverable')
        if status in ('PASS','N/A','FAIL') and not all(isinstance(row.get(k), str) and row[k].strip() for k in ('reviewer','reason','evidence')):raise ValueError('gate evidence missing')
        if gate in ('G3','G4') and status=='PASS' and (report.get('render_check')!='PASS' or unresolved):
            status='NOT RUN'
            reasons[gate]='Rendered evidence or finding resolution is incomplete.'
        if gate=='G4' and report.get('gates',{}).get('G4')=='FAIL':status='FAIL'
        gates[gate]=status
    return {'status':'FAIL' if confirmed or 'FAIL' in gates.values() else 'REVIEW_RECORDED' if all(x in ('PASS','N/A') for x in gates.values()) and not unresolved else 'NOT RUN','gates':gates,'not_run_reasons':reasons,'confirmed':confirmed,'unresolved':unresolved,'limitation':'Review declarations are recorded, not independently verified; REVIEW_RECORDED is not automatic acceptance.'}


def template(report):
    """Blank review bound to this artifact and report. Every gate starts NOT RUN with a reason; findings have no decision yet.
    Fill a gate with PASS/FAIL only after an independent person or process has actually reviewed it (reviewer, reason, evidence required)."""
    return {'artifact_sha256': report['artifact_sha256'], 'report_sha256': digest(report),
            'gates': {g: {'status': 'NOT RUN', 'reason': 'Independent review not yet performed.'} for g in GATES},
            'findings': {f['id']: {'decision': '', 'reason': '', 'evidence': '', 'rule': f['rule'], 'page': f.get('page')} for f in report['findings']}}

def _main(argv=None):
    import argparse, json, sys
    from pathlib import Path
    p = argparse.ArgumentParser(description='G1-G4 evidence ledger. `template` writes a blank review; `check` adjudicates a filled one.')
    sub = p.add_subparsers(dest='cmd', required=True)
    t = sub.add_parser('template'); t.add_argument('qa_json'); t.add_argument('-o', '--out', required=True, help='new review.json path (must not exist)')
    c = sub.add_parser('check'); c.add_argument('qa_json'); c.add_argument('review_json')
    a = p.parse_args(argv)
    report = json.loads(Path(a.qa_json).read_text(encoding='utf-8'))
    if a.cmd == 'template':
        out = Path(a.out)
        if out.exists(): print(json.dumps({'status': 'FAIL', 'detail': f'{out} already exists'})); return 1
        out.write_text(json.dumps(template(report), ensure_ascii=False, indent=2), encoding='utf-8'); print(json.dumps({'status': 'TEMPLATE_WRITTEN', 'review': str(out)})); return 0
    try: r = adjudicate(report, json.loads(Path(a.review_json).read_text(encoding='utf-8')))
    except ValueError as exc: print(json.dumps({'status': 'FAIL', 'detail': str(exc)}, ensure_ascii=False, indent=2)); return 1
    print(json.dumps(r, ensure_ascii=False, indent=2)); return 1 if r['status'] == 'FAIL' else 0 if r['status'] == 'REVIEW_RECORDED' else 3

if __name__ == '__main__':
    import sys; sys.exit(_main())
