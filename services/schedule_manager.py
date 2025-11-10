"""
Schedule Manager Service

Manages scheduled jobs using RQ-Scheduler.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from croniter import croniter
from rq_scheduler import Scheduler

from services.job_executor import redis_conn, job_queue

logger = logging.getLogger(__name__)

# Initialize RQ Scheduler
scheduler = None

try:
    if redis_conn and job_queue:
        scheduler = Scheduler(connection=redis_conn, queue=job_queue)
        logger.info("✓ RQ Scheduler initialized")
    else:
        logger.warning("⚠ Scheduler not initialized - Redis connection unavailable")
except Exception as e:
    logger.error(f"✗ Failed to initialize scheduler: {e}")
    scheduler = None


def validate_cron_expression(cron: str) -> bool:
    """
    Validate a cron expression.
    
    Args:
        cron: Cron expression to validate
    
    Returns:
        True if valid, False otherwise
    """
    try:
        return croniter.is_valid(cron)
    except:
        return False


def create_schedule(
    name: str,
    job_type: str,
    cron: str,
    parameters: Dict[str, Any],
    enabled: bool = True,
    created_by: str = 'unknown'
) -> Dict[str, Any]:
    """
    Create a new scheduled job.
    
    Args:
        name: Unique name for the schedule
        job_type: Type of job to execute
        cron: Cron expression
        parameters: Job parameters
        enabled: Whether schedule is enabled
        created_by: Who created the schedule
    
    Returns:
        Dictionary with schedule details
    
    Raises:
        ValueError: If cron expression is invalid or name already exists
        RuntimeError: If scheduler is not available
    """
    if not scheduler or not redis_conn:
        raise RuntimeError("Scheduler not initialized. Check Redis connection.")
    
    # Validate cron expression
    if not validate_cron_expression(cron):
        raise ValueError(f"Invalid cron expression: {cron}")
    
    # Check if schedule name already exists
    schedule_id = f"schedule:{name}"
    if redis_conn.exists(schedule_id):
        raise ValueError(f"Schedule with name '{name}' already exists")
    
    # Get job function from registry
    from jobs.registry import job_registry
    job_func = job_registry.get_job(job_type)
    
    # Create schedule if enabled
    if enabled:
        scheduler.cron(
            cron_string=cron,
            func=job_func,
            args=[parameters],
            kwargs={},
            repeat=None,  # Repeat indefinitely
            queue_name='default',
            id=schedule_id
        )
    
    # Store schedule metadata in Redis
    schedule_data = {
        "schedule_id": schedule_id,
        "name": name,
        "job_type": job_type,
        "cron": cron,
        "parameters": json.dumps(parameters),
        "enabled": str(enabled),
        "created_at": datetime.utcnow().isoformat() + "Z",
        "created_by": created_by
    }
    redis_conn.hset(schedule_id, mapping=schedule_data)
    
    # Calculate next run time
    cron_iter = croniter(cron, datetime.utcnow())
    next_run = cron_iter.get_next(datetime)
    
    logger.info(f"✓ Schedule created: {name} ({schedule_id})")
    
    return {
        "schedule_id": schedule_id,
        "name": name,
        "job_type": job_type,
        "cron": cron,
        "enabled": enabled,
        "next_run": next_run.isoformat() + "Z",
        "created_at": schedule_data["created_at"]
    }


def list_schedules() -> List[Dict[str, Any]]:
    """
    List all scheduled jobs.
    
    Returns:
        List of schedule dictionaries
    """
    if not redis_conn:
        return []
    
    schedules = []
    keys = redis_conn.keys("schedule:*")
    
    for key in keys:
        schedule_data = redis_conn.hgetall(key)
        decoded_schedule_data = {k.decode('utf-8'): v.decode('utf-8') for k, v in schedule_data.items()}
        if decoded_schedule_data:
            # Parse parameters JSON
            try:
                parameters = json.loads(decoded_schedule_data.get("parameters", "{}"))
            except:
                parameters = {}
            
            # Calculate next run if enabled
            next_run = None
            if decoded_schedule_data.get("enabled") == "True":
                try:
                    cron = decoded_schedule_data.get("cron")
                    cron_iter = croniter(cron, datetime.utcnow())
                    next_run = cron_iter.get_next(datetime).isoformat() + "Z"
                except:
                    pass
            
            schedules.append({
                "schedule_id": decoded_schedule_data.get("schedule_id"),
                "name": decoded_schedule_data.get("name"),
                "job_type": decoded_schedule_data.get("job_type"),
                "cron": decoded_schedule_data.get("cron"),
                "enabled": decoded_schedule_data.get("enabled") == "True",
                "next_run": next_run,
                "created_at": decoded_schedule_data.get("created_at")
            })
    
    return schedules


def get_schedule(schedule_id: str) -> Optional[Dict[str, Any]]:
    """
    Get details of a specific schedule.
    
    Args:
        schedule_id: The schedule ID to query
    
    Returns:
        Dictionary with schedule details or None if not found
    """
    if not redis_conn or not redis_conn.exists(schedule_id):
        return None
    
    schedule_data = redis_conn.hgetall(schedule_id)
    
    # Parse parameters JSON
    try:
        parameters = json.loads(schedule_data.get("parameters", "{}"))
    except:
        parameters = {}
    
    # Calculate next run if enabled
    next_run = None
    if schedule_data.get("enabled") == "True":
        try:
            cron = schedule_data.get("cron")
            cron_iter = croniter(cron, datetime.utcnow())
            next_run = cron_iter.get_next(datetime).isoformat() + "Z"
        except:
            pass
    
    return {
        "schedule_id": schedule_data.get("schedule_id"),
        "name": schedule_data.get("name"),
        "job_type": schedule_data.get("job_type"),
        "cron": schedule_data.get("cron"),
        "parameters": parameters,
        "enabled": schedule_data.get("enabled") == "True",
        "next_run": next_run,
        "created_at": schedule_data.get("created_at"),
        "updated_at": schedule_data.get("updated_at"),
        "last_job_id": schedule_data.get("last_job_id")
    }


def update_schedule(
    schedule_id: str,
    cron: Optional[str] = None,
    parameters: Optional[Dict[str, Any]] = None,
    enabled: Optional[bool] = None
) -> Dict[str, Any]:
    """
    Update an existing schedule.
    
    Args:
        schedule_id: The schedule ID to update
        cron: New cron expression (optional)
        parameters: New parameters (optional)
        enabled: New enabled status (optional)
    
    Returns:
        Dictionary with confirmation
    
    Raises:
        ValueError: If schedule not found or cron invalid
        RuntimeError: If scheduler is not available
    """
    if not scheduler or not redis_conn:
        raise RuntimeError("Scheduler not initialized")
    
    if not redis_conn.exists(schedule_id):
        raise ValueError(f"Schedule {schedule_id} not found")
    
    schedule_data = redis_conn.hgetall(schedule_id)
    
    # Update cron if provided
    if cron is not None:
        if not validate_cron_expression(cron):
            raise ValueError(f"Invalid cron expression: {cron}")
        schedule_data['cron'] = cron
    
    # Update parameters if provided
    if parameters is not None:
        schedule_data['parameters'] = json.dumps(parameters)
    
    # Update enabled status if provided
    if enabled is not None:
        old_enabled = schedule_data.get('enabled') == 'True'
        schedule_data['enabled'] = str(enabled)
        
        # Update scheduler
        job_type = schedule_data['job_type']
        from jobs.registry import job_registry
        job_func = job_registry.get_job(job_type)
        params = json.loads(schedule_data.get('parameters', '{}'))
        cron_str = schedule_data.get('cron')
        
        # Cancel existing schedule
        try:
            scheduler.cancel(schedule_id)
        except:
            pass
        
        # Re-create if enabled
        if enabled:
            scheduler.cron(
                cron_string=cron_str,
                func=job_func,
                args=[params],
                kwargs={},
                repeat=None,
                queue_name='default',
                id=schedule_id
            )
    
    schedule_data['updated_at'] = datetime.utcnow().isoformat() + "Z"
    redis_conn.hset(schedule_id, mapping=schedule_data)
    
    logger.info(f"✓ Schedule updated: {schedule_id}")
    
    return {
        "schedule_id": schedule_id,
        "message": "Schedule updated successfully",
        "updated_at": schedule_data['updated_at']
    }


def delete_schedule(schedule_id: str) -> Dict[str, Any]:
    """
    Delete a scheduled job.
    
    Args:
        schedule_id: The schedule ID to delete
    
    Returns:
        Dictionary with confirmation
    
    Raises:
        ValueError: If schedule not found
        RuntimeError: If scheduler is not available
    """
    if not scheduler or not redis_conn:
        raise RuntimeError("Scheduler not initialized")
    
    if not redis_conn.exists(schedule_id):
        raise ValueError(f"Schedule {schedule_id} not found")
    
    # Cancel from scheduler
    try:
        scheduler.cancel(schedule_id)
    except Exception as e:
        logger.warning(f"Could not cancel schedule from scheduler: {e}")
    
    # Delete from Redis
    redis_conn.delete(schedule_id)
    
    logger.info(f"✓ Schedule deleted: {schedule_id}")
    
    return {
        "message": "Schedule deleted successfully",
        "schedule_id": schedule_id,
        "deleted_at": datetime.utcnow().isoformat() + "Z"
    }


def get_scheduler_info() -> Dict[str, Any]:
    """
    Get information about the scheduler.
    
    Returns:
        Dictionary with scheduler statistics
    """
    if not scheduler:
        return {
            "available": False,
            "error": "Scheduler not initialized"
        }
    
    try:
        scheduled_jobs = scheduler.get_jobs()
        return {
            "available": True,
            "scheduled_jobs_count": len(scheduled_jobs),
            "scheduled_jobs": [
                {
                    "id": job.id,
                    "func": job.func_name,
                    "scheduled_time": job.scheduled_time.isoformat() + "Z" if job.scheduled_time else None
                }
                for job in scheduled_jobs[:10]  # Limit to first 10
            ]
        }
    except Exception as e:
        logger.error(f"Error getting scheduler info: {e}")
        return {
            "available": False,
            "error": str(e)
        }
