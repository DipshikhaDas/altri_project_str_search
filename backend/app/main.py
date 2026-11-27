from fastapi import FastAPI

from app.routers import clients, feedback, markets

app = FastAPI(title="STR Search")
app.include_router(clients.router)
app.include_router(feedback.router)
app.include_router(markets.router)
