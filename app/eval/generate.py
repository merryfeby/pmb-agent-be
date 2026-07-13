import pandas as pd
df = pd.read_csv("ragas_result3.csv")
print(df)
print(f"\nRata-rata score:")
print(df[['context_precision', 'answer_relevancy', 'faithfulness', 'answer_correctness']].mean())
