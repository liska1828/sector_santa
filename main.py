import random
import urllib.request
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI()

FIREBASE_URL = "https://secret-santa-964ac-default-rtdb.europe-west1.firebasedatabase.app"

MAX_PLAYERS = 4


class WishItem(BaseModel):
    title: str = ""
    url: str = ""


class RegisterRequest(BaseModel):
    name: str
    wishlist: list[WishItem] = []


class DrawRequest(BaseModel):
    name: str


def load_state() -> dict:
    try:
        req = urllib.request.urlopen(f"{FIREBASE_URL}/santa_state.json", timeout=5)
        data = json.loads(req.read().decode("utf-8"))
        if not data:
            return {"players": {}, "pairs_generated": False}
        if "players" not in data:
            data["players"] = {}
        return data
    except Exception:
        return {"players": {}, "pairs_generated": False}


def save_state(state: dict):
    body = json.dumps(state).encode("utf-8")
    req = urllib.request.Request(
        f"{FIREBASE_URL}/santa_state.json",
        data=body,
        headers={"Content-Type": "application/json"},
        method="PUT",
    )
    urllib.request.urlopen(req, timeout=5)


def normalize_url(url: str) -> str:
    trimmed = url.strip()
    if not trimmed:
        return ""
    if not trimmed.lower().startswith(("http://", "https://")):
        return "https://" + trimmed
    return trimmed


@app.get("/", response_class=HTMLResponse)
def index():
    html_path = Path("wwwroot/index.html")
    return html_path.read_text(encoding="utf-8")


@app.get("/api/status")
def get_status():
    state = load_state()
    players = state.get("players", {})
    ordered = sorted(players.values(), key=lambda p: p["order"])
    player_list = [{"name": p["name"], "claimed": p["claimed"]} for p in ordered]
    return {
        "maxPlayers": MAX_PLAYERS,
        "registeredCount": len(player_list),
        "allReady": len(player_list) >= MAX_PLAYERS,
        "players": player_list,
    }


@app.post("/api/register")
def register_player(req: RegisterRequest):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Впиши своє ім'я!")

    valid_items = []
    for w in req.wishlist:
        if w.title.strip() or w.url.strip():
            valid_items.append({
                "title": w.title.strip() if w.title.strip() else "Подарунок за посиланням",
                "url": normalize_url(w.url),
            })
        if len(valid_items) == 10:
            break

    if not valid_items:
        raise HTTPException(status_code=400, detail="Заповни хоча б одну комірку бажань!")

    state = load_state()
    players = state.get("players", {})
    key = name.lower()

    if len(players) >= MAX_PLAYERS:
        raise HTTPException(status_code=400, detail="Усі 4 місця вже зайняті!")

    if key in players:
        raise HTTPException(status_code=400, detail=f"Ім'я «{name}» вже зайняте! Додай прізвище або нік.")

    players[key] = {
        "name": name,
        "wishlist": valid_items,
        "order": len(players),
        "target_key": None,
        "claimed": False,
    }

    if len(players) == MAX_PLAYERS and not state.get("pairs_generated"):
        keys = list(players.keys())
        random.shuffle(keys)
        for i, k in enumerate(keys):
            players[k]["target_key"] = keys[(i + 1) % len(keys)]
        state["pairs_generated"] = True

    state["players"] = players
    save_state(state)
    return {"name": name}


@app.post("/api/draw")
def draw_santa(req: DrawRequest):
    state = load_state()
    if not state.get("pairs_generated"):
        raise HTTPException(status_code=400, detail="Ще не всі 4 учасники заповнили вішлісти!")

    players = state.get("players", {})
    key = req.name.strip().lower()
    if key not in players:
        raise HTTPException(status_code=400, detail="Учасника не знайдено.")

    record = players[key]
    if record["claimed"]:
        raise HTTPException(status_code=400, detail=f"Для імені «{record['name']}» вже витягнули підопічного!")

    record["claimed"] = True
    save_state(state)

    target = players[record["target_key"]]
    return {
        "name": record["name"],
        "target": target["name"],
        "wishlist": target["wishlist"],
    }