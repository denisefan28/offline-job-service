"""
Log Manager Service

Manages job logs and log retrieval.
"""

import os
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def get_job_logs(job_id: str, tail: int = 100) -> Dict[str, Any]:
    """
    Get logs for a specific job.
    
    Args:
        job_id: The job ID
        tail: Number of recent lines to return (0 for all)
    
    Returns:
        Dictionary with job logs
    """
    log_file = f"logs/job_{job_id}.log"
    
    if not os.path.exists(log_file):
        return {
            "job_id": job_id,
            "logs": [],
            "message": "No logs available yet"
        }
    
    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()
        
        # Get last N lines
        recent_lines = lines[-tail:] if tail and tail > 0 else lines
        
        # Parse log lines
        logs = []
        for line in recent_lines:
            try:
                # Parse format: 2025-11-04 10:30:00 - name - LEVEL - message
                parts = line.strip().split(' - ', 3)
                if len(parts) >= 4:
                    logs.append({
                        "timestamp": parts[0],
                        "logger": parts[1],
                        "level": parts[2],
                        "message": parts[3]
                    })
                else:
                    logs.append({
                        "timestamp": None,
                        "logger": None,
                        "level": "INFO",
                        "message": line.strip()
                    })
            except Exception:
                logs.append({
                    "timestamp": None,
                    "logger": None,
                    "level": "INFO",
                    "message": line.strip()
                })
        
        return {
            "job_id": job_id,
            "logs": logs,
            "total_lines": len(logs)
        }
    
    except Exception as e:
        logger.error(f"Error reading log file for job {job_id}: {e}")
        raise


def write_job_log(job_id: str, message: str, level: str = "INFO"):
    """
    Write a log entry for a job.
    
    Args:
        job_id: The job ID
        message: Log message
        level: Log level (INFO, WARNING, ERROR)
    """
    from datetime import datetime
    log_file = f"logs/job_{job_id}.log"
    
    try:
        os.makedirs('logs', exist_ok=True)
        with open(log_file, 'a') as f:
            timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
            f.write(f"{timestamp} - job - {level} - {message}\n")
    except Exception as e:
        logger.error(f"Error writing log for job {job_id}: {e}")


def clear_old_logs(days: int = 30):
    """
    Clear log files older than specified days.
    
    Args:
        days: Number of days to keep logs
    """
    import time
    from datetime import datetime, timedelta
    
    if not os.path.exists('logs'):
        return
    
    cutoff_time = time.time() - (days * 86400)
    deleted_count = 0
    
    try:
        for filename in os.listdir('logs'):
            filepath = os.path.join('logs', filename)
            if os.path.isfile(filepath):
                file_time = os.path.getmtime(filepath)
                if file_time < cutoff_time:
                    os.remove(filepath)
                    deleted_count += 1
                    logger.info(f"Deleted old log file: {filename}")
        
        logger.info(f"Cleared {deleted_count} old log files")
    except Exception as e:
        logger.error(f"Error clearing old logs: {e}")
