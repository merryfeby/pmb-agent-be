
from fastapi import Query
from sqlalchemy import func as sqlfunc, extract
from app.db.models import TokenUsageLog
from datetime import datetime
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.db.session import SessionLocal, get_db

router = APIRouter(prefix="/api/admin/cost-analytics", tags=["Cost Analytics"])

PRICING_PER_MILLION = {
  "gemini-3.5-flash": { "input": 1.50, "output": 9.00 },
  "gemini-embedding-2": { "input": 0.20, "output": 0.00 }
}

USD_TO_IDR = 18080  


@router.get("/token-usage/monthly")
async def get_monthly_token_report(
  year: int = Query(..., description="Tahun, contoh: 2026"),
  month: int = Query(..., ge=1, le=12, description="Bulan, 1-12"),
  db: Session = Depends(get_db),
):
  rows = (
    db.query(
      TokenUsageLog.agent_name,
      TokenUsageLog.model_name,
      sqlfunc.sum(TokenUsageLog.prompt_tokens).label("total_prompt_tokens"),
      sqlfunc.sum(TokenUsageLog.candidates_tokens).label("total_candidates_tokens"),
      sqlfunc.sum(TokenUsageLog.total_tokens).label("total_tokens"),
      sqlfunc.count(TokenUsageLog.id).label("request_count"),
    )
    .filter(
      extract("year", TokenUsageLog.created_at) == year,
      extract("month", TokenUsageLog.created_at) == month,
    )
    .group_by(TokenUsageLog.agent_name, TokenUsageLog.model_name)
    .all()
  )

  breakdown = []
  total_cost_usd = 0.0
  grand_total_prompt = 0
  grand_total_candidates = 0
  grand_total_tokens = 0
  grand_total_requests = 0

  for row in rows:
    pricing = PRICING_PER_MILLION.get(row.model_name, {"input": 0, "output": 0})
    cost_input = (row.total_prompt_tokens / 1_000_000) * pricing["input"]
    cost_output = (row.total_candidates_tokens / 1_000_000) * pricing["output"]
    cost_total = cost_input + cost_output
    total_cost_usd += cost_total

    grand_total_prompt += row.total_prompt_tokens
    grand_total_candidates += row.total_candidates_tokens
    grand_total_tokens += row.total_tokens
    grand_total_requests += row.request_count

    breakdown.append({
      "agent_name": row.agent_name,
      "model_name": row.model_name,
      "request_count": row.request_count,
      "prompt_tokens": row.total_prompt_tokens,
      "candidates_tokens": row.total_candidates_tokens,
      "total_tokens": row.total_tokens,
      "estimated_cost_usd": round(cost_total, 4),
    })

  import calendar
  days_in_month = calendar.monthrange(year, month)[1]
  today = datetime.utcnow()
  days_elapsed = days_in_month
  if today.year == year and today.month == month:
    days_elapsed = max(today.day, 1)

  daily_avg_cost = total_cost_usd / days_elapsed if days_elapsed else 0
  projected_month_cost_usd = daily_avg_cost * days_in_month

  return {
    "period": f"{year}-{month:02d}",
    "summary": {
      "total_requests": grand_total_requests,
      "total_prompt_tokens": grand_total_prompt,
      "total_candidates_tokens": grand_total_candidates,
      "total_tokens": grand_total_tokens,
      "actual_cost_usd": round(total_cost_usd, 4),
      "actual_cost_idr": round(total_cost_usd * USD_TO_IDR, 0),
      "projected_month_end_cost_usd": round(projected_month_cost_usd, 4),
      "projected_month_end_cost_idr": round(projected_month_cost_usd * USD_TO_IDR, 0),
    },
    "breakdown_by_agent": breakdown,
    "pricing_used": PRICING_PER_MILLION,
  }