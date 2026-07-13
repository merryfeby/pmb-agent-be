import os
import json
import time
import pandas as pd
from pathlib import Path
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.metrics import (
  AnswerCorrectness,
  ContextPrecision,
  Faithfulness,
  AnswerRelevancy
)
from ragas.dataset_schema import SingleTurnSample, EvaluationDataset
from ragas import evaluate
from ragas.run_config import RunConfig

OUTPUT_FILE = "ragas_result3.csv"
DELAY_BETWEEN_SAMPLES = 15

api_key = os.environ.get("GOOGLE_API_KEY")
if not api_key:
  raise ValueError("GOOGLE_API_KEY not set in environment")

print("🔧 Initializing LangChain components...")
llm_raw = ChatGoogleGenerativeAI(
  model="gemini-2.5-flash",
  google_api_key=api_key,
  temperature=0
)
embeddings_raw = GoogleGenerativeAIEmbeddings(
  model="models/gemini-embedding-2",
  google_api_key=api_key
)

ragas_llm = LangchainLLMWrapper(llm_raw)
ragas_embeddings = LangchainEmbeddingsWrapper(embeddings_raw)
print("✅ Ready!")

file_path = Path(__file__).parent / "testset" / "testset_with_answer2.json"
if not file_path.exists():
  raise FileNotFoundError(f"Testset not found: {file_path}")

with open(file_path, "r", encoding="utf-8") as f:
  data = json.load(f)

samples = []
for case in data["test_cases"]:
  sample = SingleTurnSample(
    user_input=case["question"],
    response=case["answer"],
    retrieved_contexts=case["contexts"],
    reference=case["ground_truth"]
  )
  samples.append(sample)

total_samples = len(samples)
print(f"Total samples: {total_samples}")

completed_indices = []
if os.path.exists(OUTPUT_FILE):
  existing_df = pd.read_csv(OUTPUT_FILE)
  completed_indices = existing_df.index.tolist()
  start_row = len(existing_df)
  print(f"📂 Found {start_row} existing results. Will skip those.")
else:
  start_row = 0
  print("Starting from scratch...")

for i in range(total_samples):
  if i in completed_indices:
    print(f"[{i+1}/{total_samples}] ⏭️ Skip (already done)")
    continue

  sample = samples[i]
  print(f"\n[{i+1}/{total_samples}] Processing...")

  eval_dataset = EvaluationDataset(samples=[sample])
  run_config = RunConfig(max_workers=1)

  metrics = [
    ContextPrecision(llm=ragas_llm),
    Faithfulness(llm=ragas_llm),
    AnswerCorrectness(llm=ragas_llm, embeddings=ragas_embeddings),
    AnswerRelevancy(llm=ragas_llm, embeddings=ragas_embeddings),
  ]

  try:
    result = evaluate(
      dataset=eval_dataset,
      metrics=metrics,
      embeddings=ragas_embeddings,
      run_config=run_config,
      show_progress=True
    )

    df_sample = result.to_pandas()

    if os.path.exists(OUTPUT_FILE):
      existing_df = pd.read_csv(OUTPUT_FILE)
      combined = pd.concat([existing_df, df_sample], ignore_index=True)
    else:
      combined = df_sample

    combined.to_csv(OUTPUT_FILE, index=False)
    print(f"💾 Saved! Total processed: {len(combined)}")

  except Exception as e:
    print(f"❌ Error on sample {i+1}: {e}")
    with open("error_log.txt", "a") as err_f:
      err_f.write(f"Sample {i+1}: {str(e)}\n")
    continue

  if i < total_samples - 1:
    print(f"⏳ Waiting {DELAY_BETWEEN_SAMPLES}s to avoid rate limit...")
    time.sleep(DELAY_BETWEEN_SAMPLES)

print(f"\n✅ ALL DONE! Results saved to {OUTPUT_FILE}")
