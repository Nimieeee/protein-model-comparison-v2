import os, csv, json, glob, numpy as np

AA3 = {'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','GLN':'Q','GLU':'E','GLY':'G','HIS':'H','ILE':'I',
       'LEU':'L','LYS':'K','MET':'M','PHE':'F','PRO':'P','SER':'S','THR':'T','TRP':'W','TYR':'Y','VAL':'V'}

def parse_cif(path):
    lines = open(path).read().splitlines()
    i = 0
    while i < len(lines) and not lines[i].startswith('_atom_site.'):
        i += 1
    if i >= len(lines): return None, None
    cols = []
    while i < len(lines) and lines[i].startswith('_atom_site.'):
        cols.append(lines[i].split('.')[1].strip()); i += 1
    idx = {c: k for k, c in enumerate(cols)}
    need = ['label_comp_id','label_atom_id','Cartn_x','Cartn_y','Cartn_z']
    if not all(c in idx for c in need): return None, None
    seq, ca = [], []
    seen = set()
    while i < len(lines) and not lines[i].startswith('#'):
        p = lines[i].split()
        if len(p) >= len(cols):
            comp, atom = p[idx['label_comp_id']], p[idx['label_atom_id']]
            if atom == 'CA':
                num = p[idx['label_seq_id']] if 'label_seq_id' in idx else str(len(seq))
                if num not in seen:
                    seen.add(num)
                    seq.append(AA3.get(comp, 'X'))
                    ca.append([float(p[idx['Cartn_x']]), float(p[idx['Cartn_y']]), float(p[idx['Cartn_z']])])
        i += 1
    return ''.join(seq), np.array(ca)

def parse_pdb_ca(path):
    ca, seen = [], set()
    for line in open(path):
        if line.startswith('ATOM') and line[12:16].strip() == 'CA':
            key = (line[21], line[22:27])
            if key in seen: continue
            seen.add(key)
            ca.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
    return np.array(ca)

def kabsch_rmsd(P, Q):
    n = min(len(P), len(Q))
    P, Q = P[:n], Q[:n]
    Pc, Qc = P - P.mean(0), Q - Q.mean(0)
    V, S, Wt = np.linalg.svd(Pc.T @ Qc)
    d = np.sign(np.linalg.det(V @ Wt.T))
    D = np.diag([1, 1, d])
    U = V @ D @ Wt
    diff = (Pc @ U) - Qc
    return float(np.sqrt((diff ** 2).sum() / n))

base = '~/Desktop/molence_extracted'
payload = {}
for f in glob.glob('~/Desktop/molence_payloads/batch*/*.json'):
    j = json.load(open(f))
    payload[j[0]['name']] = j[0]['sequences'][0]['proteinChain']['sequence']

backbones = {}
for c in ['IF_%03d' % k for k in range(1, 11)]:
    backbones[c] = parse_pdb_ca('~/Desktop/protein-run-v2/step5/inputs/%s.pdb' % c)

rows = []
for job in sorted(payload):
    case = [c for c in backbones if c in job][0]
    hits = glob.glob(os.path.join(base, '*', job + '-*', job, 'seed_*', 'predictions'))
    if not hits:
        rows.append(dict(job=job, case=case, err='no prediction dir')); continue
    best, rmsds, seqok = 1e9, [], None
    for d in sorted(hits):
        for cif in sorted(glob.glob(d + '/*_sample_*.cif')):
            seq, ca = parse_cif(cif)
            if ca is None or len(ca) == 0: continue
            seqok = (seq == payload[job]) if seqok is None else (seqok and seq == payload[job])
            bb = backbones[case]
            if abs(len(ca) - len(bb)) > 0:
                r = kabsch_rmsd(ca, bb[:len(ca)]) if len(ca) <= len(bb) else None
            else:
                r = kabsch_rmsd(ca, bb)
            if r is not None:
                rmsds.append(r); best = min(best, r)
    rows.append(dict(job=job, case=case, n=len(rmsds), seq_matches_payload=bool(seqok),
                     best=round(best, 3) if rmsds else None,
                     mean=round(float(np.mean(rmsds)), 3) if rmsds else None,
                     ok=best <= 2.0 if rmsds else False))

json.dump(rows, open('~/Desktop/protein-run-v2/_protocol/molence_scores.json', 'w'), indent=1)

def arm_of(j):
    return 'A' if not j.startswith(('armB', 'armC')) else ('B' if j.startswith('armB') else 'C')
def model_of(j):
    t = j.replace('armB_', '').replace('armC_', '')
    return t.split('_')[0]

print('%-22s %-6s %6s %6s %6s %s' % ('model', 'arm', 'jobs', '<=2A', 'bestR', 'meanR'))
import collections
agg = collections.defaultdict(list)
for r in rows:
    agg[(model_of(r['job']), arm_of(r['job']))].append(r)
for (m, a), rs in sorted(agg.items()):
    ok = sum(1 for r in rs if r.get('ok'))
    best = np.mean([r['best'] for r in rs if r.get('best') is not None])
    mean = np.mean([r['mean'] for r in rs if r.get('mean') is not None])
    print('%-22s %-6s %6d %6d %6.2f %6.2f' % (m, a, len(rs), ok, best, mean))
mism = [r['job'] for r in rows if r.get('seq_matches_payload') is False]
print('jobs whose CIF sequence != payload:', len(mism), mism[:10])
errs = [r for r in rows if r.get('err') or r.get('best') is None]
print('jobs with errors/no coords:', len(errs), [e['job'] for e in errs][:10])
