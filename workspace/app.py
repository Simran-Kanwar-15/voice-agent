import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import requests

app = Flask(__name__)
CORS(app)
load_dotenv()

@app.route("/")
def home():
    return "Friday AI Research API is running"

@app.route("/api/research", methods=["POST"])
def research():
    data = request.get_json()
    query = data.get("query", "")
    
    if not query:
        return jsonify({"error": "No query provided"}), 400
    
    api_key = os.getenv("SCRAPINGDOG_API_KEY")
    if not api_key:
        return jsonify({"error": "API key not configured"}), 500
    
    try:
        search_params = {
            "api_key": api_key,
            "query": query,
            "results": 5,
            "country": "us"
        }
        
        search_response = requests.get("https://api.scrapingdog.com/google", params=search_params, timeout=15)
        
        if search_response.status_code != 200:
            return jsonify({"error": f"Search failed with status {search_response.status_code}"}), 500
            
        search_data = search_response.json()
        organic_results = search_data.get("organic_data", search_data.get("organic_results", []))
        
        if not organic_results:
            return jsonify({"result": f"No results found for '{query}'"})
        
        links = [res.get("link") for res in organic_results if res.get("link")]
        
        collected_answers = []
        for url in links[:3]:
            scrape_params = {
                "api_key": api_key,
                "url": url,
                "ai_query": f"Extract information related to: {query}",
                "dynamic": "true"
            }
            try:
                scrape_response = requests.get("https://api.scrapingdog.com/scrape", params=scrape_params, timeout=90)
                if scrape_response.status_code == 200:
                    data = scrape_response.json()
                    answer = data.get("ai_data", data.get("ai_response", ""))
                    if answer and len(answer) > 20:
                        collected_answers.append(answer)
            except:
                continue
        
        final_answer = "\n\n".join(collected_answers[:3]) if collected_answers else "Could not extract information from sources."
        
        return jsonify({
            "query": query,
            "result": final_answer,
            "sources": links[:3]
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def handler(environ, start_response):
    return app(environ, start_response)