import os
from llama_cpp import Llama

# 1) Point to your model file
MODEL_PATH = r"C:\Users\aravi\f1chatbot\models\Phi-3-mini-4k-instruct-q4.gguf"

# 2) Load the model (CPU-only)
llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=2048,                 # context window size
    n_threads=os.cpu_count() or 8,  # use your CPU threads
    verbose=False
)

# 3) Simple chat-style prompt
system = "You are a helpful assistant. Answer briefly and clearly."
user = "Say one fun fact about Formula 1."

prompt = f"<|system|>\n{system}\n</|system|>\n<|user|>\n{user}\n</|user|>\n<|assistant|>"

out = llm(
    prompt,
    max_tokens=200,
    temperature=0.4,
    stop=["</|assistant|>", "<|user|>"]
)

print("\n--- Model output ---\n")
print(out["choices"][0]["text"].strip())
print("\n--------------------\n")
