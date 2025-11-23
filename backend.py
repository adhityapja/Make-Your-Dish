# backend.py
import os
import json
from flask import Flask, request, jsonify
from models import SessionLocal, init_db, Recipe
import requests
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
init_db()
session = SessionLocal()

LMSTUDIO_API = os.getenv("LMSTUDIO_API", "http://127.0.0.1:1234/v1/chat/completions")
# set to LM Studio local server address
USE_LLAMA_CPP = os.getenv("USE_LLAMA_CPP", "0") == "1"

if USE_LLAMA_CPP:
    from llama_cpp import Llama
    MODEL_PATH = os.getenv("LLAMA_MODEL_PATH", "llama-3.1-8b-instruct-q4_k_m.gguf")
    llm = Llama(model_path=MODEL_PATH)

def call_lm_via_lmstudio(prompt, system=None, temperature=0.2, max_tokens=800):
    payload = {
        "model": "local-llama",  # LM Studio accepts model field, but many accept any name
        "messages": [],
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    if system:
        payload["messages"].append({"role": "system", "content": system})
    payload["messages"].append({"role": "user", "content": prompt})
    try:
        r = requests.post(LMSTUDIO_API, json=payload, timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def call_llama_cpp(prompt, temperature=0.2, max_tokens=800):
    # returns text only
    res = llm.create(prompt=prompt, max_tokens=max_tokens, temperature=temperature)
    return {"text": res.get("choices", [{}])[0].get("text", res.get("text", ""))}

@app.route("/generate", methods=["POST"])
def generate():
    payload = request.json or {}
    user_prompt = payload.get("prompt")
    system_prompt = payload.get("system")
    temperature = float(payload.get("temperature", 0.2))
    max_tokens = int(payload.get("max_tokens", 800))

    if USE_LLAMA_CPP:
        out = call_llama_cpp(user_prompt, temperature=temperature, max_tokens=max_tokens)
        return jsonify(out)
    else:
        out = call_lm_via_lmstudio(user_prompt, system=system_prompt, temperature=temperature, max_tokens=max_tokens)
        return jsonify(out)

@app.route("/save", methods=["POST"])
def save_recipe():
    body = request.json
    title = body.get("title") or "Untitled"
    recipe_json = body.get("recipe")
    tags = ",".join(body.get("tags", []))
    if not recipe_json:
        return jsonify({"error": "No recipe provided"}), 400

    rec = Recipe(title=title, json_data=json.dumps(recipe_json), tags=tags)
    session.add(rec)
    session.commit()
    return jsonify({"status": "ok", "id": rec.id})

@app.route("/list", methods=["GET"])
def list_recipes():
    items = session.query(Recipe).order_by(Recipe.created_at.desc()).all()
    return jsonify([r.as_dict() for r in items])

@app.route("/get/<int:rid>", methods=["GET"])
def get_recipe(rid):
    r = session.query(Recipe).filter(Recipe.id == rid).first()
    if not r:
        return jsonify({"error": "not found"}), 404
    return jsonify(r.as_dict())

@app.route("/scale", methods=["POST"])
def scale_recipe():
    body = request.json or {}
    recipe_json = body.get("recipe")
    to_servings = int(body.get("to_servings", 1))
    if not recipe_json:
        return jsonify({"error": "no recipe"}), 400

    system = """
    You are a precise unit-scaling assistant. Return the full recipe JSON with adjusted quantities for servings = {to_servings}.
    """.format(to_servings=to_servings)
    prompt = f"Scale this recipe JSON to {to_servings} servings:\n\n{json.dumps(recipe_json)}\n\nReturn only valid JSON."
    if USE_LLAMA_CPP:
        res = call_llama_cpp(prompt, max_tokens=400)
        return jsonify(res)
    else:
        res = call_lm_via_lmstudio(prompt, system=system, max_tokens=400)
        return jsonify(res)

if __name__ == "__main__":
    app.run(port=5000, debug=True)
