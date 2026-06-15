import os
import json
from dotenv import load_dotenv
from openai import OpenAI

# Load the local environment configuration
load_dotenv()

# =====================================================================
# 🛠️ CONFIGURATION SWITCH (Protects your code structure from drift)
# =====================================================================
USE_LOCAL_GPU = False  # Set to True tomorrow during your 2-6 PM GPU slot

if USE_LOCAL_GPU:
    # Tomorrow's hardware endpoint targeting your local vLLM cluster
    print("📡 Routing to Local Hardware Infrastructure...")
    client = OpenAI(
        base_url="http://localhost:8000/v1", 
        api_key="local-vllm-token"
    )
    MODEL_NAME = "Meta-Llama-3-8B-Instruct"  # Path to local weights tomorrow
else:
    # Today's staging endpoint using Google's free developer channel
    print("☁️ Routing to CPU Staging Cloud via OpenAI-Compatible Wrapper...")
    client = OpenAI(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        api_key=os.environ.get("GEMINI_API_KEY")
    )
    MODEL_NAME = "gemini-2.5-flash"  # Updated to active, current flash model

# =====================================================================
# 📝 SYSTEM PROMPTS & STRUCTURAL GUARDRAILS
# =====================================================================
MANAGER_SYSTEM_PROMPT = """
You are the Orchestrator for an industrial MSME operation engine. 
Your job is to take raw, chaotic storefront inputs and break them down into a strict, sequential list of discrete execution tasks.
You must return your response ONLY as a valid JSON array of strings. Do not include markdown blocks (like ```json) or conversational text.
Example Input: "Customer came in complaining of a transmission lag, scan TCU adaptation maps and check stock for replacement kits."
Example Output: ["DIAGNOSE_TRANSMISSION_LAG", "READ_TCU_MAPS", "CHECK_INVENTORY_STOCK"]
"""

WORKER_SYSTEM_PROMPT = """
You are a specialized Context-Isolated Worker Agent. 
Your focus is locked strictly onto executing the single task provided to you, ignoring all other operational noise.
You must analyze the specific task and output a deterministic data structure in JSON format mapping out next steps, tools needed, and verification points.
Task to execute: {task}
Context data: {context}
Return ONLY valid JSON. No conversational wrappers.
"""

# =====================================================================
# 🔄 MULTI-AGENT PIPELINE EXECUTION
# =====================================================================
def run_operational_pipeline(raw_storefront_input):
    print("\n[Step 1] Invoking Manager Agent for Decomposition...")
    
    manager_response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": MANAGER_SYSTEM_PROMPT},
            {"role": "user", "content": raw_storefront_input}
        ],
        temperature=0.1
    )
    
    manager_output = manager_response.choices[0].message.content
    
    try:
        # Clean markdown wraps if the model accidentally throws them in
        clean_output = manager_output.replace("```json", "").replace("```", "").strip()
        tasks = json.loads(clean_output)
        print(f"✅ Decomposition Successful. Tasks generated: {tasks}")
    except Exception as e:
        print(f"❌ Manager format broke validation. Raw output: {manager_output}")
        return None

    # Step 2: Context Isolation Loop
    final_process_payload = {}
    for idx, task in enumerate(tasks, start=1):
        print(f"\n[Step 2.{idx}] Cloning Worker Footprint for Task: [{task}]...")
        
        worker_response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": WORKER_SYSTEM_PROMPT.format(task=task, context=raw_storefront_input)},
                {"role": "user", "content": f"Execute processing parameters for task: {task}."}
            ],
            temperature=0.1
        )
        
        worker_output = worker_response.choices[0].message.content
        
        try:
            clean_worker_output = worker_output.replace("```json", "").replace("```", "").strip()
            final_process_payload[task] = json.loads(clean_worker_output)
            print(f"✅ Worker tracking completed for task [{task}]")
        except Exception as e:
            final_process_payload[task] = {"error": "JSON validation failed", "raw": worker_output}
            print(f"⚠️ Formatting anomaly detected on task [{task}]")
            
    return final_process_payload

# =====================================================================
# 🧪 LIVE TEST TRIGGER
# =====================================================================
if __name__ == "__main__":
    test_input = "Job Card #8821: Customer reports harsh shifting anomalies and gear slippage on a Volvo XC90 at 372,000 km. Scan TCU diagnostic trouble codes, cross-verify current hydraulic line pressures against default factory parameters, and check parts log for valve body gasket availability."
    
    print(f"📥 Incoming Storefront Signal: {test_input}")
    output_result = run_operational_pipeline(test_input)
    
    print("\n================= FINAL AGGREGATION STRUCT =================")
    print(json.dumps(output_result, indent=4))