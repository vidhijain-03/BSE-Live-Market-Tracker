from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from scraper import scrape_top_gainers
import asyncio


app = FastAPI(title="BSE Live Market Tracker")

templates = Jinja2Templates(directory="templates")

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


@app.get("/api/gainers")
def get_gainers():

    data = asyncio.run(scrape_top_gainers())

    return {
        "total": len(data),
        "data": data
    }


@app.get("/health")
def health_check():
    return {"status": "Running"}