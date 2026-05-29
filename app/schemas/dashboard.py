from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class StatsOverview(BaseModel):
  totalDocs: int
  activeDocs: int
  inactiveDocs: int
  totalUsers: int
  registeredUsers: int
  guestUsers: int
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

class MostAskedItem(BaseModel):
  text: str
  count: int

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
  chartData: Dict[str, List[Dict[str, Any]]] 
  mostAsked: List[MostAskedItem]
  recentDocs: List[RecentDocItem]
  lastUpdatedDocs: List[UpdatedDocItem]