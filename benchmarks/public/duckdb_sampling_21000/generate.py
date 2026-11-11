"""Generate a public-issue-derived, entirely fictional CSV fixture."""

from pathlib import Path

output = Path(__file__).with_name("records.csv")
with output.open("w", encoding="utf-8", newline="") as handle:
    handle.write("name,company\n")
    for _ in range(20500):
        handle.write("Alice,Acme Corp\n")
    handle.write('Bob,"Beth, Bens. Co."\n')
print(output)
