from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import database
from app.routers import auth, flights, tickets, admin

app = FastAPI(title="Air Astana OCC & Ticketing API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    database.init_db()


app.include_router(auth.router)
app.include_router(flights.router)
app.include_router(tickets.router)
app.include_router(admin.router)