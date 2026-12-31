import pandas as pd,re,collections
B=pd.read_csv('questions_no_results.csv'); U=B.drop_duplicates(['ev','q'])
print(len(B),len(U)); w=collections.Counter()
for q in U.q:
    for x in set(re.findall(r"[A-Z][\w'’.-]+",q)): w[x]+=1
print(w.most_common(230))
