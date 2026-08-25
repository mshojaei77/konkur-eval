import os
import pandas as pd
from datasets import Dataset
from huggingface_hub import login

# Authenticate with Hugging Face
login(token=os.environ["HF_TOKEN"])

# Load the cleaned CSV file into a DataFrame
df_cleaned = pd.read_csv('cleaned_llm_persian_eval.csv')

# Convert the DataFrame to a Hugging Face Dataset
dataset = Dataset.from_pandas(df_cleaned)

# Push the dataset to Hugging Face Hub
dataset.push_to_hub("mshojaei77/multiple-choice-persian-eval", split="validation")

print("Dataset has been successfully pushed to Hugging Face Hub.")