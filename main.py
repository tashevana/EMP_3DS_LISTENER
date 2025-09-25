from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uuid
import os

app = FastAPI()

# In-memory store for endpoints and latest posted data
endpoints = {}

@app.post("/create_endpoint")
async def create_endpoint(request: Request):
    """
    Create a new unique notification endpoint.
    Returns endpoint_id and full notification URL.
    """
    endpoint_id = str(uuid.uuid4())
    notification_url = f"/notify/{endpoint_id}"

    # Initialize storage for posted data
    endpoints[endpoint_id] = {"data": None}

    # Use request headers to build external URL if behind a proxy (Render)
    scheme = request.headers.get("x-forwarded-proto", "https")
    host = request.headers.get("host", request.url.hostname)
    full_url = f"{scheme}://{host}{notification_url}"

    return JSONResponse(content={
        "endpoint_id": endpoint_id,
        "notification_url": full_url
    })


@app.post("/notify/{endpoint_id}")
async def receive_notification(endpoint_id: str, request: Request):
    """
    Receive a notification (e.g., CRes POST) for a given endpoint_id.
    Stores the latest posted data. Returns 200 OK with empty body.
    """
    if endpoint_id not in endpoints:
        return JSONResponse(status_code=404, content={"error": "Invalid endpoint_id"})

    data = None

    # Try JSON first
    try:
        data = await request.json()
    except Exception:
        pass

    # If JSON failed, try form data
    if not data:
        try:
            form = await request.form()
            data = dict(form)
        except Exception:
            pass

    # If still nothing, fallback to raw text
    if not data:
        raw_body = await request.body()
        data = {"raw": raw_body.decode("utf-8")}

    # Store latest data
    endpoints[endpoint_id]["data"] = data

    return JSONResponse(status_code=200, content={})

@app.get("/fetch/{endpoint_id}")
async def fetch_data(endpoint_id: str):
    """
    Fetch the latest data posted to the given endpoint_id.
    """
    if endpoint_id not in endpoints:
        return JSONResponse(status_code=404, content={"error": "Invalid endpoint_id"})

    return JSONResponse(content=endpoints[endpoint_id])


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
