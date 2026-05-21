from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app import db
from app.db.session import get_db
from app.db.models import Document, DocumentActivationHistory, User
from app.schemas.dashboard import DashboardResponse
from app.utils.helpers import get_wib_now

router = APIRouter()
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
    time_str = doc.created_at.strftime("%Y-%m-%d") if doc.created_at else "-"
    recent_docs_list.append({
      "title": doc.title,
      "type": doc.type,
      "time": time_str
    })

  # --- DOUBLE JOIN: Ambil data Judul Dokumen DAN Nama Admin ---
  recent_history = db.query(
    DocumentActivationHistory, 
    Document.title, 
    User.name  # Asumsi field nama di model User adalah 'name' (ubah ke 'username' jika perlu)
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
    time_str = hist.timestamp.strftime("%Y-%m-%d %H:%M") if hist.timestamp else "-"
    
    last_updated_docs_list.append({
      "type": log_type,
      "message": msg,
      "time": time_str
    })

  total_users_mock = 120 
  
  agent_performance_mock = {
    "totalConversations": { "today": 14, "week": 53, "month": 130 },
    "avgResponseTime": "5.2s",
    "successRate": "94.5%",
    "accuracy": "98.2%",
    "unanswered": { "total": 17, "percentage": "1.3%" }
  }

  chart_data_mock = {
    "Today": [
      { "name": '08:00', "uv": 10 }, { "name": '10:00', "uv": 25 }, 
      { "name": '12:00', "uv": 35 }, { "name": '14:00', "uv": 45 }, 
      { "name": '16:00', "uv": 20 }, { "name": '18:00', "uv": 5 }, 
      { "name": '20:00', "uv": 5 }
    ],
    "This Week": [
      { "name": 'Mon', "uv": 110 }, { "name": 'Tue', "uv": 130 }, 
      { "name": 'Wed', "uv": 160 }, { "name": 'Thu', "uv": 190 }, 
      { "name": 'Fri', "uv": 140 }, { "name": 'Sat', "uv": 90 }, 
      { "name": 'Sun', "uv": 70 }
    ],
    "This Month": [
      { "name": 'W1', "uv": 600 }, { "name": 'W2', "uv": 700 }, 
      { "name": 'W3', "uv": 800 }, { "name": 'W4', "uv": 650 }, 
      { "name": 'W5', "uv": 490 }
    ]
  }

  most_asked_mock = [
    { "text": "Berapa biaya spp jurusan Informatika?", "count": 12 }, 
    { "text": "Kapan batas akhir pendaftaran tahun ini?", "count": 9 }, 
    { "text": "Apakah ada beasiswa jalur prestasi?", "count": 7 }, 
    { "text": "Cara daftar online bagaimana?", "count": 6 }, 
    { "text": "Syarat masuk DKV pakai portofolio apa saja?", "count": 2 }
  ]

  recent_queries_mock = [
    { "user": "Budi Santoso", "query": "berapa biaya kuliah sib?", "time": "5 days ago" }, 
    { "user": "Siti Aminah", "query": "Berapa sks semester 1 sib?", "time": "12 days ago" }
  ]

  return {
    "statsOverview": {
      "totalDocs": total_docs_count,
      "activeDocs": active_docs_count,
      "inactiveDocs": inactive_docs_count,
      "totalUsers": total_users_mock,
      "lastSync": last_sync_str
    },
    "agentPerformance": agent_performance_mock,
    "chartData": chart_data_mock,
    "mostAsked": most_asked_mock,
    "recentQueries": recent_queries_mock,
    "recentDocs": recent_docs_list,
    "lastUpdatedDocs": last_updated_docs_list
  }