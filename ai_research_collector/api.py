import sys
import io

# Bulletproof UTF-8 encoding configuration for Windows standard streams
if sys.platform.startswith('win'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import os
import threading
import json
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Point to the workspace for Friday's logic
workspace_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "workspace"))
execution_path = os.path.join(workspace_path, "execution")
sys.path.insert(0, workspace_path)
sys.path.insert(0, execution_path)

# Import Friday's coordinator module
import coordinator

# Import the existing collector modules
import main
import config
import utils

app = FastAPI(title="A.R.C. Intelligence Bridge")

# Enable CORS so the HTML file can talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state to track mission
mission_status = {
    "is_running": False,
    "last_query": "",
    "start_time": 0,
    "current_step": "IDLE",
    "progress": 0,
    "error": None
}

class MissionRequest(BaseModel):
    query: str

class VoiceCommand(BaseModel):
    command: str

@app.post("/voice-command")
async def voice_command(request: VoiceCommand):
    print(f"[HUD Voice Command]: {request.command}")
    
    try:
        # Run classification synchronously (incredibly fast thanks to keyword routing)
        result = coordinator.parse_and_route(request.command)
        
        if isinstance(result, tuple) and len(result) == 3:
            continue_bool, intent, data = result
        else:
            continue_bool, intent, data = True, "chat", "Processed"
            
        print(f"[Friday] Command processed. Intent: {intent} | Data: {data}")
        
        return {
            "status": "success",
            "intent": intent,
            "query": data if intent == "research" else "",
            "response": data if intent == "chat" else f"Executed {intent}"
        }
    except Exception as e:
        error_msg = str(e)
        print(f"Voice Logic Error: {error_msg}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "intent": "error",
            "error": error_msg
        }

def run_mission_thread(query: str):
    global mission_status
    try:
        mission_status["is_running"] = True
        mission_status["last_query"] = query
        mission_status["start_time"] = time.time()
        mission_status["current_step"] = "SEARCHING"
        mission_status["error"] = None
        
        # Execute the pipeline (this is the function from main.py)
        # We modified it slightly to update our global status
        main.run_pipeline(query)
        
        mission_status["current_step"] = "COMPLETE"
    except Exception as e:
        mission_status["error"] = str(e)
        mission_status["current_step"] = "ERROR"
    finally:
        mission_status["is_running"] = False

@app.post("/start-mission")
async def start_mission(request: MissionRequest):
    if mission_status["is_running"]:
        raise HTTPException(status_code=400, detail="A mission is already in progress.")
    
    # Run in a background thread to keep the API responsive
    thread = threading.Thread(target=run_mission_thread, args=(request.query,))
    thread.start()
    return {"status": "started", "query": request.query}

@app.get("/status")
async def get_status():
    # Read raw_data.json if it exists to get current discovery counts
    raw_data_path = os.path.join(config.OUTPUT_FOLDER, "raw_data.json")
    results_count = 0
    if os.path.exists(raw_data_path):
        try:
            with open(raw_data_path, "r", encoding='utf-8') as f:
                data = json.load(f)
                results_count = len(data)
        except:
            pass

    return {
        **mission_status,
        "results_count": results_count,
        "elapsed": time.time() - mission_status["start_time"] if mission_status["is_running"] else 0
    }

@app.get("/logs")
async def get_logs():
    log_path = config.LOG_FILE
    if not os.path.exists(log_path):
        return {"logs": []}
    
    try:
        with open(log_path, "r", encoding='utf-8') as f:
            # Return last 20 lines
            lines = f.readlines()
            return {"logs": [line.strip() for line in lines[-20:]]}
    except:
        return {"logs": ["Error reading logs"]}

from fastapi.responses import FileResponse

@app.get("/data")
async def get_data():
    raw_data_path = os.path.join(config.OUTPUT_FOLDER, "raw_data.json")
    if not os.path.exists(raw_data_path):
        return {"records": []}
    
    try:
        with open(raw_data_path, "r", encoding='utf-8') as f:
            return {"records": json.load(f)}
    except:
        return {"records": []}

@app.get("/download")
async def download_report():
    output_folder = config.OUTPUT_FOLDER
    if not os.path.exists(output_folder):
        raise HTTPException(status_code=404, detail="No reports generated yet.")
        
    files = [f for f in os.listdir(output_folder) if f.endswith('.xlsx')]
    if not files:
        raise HTTPException(status_code=404, detail="No Excel reports found.")
        
    # Sort files by modified time to get the absolute newest report
    files.sort(key=lambda x: os.path.getmtime(os.path.join(output_folder, x)), reverse=True)
    latest_file = os.path.join(output_folder, files[0])
    
    return FileResponse(
        latest_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=os.path.basename(latest_file)
    )

if __name__ == "__main__":
    # Ensure output folder exists
    utils.create_output_folder()
    uvicorn.run(app, host="0.0.0.0", port=8000)
