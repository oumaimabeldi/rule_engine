from app.seeds.seed_synthetic_files import generate_one_file

d, label, motif = generate_one_file()
print(f"Segment       : {d['segment']}")
print(f"Co-emprunteur : {d['has_coborrower']}")
print(f"Nb credits    : {d['current_credits_count']}")
print(f"Nb comptes    : {d['nb_bank_accounts']}")
print(f"Salaire total : {d['total_household_salary']}e")
print(f"TAEAP         : {d['taeap']}%")
print(f"RAV/personne  : {d['rav_per_person']}e")
print(f"Label         : {label}")
print(f"Motif         : {motif}")
if d.get("has_coborrower"):
    print(f"Conjoint RDC  : income={d['coborrower_rdc_total_income_3m']}e  expenses={d['coborrower_rdc_total_expenses_3m']}e")
print(f"Banque princ. : {d['main_bank']}")
print(f"1er credit    : {d['credits_list'][0]['creditor']} - {d['credits_list'][0]['type']} - CRD={d['credits_list'][0]['outstanding_capital']}e")