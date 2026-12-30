import json,asyncio
from pathlib import Path
from fastapi import FastAPI,WebSocket,WebSocketDisconnect,HTTPException
from fastapi.responses import FileResponse
app=FastAPI(title='KarnQuant • Read-only historical replay')
root=Path(__file__).resolve().parents[1]/'reports'
@app.get('/')
def report():return FileResponse(root/'KarnQuantAI.html')
@app.get('/summary')
def summary():return json.loads((root/'summary.json').read_text())
@app.get('/journal')
def journal():return FileResponse(root/'journal.csv',filename='journal.csv')
@app.websocket('/replay/{name}')
async def feed(ws:WebSocket,name:str):
    await ws.accept()
    try:
        data=summary()['history'].get(name,[])
        for event in data:
            if (root/'HALT').exists():break
            await ws.send_json({'mode':'HISTORICAL_REPLAY','event':event})
            await asyncio.sleep(.25)
        await ws.close()
    except WebSocketDisconnect:pass
