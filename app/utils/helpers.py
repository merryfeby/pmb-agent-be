from datetime import datetime, timedelta, timezone

def byte_formatter(size: int) -> str:
  if not size: 
    return "0 KB"
  
  for x in ['bytes', 'KB', 'MB', 'GB']:
    if size < 1024.0:
      return f"{size:.1f} {x}"
    size /= 1024.0

  return "0 KB"

def get_wib_now() -> datetime:
  wib_timezone = timezone(timedelta(hours=7))
  return datetime.now(wib_timezone).replace(tzinfo=None)