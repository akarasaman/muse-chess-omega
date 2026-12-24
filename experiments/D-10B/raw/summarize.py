import json, glob, collections
recs=[]
for f in sorted(glob.glob('/home/hatch/workspace/proactivity/2026-12-16-d10b-classification/group*.jsonl')):
    for line in open(f):
        if line.strip(): recs.append(json.loads(line))
print(f"games={len(recs)} reproduced={sum(r['reproduced'] for r in recs)}")
for r in recs:
    if not r['reproduced']:
        print("MISMATCH", r['group'], r['seed'], r['plies'], r['termination'], "expected", r['expected_plies'], r['expected_termination'])
tf=[r for r in recs if r['termination']=='THREEFOLD_REPETITION']
print(f"threefold={len(tf)}")
for r in tf:
    fc=r['final_cycle']
    print(f"\n{r['group']} seed{r['seed']} plies={r['plies']} occ={r['occurrences_at_ply']} claim={r.get('claim_type')} claim_moves={r.get('claim_moves_san')} final_occ={r.get('final_position_occurrences')} matdiff={r['final_material_adv_minus_def']}")
    print(" moves:", ' '.join(r['moves_san']))
    print(" final_cycle:", fc['plies'], ' '.join(fc['moves']), fc['piece_move_counts'], "checks", fc['checks'])
    print(" full_segment:", r['full_segment']['plies'], r['full_segment']['piece_move_counts'], "checks", r['full_segment']['checks'])
    print(f" adv major total {r['adv_major_moves_total']}/{r['adv_plies_total']} adv plies, adv checks {r['adv_checks_total']}")
    for s in r['final_cycle_adv_root_stats']:
        print(f"  ply{s['ply']} chosen={s['chosen']}({s['chosen_piece']}) kingPrior={s['king_prior_mass']} majorPrior={s['major_prior_mass']} kingVis={s['king_visits']} majorVis={s['major_visits']} checks={s['check_moves']}")
# aggregates
print("\n=== AGGREGATE final cycles ===")
n=len(tf)
print("adv major moves in final cycle =0 :", sum(1 for r in tf if r['final_cycle']['adv_major_moves']==0), "/", n)
print("checks in final cycle =0 :", sum(1 for r in tf if r['final_cycle']['checks']==0), "/", n)
print("only kings move in final cycle:", sum(1 for r in tf if set(k.split(':')[1] for k in r['final_cycle']['piece_move_counts'])=={'K'}), "/", n)
stats=[s for r in tf for s in r['final_cycle_adv_root_stats']]
print("adv plies in final cycles:", len(stats))
print(" chosen king:", sum(1 for s in stats if s['chosen_piece']=='K'))
print(" chosen major:", sum(1 for s in stats if s['chosen_piece'] in 'QR'))
print(" mean king prior mass:", round(sum(s['king_prior_mass'] for s in stats)/len(stats),4))
print(" mean major prior mass:", round(sum(s['major_prior_mass'] for s in stats)/len(stats),4))
print(" mean king visits/32:", round(sum(s['king_visits'] for s in stats)/len(stats),2))
print(" mean major visits/32:", round(sum(s['major_visits'] for s in stats)/len(stats),2))
checks=[c for s in stats for c in s['check_moves']]
print("check candidates at those plies:", len(checks), "with 0 visits:", sum(1 for c in checks if c['visits']==0))
if checks:
    print(" check prior median-ish sorted:", sorted(c['prior'] for c in checks))
    print(" check visits sorted:", sorted(c['visits'] for c in checks))
# pattern labels
for r in tf:
    fc=r['final_cycle']
    kinds=set(k.split(':')[1] for k in fc['piece_move_counts'])
    if kinds=={'K'}: label='両キング往復型（優勢駒固定）'
    elif fc['adv_major_moves']>0 and fc['checks']>0: label='優勢駒チェック含む反復型'
    elif fc['adv_major_moves']>0: label='優勢駒往復含む型'
    else: label='その他'
    print(r['group'], r['seed'], label)
