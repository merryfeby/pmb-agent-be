from pydantic import BaseModel
from typing import List, Dict, Any, Optional

# --- SUB-SCHEMAS ---

class StatsOverview(BaseModel):
  totalDocs: int
  activeDocs: int
  inactiveDocs: int
  totalUsers: int
  lastSync: str

class ConversationsStat(BaseModel):
  today: int
  week: int
  month: int

class UnansweredStat(BaseModel):
  total: int
  percentage: str

class AgentPerformance(BaseModel):
  totalConversations: ConversationsStat
  avgResponseTime: str
  successRate: str
  accuracy: str
  unanswered: UnansweredStat

class MostAskedItem(BaseModel):
  text: str
  count: int

class RecentQueryItem(BaseModel):
  user: str
  query: str
  time: str

class RecentDocItem(BaseModel):
  title: str
  type: str
  time: str

class UpdatedDocItem(BaseModel):
  type: str
  message: str
  time: str

class DashboardResponse(BaseModel):
  statsOverview: StatsOverview
  agentPerformance: AgentPerformance
  chartData: Dict[str, List[Dict[str, Any]]]  # Dictionary dinamis untuk chart
  mostAsked: List[MostAskedItem]
  recentQueries: List[RecentQueryItem]
  recentDocs: List[RecentDocItem]
  lastUpdatedDocs: List[UpdatedDocItem]