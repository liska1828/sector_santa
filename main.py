import random
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI()

MAX_PLAYERS = 4
players: dict[str, dict] = {}
pairs_generated = False


class WishItem(BaseModel):
    title: str = ""
    url: str = ""


class RegisterRequest(BaseModel):
    name: str
    wishlist: list[WishItem] = []


class DrawRequest(BaseModel):
    name: str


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
    global pairs_generated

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

    if len(players) == MAX_PLAYERS and not pairs_generated:
        keys = list(players.keys())
        random.shuffle(keys)
        for i, k in enumerate(keys):
            players[k]["target_key"] = keys[(i + 1) % len(keys)]
        pairs_generated = True

    return {"name": name}


@app.post("/api/draw")
def draw_santa(req: DrawRequest):
    if not pairs_generated:
        raise HTTPException(status_code=400, detail="Ще не всі 4 учасники заповнили вішлісти!")

    key = req.name.strip().lower()
    if key not in players:
        raise HTTPException(status_code=400, detail="Учасника не знайдено.")

    record = players[key]
    if record["claimed"]:
        raise HTTPException(status_code=400, detail=f"Для імені «{record['name']}» вже витягнули підопічного!")

    record["claimed"] = True
    target = players[record["target_key"]]

    return {
        "name": record["name"],
        "target": target["name"],
        "wishlist": target["wishlist"],
    }