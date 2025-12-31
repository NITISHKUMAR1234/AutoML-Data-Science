from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pymongo import MongoClient
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
import os

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("MONGO_DB")
COLLECTION = os.getenv("MONGO_COLLECTION")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

app = FastAPI()
templates = Jinja2Templates(directory="templates")


def load_df(limit=5000):
    data = list(db[COLLECTION].find({}, {"_id": 0}).limit(limit))
    if not data:
        return pd.DataFrame()
    return pd.DataFrame(data)


def auto_charts(df: pd.DataFrame):
    charts = []

    # numeric vs date → line chart
    dates = [c for c in df.columns if "date" in c.lower()]
    nums = list(df.select_dtypes(include="number").columns)

    if dates and nums:
        fig = px.line(df.sort_values(dates[0]), x=dates[0], y=nums[0],
                      title=f"{nums[0]} over time")
        charts.append(fig.to_html(full_html=False))

    # numeric vs category → bar chart
    cats = list(df.select_dtypes(include="object").columns)

    if cats and nums:
        fig = px.bar(df, x=cats[0], y=nums[0],
                     title=f"{nums[0]} by {cats[0]}", barmode="group")
        charts.append(fig.to_html(full_html=False))

    # distribution histogram
    if nums:
        fig = px.histogram(df, x=nums[0], nbins=25,
                           title=f"Distribution of {nums[0]}")
        charts.append(fig.to_html(full_html=False))

    return charts


def auto_insights(df: pd.DataFrame):
    insights = []

    if not df.empty:
        insights.append(f"Dataset has {len(df)} rows and {len(df.columns)} columns.")

        # numeric insight
        numeric_cols = df.select_dtypes(include="number").columns
        if len(numeric_cols):
            col = numeric_cols[0]
            insights.append(
                f"Average {col}: {round(df[col].mean(), 2)} "
                f"(min {df[col].min()}, max {df[col].max()})."
            )

        # categorical insight
        cat_cols = df.select_dtypes(include="object").columns
        if len(cat_cols):
            col = cat_cols[0]
            vc = df[col].value_counts(dropna=True)
            if len(vc):
                top = vc.idxmax()          # 👈 FIX
                count = vc.max()
                insights.append(f"Most common {col}: {top} ({count} records).")

    return insights


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    df = load_df()

    if df.empty:
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "charts": [], "insights": ["No data found."]}
        )

    charts = auto_charts(df)
    insights = auto_insights(df)

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "charts": charts, "insights": insights}
    )
