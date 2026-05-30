from app.seeds.seed_synthetic_files import generate_one_file

counts = {"ACCEPTED": 0, "PENDING": 0, "REJECTED": 0}
for i in range(300):
    _, label, _ = generate_one_file()
    counts[label] += 1

total = sum(counts.values())
print("Distribution sur 300 dossiers :")
for k, v in counts.items():
    print(f"  {k:10}: {v:4d} ({v/total*100:.0f}%)")