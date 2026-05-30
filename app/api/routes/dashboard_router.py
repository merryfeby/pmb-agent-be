from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Integer
from datetime import datetime, timedelta 
from app.db.session import get_db
from app.db.models import Document, DocumentActivationHistory, User, ChatMessage, ChatSession, MostAskedQuestion
from app.schemas.dashboard import DashboardResponse

router = APIRouter(prefix="/api/admin/dashboard", tags=["Admin Dashboard"])

@router.get("/", response_model=DashboardResponse)
def get_dashboard_analytics(db: Session = Depends(get_db)):
  
  active_docs_count = db.query(Document).filter(
    Document.status == 1, 
    Document.deleted_at.is_(None)
  ).count()
  
  inactive_docs_count = db.query(Document).filter(
    Document.status == 0, 
    Document.deleted_at.is_(None)
  ).count()
  
  total_docs_count = active_docs_count + inactive_docs_count

  max_created = db.query(func.max(Document.created_at)).scalar()
  max_updated = db.query(func.max(Document.updated_at)).scalar()
  max_deleted = db.query(func.max(Document.deleted_at)).scalar()

  if max_updated is not None:
    max_updated = max_updated + timedelta(hours=7)

  all_times = [t for t in [max_created, max_updated, max_deleted] if t is not None]
  last_sync_str = "No data available"

  if all_times:
    latest_time = max(all_times)
    last_sync_str = latest_time.strftime("%Y-%m-%d %H:%M WIB")

  recent_docs_query = db.query(Document).filter(
    Document.deleted_at.is_(None)
  ).order_by(Document.created_at.desc()).limit(5).all()
  
  recent_docs_list = []
  for doc in recent_docs_query:
    time_str = (doc.created_at + timedelta(hours=7)).strftime("%Y-%m-%d") if doc.created_at else "-"
    recent_docs_list.append({
      "title": doc.title,
      "type": doc.type,
      "time": time_str
    })

  recent_history = db.query(
    DocumentActivationHistory, 
    Document.title, 
    User.name  
  ).join(
    Document, DocumentActivationHistory.doc_id == Document.doc_id
  ).join(
    User, DocumentActivationHistory.performed_by == User.user_id
  ).order_by(
    DocumentActivationHistory.timestamp.desc()
  ).limit(5).all()
  
  last_updated_docs_list = []
  for hist, doc_title, admin_name in recent_history:
    if hist.action == "activated":
      log_type = "INFO"
      action_text = "activated"
    elif hist.action == "deactivated":
      log_type = "WARNING"
      action_text = "deactivated"
    elif hist.action == "deleted":
      log_type = "DELETED"
      action_text = "deleted"
    else:
      log_type = "INFO"
      action_text = hist.action

    msg = f'Document "{doc_title}" was {action_text} by {admin_name}'
    time_str = (hist.timestamp + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M") if hist.timestamp else "-"
    
    last_updated_docs_list.append({
      "type": log_type,
      "message": msg,
      "time": time_str
    })

  registered_users_count = db.query(User).count()
  guest_users_count = db.query(func.count(func.distinct(ChatSession.guest_id))).filter(ChatSession.guest_id.isnot(None)).scalar() or 0
  total_users_count = registered_users_count + guest_users_count

  recent_messages = db.query(ChatMessage.response_time_ms).filter(
    ChatMessage.response_time_ms.isnot(None),
    ChatMessage.role == "model"
  ).order_by(
    ChatMessage.created_at.desc()
  ).limit(50).all()

  if recent_messages:
    avg_ms = sum([m.response_time_ms for m in recent_messages]) / len(recent_messages)
    avg_response_time_str = f"{avg_ms / 1000:.1f}s"
  else:
    avg_response_time_str = "0.0s"

  now_utc = datetime.utcnow()
  now_wib = now_utc + timedelta(hours=7)
  
  today_start_wib = now_wib.replace(hour=0, minute=0, second=0, microsecond=0)
  week_start_wib = today_start_wib - timedelta(days=now_wib.weekday())
  month_start_wib = today_start_wib.replace(day=1)

  today_start_utc = today_start_wib - timedelta(hours=7)
  week_start_utc = week_start_wib - timedelta(hours=7)
  month_start_utc = month_start_wib - timedelta(hours=7)

  conversations_today = db.query(ChatSession).filter(ChatSession.last_message_at >= today_start_utc).count()
  conversations_week = db.query(ChatSession).filter(ChatSession.last_message_at >= week_start_utc).count()
  conversations_month = db.query(ChatSession).filter(ChatSession.last_message_at >= month_start_utc).count()
  
  agent_performance = {
    "totalConversations": { "today": conversations_today, "week": conversations_week, "month": conversations_month },
    "avgResponseTime": avg_response_time_str,
  }

  most_asked_query = db.query(MostAskedQuestion).order_by(
    MostAskedQuestion.frequency.desc()
  ).limit(5).all()

  most_asked_list = []
  for q in most_asked_query:
    most_asked_list.append({
      "text": q.question_text,
      "count": q.frequency
    })

  wib_time_expr = ChatSession.last_message_at + timedelta(hours=7)

  today_traffic = db.query(
    func.to_char(wib_time_expr, 'HH24:00').label('hour'),
    func.count(ChatSession.session_id).label('count')
  ).filter(
    ChatSession.last_message_at >= today_start_utc
  ).group_by('hour').order_by('hour').all()
  
  today_chart = [{"name": t.hour, "total": t.count} for t in today_traffic]
  if not today_chart:
    today_chart = [{"name": "00:00", "total": 0}]

  week_traffic = db.query(
    func.to_char(wib_time_expr, 'Dy').label('day'),
    func.count(ChatSession.session_id).label('count'),
    func.extract('isodow', wib_time_expr).label('dow')
  ).filter(
    ChatSession.last_message_at >= week_start_utc
  ).group_by('day', 'dow').order_by('dow').all()
  
  week_chart = [{"name": t.day, "total": t.count} for t in week_traffic]
  if not week_chart:
    week_chart = [{"name": "Mon", "total": 0}]

  month_traffic = db.query(
    cast((func.extract('day', wib_time_expr) - 1) / 7 + 1, Integer).label('w'),
    func.count(ChatSession.session_id).label('count')
  ).filter(
    ChatSession.last_message_at >= month_start_utc
  ).group_by('w').order_by('w').all()
  
  month_chart = [{"name": f"W{t.w}", "total": t.count} for t in month_traffic]
  if not month_chart:
    month_chart = [{"name": "W1", "total": 0}]

  chart_data = {
    "Today": today_chart,
    "This Week": week_chart,
    "This Month": month_chart
  }

  return {
    "statsOverview": {
      "totalDocs": total_docs_count,
      "activeDocs": active_docs_count,
      "inactiveDocs": inactive_docs_count,
      "totalUsers": total_users_count,
      "registeredUsers": registered_users_count,
      "guestUsers": guest_users_count,
      "lastSync": last_sync_str
    },

    "agentPerformance": agent_performance,
    "chartData": chart_data,
    "mostAsked": most_asked_list,
    "recentDocs": recent_docs_list,
    "lastUpdatedDocs": last_updated_docs_list
  }