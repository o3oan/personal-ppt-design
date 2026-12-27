#!/usr/bin/env python3
"""Production-path record validator. Checks that the record is complete; it does not run or certify any QA.

Paths: compiler (default), hybrid, direct. Every path must record the same QA checks; an alternative path never removes
source management, font, content-protection, render or G1-G4 checks. Unperformed checks must be recorded as NOT RUN with a reason.
"""
import argparse, json, sys
from pathlib import Path
PATHS = ('compiler', 'hybrid', 'direct')
BASES = ('feature_limit', 'composition_freedom', 'existing_deck_protection', 'other')
CHECKS = ('sources', 'fonts', 'content_protection', 'render', 'g1', 'g2', 'g3', 'g4')
STATES = ('PASS', 'FAIL', 'NOT RUN', 'N/A')
def _s(v): return isinstance(v, str) and bool(v.strip())

def template(path='compiler'):
    """Blank record: every check starts NOT RUN with a reason. Replace a state only with the evidence of a check that was actually performed."""
    rec = dict(path=path, tools=[dict(name='personal-ppt-design workflow.py', version='see package-manifest', purpose='compile, render, QA')],
               checks={k: dict(status='NOT RUN', reason='Not yet performed.') for k in CHECKS})
    if path != 'compiler': rec.update(reason='', selection_basis=['feature_limit'], compiler_unsupported=[''])
    if path == 'hybrid': rec['pages_by_path'] = dict(compiler=[], direct=[])
    return rec

def validate(rec):
    problems = []; notes = []
    p = rec.get('path')
    if p not in PATHS: problems.append('path must be one of compiler, hybrid, direct')
    if p in ('hybrid', 'direct'):
        if not _s(rec.get('reason')): problems.append('reason required for hybrid/direct')
        b = rec.get('selection_basis')
        if not (isinstance(b, list) and b and all(x in BASES for x in b)): problems.append('selection_basis must list at least one of '+', '.join(BASES))
        cu = rec.get('compiler_unsupported')
        if not (isinstance(cu, list) and cu and all(_s(x) for x in cu)): problems.append('compiler_unsupported must name the specific unsupported feature(s) or limitation(s)')
    tools = rec.get('tools')
    if not (isinstance(tools, list) and tools and all(isinstance(t, dict) and _s(t.get('name')) and _s(t.get('version')) and _s(t.get('purpose')) for t in tools)):
        problems.append('tools must list the tools actually used, each with name, version (or "unknown") and purpose')
    if p == 'hybrid':
        pb = rec.get('pages_by_path')
        if not (isinstance(pb, dict) and pb.get('compiler') and (pb.get('direct') or pb.get('hybrid'))): problems.append('hybrid needs pages_by_path with compiler pages and directly produced pages')
    checks = rec.get('checks')
    if not isinstance(checks, dict): problems.append('checks required')
    else:
        for k in CHECKS:
            c = checks.get(k)
            if not isinstance(c, dict) or c.get('status') not in STATES: problems.append(f'checks.{k}.status must be one of {STATES}'); continue
            if c['status'] == 'NOT RUN':
                if not _s(c.get('reason')): problems.append(f'checks.{k} NOT RUN needs a reason')
                else: notes.append(f'{k}: NOT RUN ({c["reason"]})')
            elif not _s(c.get('evidence')): problems.append(f'checks.{k} {c["status"]} needs evidence')
            if c['status'] == 'N/A' and not _s(c.get('reason')): problems.append(f'checks.{k} N/A needs an applicability reason')
        extra = set(checks) - set(CHECKS)
        if extra: notes.append('extra checks recorded: '+', '.join(sorted(extra)))
    return dict(status='INVALID' if problems else 'RECORD_COMPLETE', problems=problems, not_run=notes,
                limitation='Completeness of the record only; it does not verify that the checks were performed or the artifact is acceptable.')

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__); a.add_argument('record', nargs='?'); a.add_argument('--template', choices=PATHS, help='print a blank record for this path and exit'); a = a.parse_args()
    if a.template: print(json.dumps(template(a.template), ensure_ascii=False, indent=2)); sys.exit(0)
    if not a.record: a.error('give a record file or --template')
    r = validate(json.loads(Path(a.record).read_text())); print(json.dumps(r, ensure_ascii=False, indent=2)); sys.exit(1 if r['status'] == 'INVALID' else 0)
