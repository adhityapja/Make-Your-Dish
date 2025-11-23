# app.py
import streamlit as st
import requests
import json
from pprint import pprint

BACKEND = "http://127.0.0.1:5000"

st.set_page_config(page_title="CookMate", layout="wide")

def generate_recipe(ingredients, cuisine, diet, servings, time_limit, difficulty, prompt_tweak):
    user_prompt = f"I have these ingredients: {ingredients}. Cuisine: {cuisine}. Diet: {diet}. Servings: {servings}. Max time: {time_limit} minutes. Difficulty: {difficulty}."
    if prompt_tweak:
        user_prompt += " Note: " + prompt_tweak
    # sending both system + user messages is handled backend
    system = """You are CookMate, output valid JSON as specified:
{
"title":"", "servings":int, "time_minutes":int,
"ingredients":[{"name":"","quantity":"","unit":""},...],
"steps":["..."], "tips":["..."], "nutrition_note":""
}
Return only JSON."""
    r = requests.post(f"{BACKEND}/generate", json={
        "prompt": user_prompt,
        "system": system,
        "temperature": 0.2,
        "max_tokens": 800
    }, timeout=60)
    return r.json()

st.title("CookMate — Local Recipe Assistant")

mode = st.sidebar.selectbox("Mode", ["Generate", "Saved", "Settings"])

if mode == "Generate":
    st.subheader("Generate a Recipe")
    ingredients = st.text_area("Ingredients (comma separated)", value="eggs, tomato, onion, bread")
    cuisine = st.text_input("Cuisine (optional)", value="Indian")
    diet = st.selectbox("Diet", ["Any", "Vegetarian", "Vegan", "Keto", "Gluten-Free"])
    servings = st.number_input("Servings", min_value=1, max_value=12, value=2)
    time_limit = st.number_input("Max time (minutes)", min_value=5, max_value=240, value=30)
    difficulty = st.selectbox("Difficulty", ["Any", "Easy", "Medium", "Hard"])
    prompt_tweak = st.text_input("Prompt tweak (optional)")
    if st.button("Generate"):
        with st.spinner("Generating..."):
            out = generate_recipe(ingredients, cuisine, diet, servings, time_limit, difficulty, prompt_tweak)
            st.write("**Raw LM output**")
            st.code(json.dumps(out, indent=2)[:1000])
            # Try to extract content if LM Studio format
            content = None
            if isinstance(out, dict) and out.get("choices"):
                # LM Studio style
                try:
                    content = out["choices"][0]["message"]["content"]
                except:
                    content = None
            elif isinstance(out, dict) and out.get("text"):
                content = out.get("text")
            elif isinstance(out, str):
                content = out
            if content:
                st.write("**Parsed content**")
                st.code(content[:2000])
                try:
                    recipe_json = json.loads(content)
                    st.header(recipe_json.get("title", "Untitled"))
                    st.write(f"Servings: {recipe_json.get('servings')}, Time: {recipe_json.get('time_minutes')} min")
                    st.subheader("Ingredients")
                    for ing in recipe_json.get("ingredients", []):
                        st.write(f"- {ing.get('quantity')} {ing.get('unit')} {ing.get('name')}")
                    st.subheader("Steps")
                    for i, s in enumerate(recipe_json.get("steps", []), 1):
                        st.write(f"{i}. {s}")
                    if st.button("Save to DB"):
                        resp = requests.post(f"{BACKEND}/save", json={
                            "title": recipe_json.get("title"),
                            "recipe": recipe_json,
                            "tags": [cuisine, diet]
                        })
                        st.write(resp.json())
                except Exception as e:
                    st.error("Failed to parse recipe JSON: " + str(e))
            else:
                st.error("No usable content returned from LM.")
elif mode == "Saved":
    st.subheader("Saved Recipes")
    r = requests.get(f"{BACKEND}/list")
    if r.status_code == 200:
        items = r.json()
        for it in items:
            st.card = st.expander(it["title"])
            with st.expander(it["title"]):
                st.json(it["data"])
                if st.button(f"Delete {it['id']}"):
                    st.write("Delete endpoint not implemented in demo")
    else:
        st.error("Failed to fetch saved recipes")

elif mode == "Settings":
    st.subheader("Settings")
    st.write("Backend:", BACKEND)
    st.write("Model: Meta-Llama-3.1-8B-Instruct (Q4_K_M)")
    st.write("Use LM Studio local server or set USE_LLAMA_CPP to use llama_cpp.")
