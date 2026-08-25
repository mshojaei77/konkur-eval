# Google Colab Evaluation Script for Persian Evaluation Dataset
# Based on run_eval.py but adapted for Colab environment with transformers

import os
import time
import csv
import re
import json
import platform
from typing import Optional
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from google.colab import files
import pandas as pd

# Configuration
MODEL_NAME = "Qwen/Qwen3-4B-Thinking-2507"
MODEL_SIZE = "4b"
LICENSE = "apache-2.0"
PROVIDER = "colab-transformers"

CONFIG = {
    "model": MODEL_NAME,
    "temperature": 0.7,
    "max_new_tokens": 10,  # We only need a single letter response
    "top_p": 0.95,
    "dataset": "parsi-eval-1.csv",
    "output": "results/parsi-eval-1.json"
}

def get_gpu_info():
    """Get GPU information for Colab environment"""
    try:
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            allocated_memory = torch.cuda.memory_allocated(0) / 1024**3
            return f"{gpu_name} ({gpu_memory:.1f}GB total, {allocated_memory:.1f}GB allocated)"
        return "No GPU"
    except Exception:
        return "Unknown"

def cleanup_memory():
    """Clean up GPU memory"""
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        print("GPU memory cleared")

def load_model_and_tokenizer():
    """Load the Qwen model and tokenizer"""
    print(f"Loading model: {MODEL_NAME}")
    print("This may take a few minutes on first run...")
    
    # Check if CUDA is available
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    
    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
    
    # Load model with proper device mapping
    if device == "cuda":
        try:
            # Try to load with device_map="auto" for GPU to handle memory efficiently
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_NAME,
                torch_dtype=torch.float16,
                device_map="auto",
                trust_remote_code=True,
                low_cpu_mem_usage=True
            )
            print("Model loaded with automatic device mapping")
        except Exception as e:
            print(f"Automatic device mapping failed: {e}")
            print("Falling back to manual CUDA loading...")
            # Fallback to manual loading
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_NAME,
                torch_dtype=torch.float16,
                trust_remote_code=True,
                low_cpu_mem_usage=True
            )
            model = model.cuda()
        # Don't call .cuda() when using device_map="auto"
    else:
        # For CPU, load normally
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_NAME,
            torch_dtype=torch.float32,
            trust_remote_code=True
        )
    
    print("Model loaded successfully!")
    return model, tokenizer

def extract_choice_letter(text: Optional[str]) -> str:
    """Extract the first standalone choice letter A-D.
    
    Accepts matches even when surrounded by non-letter characters such as
    asterisks, parentheses, punctuation, or whitespace (e.g., "**C)**", "(A)", "B.").
    Ensures the extracted letter is not part of a longer ASCII word (e.g., avoids the 'A' in "RSA").
    
    Args:
        text: The model response text to parse.
        
    Returns:
        A single uppercase letter among {A, B, C, D} if found; otherwise "Unknown".
    """
    if text is None:
        return "Unknown"
    
    match = re.search(r"(?<![A-Za-z])[ABCD](?![A-Za-z])", text, flags=re.IGNORECASE)
    if match:
        return match.group(0).upper()
    return "Unknown"

def get_model_response(model, tokenizer, messages, device):
    """Get response from the Qwen model using transformers"""
    # Format messages for Qwen model
    if len(messages) == 2:  # system + user
        prompt = f"<|im_start|>system\n{messages[0]['content']}<|im_end|>\n<|im_start|>user\n{messages[1]['content']}<|im_end|>\n<|im_start|>assistant\n"
    else:
        prompt = f"<|im_start|>user\n{messages[0]['content']}<|im_end|>\n<|im_start|>assistant\n"
    
    # Tokenize input
    inputs = tokenizer(prompt, return_tensors="pt")
    
    # Move inputs to the same device as the model
    if device == "cuda" and hasattr(model, 'device'):
        # If model has a specific device attribute, use it
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
    elif device == "cuda":
        # Fallback to CUDA
        inputs = {k: v.cuda() for k, v in inputs.items()}
    
    # Generate response
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=CONFIG["max_new_tokens"],
            temperature=CONFIG["temperature"],
            top_p=CONFIG["top_p"],
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id
        )
    
    # Decode response
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # Extract only the assistant's response
    if "<|im_start|>assistant\n" in response:
        response = response.split("<|im_start|>assistant\n")[-1]
    
    return response.strip()

def upload_dataset():
    """Upload the CSV dataset file to Colab"""
    print("Please upload the parsi-eval-1.csv file:")
    uploaded = files.upload()
    
    if not uploaded:
        print("No file uploaded. Please try again.")
        return None
    
    # Get the first uploaded file
    filename = list(uploaded.keys())[0]
    print(f"Uploaded file: {filename}")
    
    # Read the CSV file
    try:
        df = pd.read_csv(filename)
        print(f"Dataset loaded successfully with {len(df)} questions")
        print(f"Columns: {list(df.columns)}")
        return df
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return None

def evaluate_model():
    """Main evaluation function"""
    print("=== Persian Evaluation with Qwen Model ===")
    print(f"Model: {MODEL_NAME}")
    print(f"Provider: {PROVIDER}")
    
    # Upload and load dataset
    df = upload_dataset()
    if df is None:
        print("Failed to load dataset. Exiting.")
        return
    
    # Load model and tokenizer
    model, tokenizer = load_model_and_tokenizer()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    # Extract questions and answers
    questions = df['question'].tolist()
    correct_answers = df['answer'].tolist()
    
    correct_count = 0
    total = len(questions)
    total_latency = 0
    skipped_count = 0
    evaluated_count = 0
    
    print(f"\nRunning evaluation on {total} questions...")
    print("=" * 50)
    
    results = []
    
    for i, (question, correct) in enumerate(zip(questions, correct_answers)):
        print(f"\nQuestion {i+1}/{total}")
        print(f"Question: {question[:100]}...")
        
        messages = [
            {'role': 'system', 'content': 'شما یک دانشجو هستید که به سوالات چند گزینه‌ای پاسخ می‌دهد. شما باید فقط و فقط با یک حرف انگلیسی (A یا B یا C یا D) پاسخ دهید. هیچ توضیح اضافی یا متن دیگری قابل قبول نیست. فقط یک حرف.'},
            {'role': 'user', 'content': question}
        ]
        
        start_time = time.time()
        
        try:
            model_response = get_model_response(model, tokenizer, messages, device)
            end_time = time.time()
            latency = end_time - start_time
            total_latency += latency
            
            # Extract choice letter
            model_answer = extract_choice_letter(model_response)
            
            # Handle unparseable answers
            if model_answer == "Unknown":
                print(f"Raw response: {model_response}")
                print("Could not parse answer. Skipping...")
                skipped_count += 1
                continue
            
            is_correct = model_answer == correct
            if is_correct:
                correct_count += 1
            
            evaluated_count += 1
            
            print(f"Model answer: {model_answer}")
            print(f"Correct answer: {correct}")
            print(f"Result: {'✓' if is_correct else '✗'}")
            print(f"Latency: {latency:.2f}s")
            
            # Store result
            results.append({
                "question_id": i + 1,
                "question": question,
                "model_answer": model_answer,
                "correct_answer": correct,
                "is_correct": is_correct,
                "latency": latency,
                "raw_response": model_response
            })
            
        except Exception as e:
            end_time = time.time()
            latency = end_time - start_time
            total_latency += latency
            print(f"Error: {e}")
            print(f"Latency: {latency:.2f}s")
            skipped_count += 1
            continue
        
        # Progress update every 10 questions
        if (i + 1) % 10 == 0:
            current_accuracy = (correct_count / evaluated_count) * 100 if evaluated_count > 0 else 0
            print(f"\n--- Progress: {i+1}/{total} ---")
            print(f"Current accuracy: {current_accuracy:.2f}%")
            # Clean up memory periodically
            cleanup_memory()
    
    # Final results
    print("\n" + "=" * 50)
    print("EVALUATION COMPLETE")
    print("=" * 50)
    
    accuracy = (correct_count / evaluated_count) * 100 if evaluated_count > 0 else 0
    avg_latency = total_latency / evaluated_count if evaluated_count > 0 else 0
    
    print(f"Final Accuracy: {accuracy:.2f}% ({correct_count}/{evaluated_count})")
    print(f"Average Latency: {avg_latency:.2f}s")
    print(f"Total Latency: {total_latency:.2f}s")
    print(f"Evaluated Questions: {evaluated_count}")
    print(f"Skipped Questions: {skipped_count}")
    
    # GPU info
    gpu_info = get_gpu_info()
    print(f"GPU: {gpu_info}")
    
    # Final memory cleanup
    cleanup_memory()
    
    # Save results
    final_result = {
        "model": MODEL_NAME,
        "model_size": MODEL_SIZE,
        "license": LICENSE,
        "provider": PROVIDER,
        "accuracy": f"{accuracy:.2f}%",
        "total_questions": evaluated_count,
        "skipped_questions": skipped_count,
        "correct_answers": correct_count,
        "avg_latency": f"{avg_latency:.2f}s",
        "total_latency": f"{total_latency:.2f}s",
        "system": {
            "os": platform.system(),
            "gpu": gpu_info
        },
        "detailed_results": results
    }
    
    # Save to JSON file
    output_filename = "parsi-eval-1-results.json"
    with open(output_filename, 'w', encoding='utf-8') as f:
        json.dump(final_result, f, ensure_ascii=False, indent=4)
    
    print(f"\nResults saved to: {output_filename}")
    
    # Download results file
    print("\nDownloading results file...")
    files.download(output_filename)
    
    return final_result

def main():
    """Main function to run the evaluation"""
    try:
        result = evaluate_model()
        print("\nEvaluation completed successfully!")
        return result
    except KeyboardInterrupt:
        print("\nEvaluation interrupted by user.")
        return None
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        return None

if __name__ == "__main__":
    # Run the evaluation
    main()