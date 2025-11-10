"""
Schedules Routes

API endpoints for scheduled job management (cron-style).
"""

import logging
from datetime import datetime
from flask import Blueprint, request, jsonify

from middleware.auth import require_auth
from services.schedule_manager import (
    create_schedule,
    list_schedules,
    get_schedule,
    update_schedule,
    delete_schedule
)

logger = logging.getLogger(__name__)

# Create blueprint
bp = Blueprint('schedules', __name__, url_prefix='/api/v1/jobs/schedule')


@bp.route('', methods=['POST'])
@require_auth
def create():
    """
    Create a new scheduled job.
    
    Request Body:
    {
        "name": "daily_report",
        "job_type": "data_processing",
        "cron": "0 9 * * *",
        "parameters": {},
        "enabled": true
    }
    
    Returns:
        201 Created with schedule details
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'job_type', 'cron']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "error": {
                        "code": "INVALID_PARAMETERS",
                        "message": f"Missing required field: {field}",
                        "timestamp": datetime.utcnow().isoformat() + "Z"
                    }
                }), 400
        
        # Create schedule
        schedule = create_schedule(
            name=data['name'],
            job_type=data['job_type'],
            cron=data['cron'],
            parameters=data.get('parameters', {}),
            enabled=data.get('enabled', True),
            created_by=request.auth_method
        )
        
        return jsonify(schedule), 201
        
    except ValueError as e:
        logger.error(f"✗ Validation error: {e}")
        return jsonify({
            "error": {
                "code": "INVALID_PARAMETERS",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 400
    except RuntimeError as e:
        logger.error(f"✗ Runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error creating schedule: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "SCHEDULE_CREATION_FAILED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('', methods=['GET'])
@require_auth
def list_all():
    """
    List all scheduled jobs.
    
    Returns:
        200 OK with list of schedules
    """
    try:
        schedules = list_schedules()
        return jsonify({
            "schedules": schedules,
            "total": len(schedules)
        }), 200
        
    except Exception as e:
        logger.error(f"✗ Error listing schedules: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "LIST_FAILED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('/<schedule_id>', methods=['GET'])
@require_auth
def get_one(schedule_id):
    """
    Get details of a specific schedule.
    
    Returns:
        200 OK with schedule details
    """
    try:
        schedule = get_schedule(schedule_id)
        
        if not schedule:
            return jsonify({
                "error": {
                    "code": "SCHEDULE_NOT_FOUND",
                    "message": f"Schedule {schedule_id} not found",
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }
            }), 404
        
        return jsonify(schedule), 200
        
    except Exception as e:
        logger.error(f"✗ Error getting schedule: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "SCHEDULE_NOT_FOUND",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 404


@bp.route('/<schedule_id>', methods=['PUT'])
@require_auth
def update(schedule_id):
    """
    Update an existing schedule.
    
    Request Body:
    {
        "cron": "0 8 * * *",
        "parameters": {},
        "enabled": false
    }
    
    Returns:
        200 OK with confirmation
    """
    try:
        data = request.get_json()
        
        result = update_schedule(
            schedule_id=schedule_id,
            cron=data.get('cron'),
            parameters=data.get('parameters'),
            enabled=data.get('enabled')
        )
        
        return jsonify(result), 200
        
    except ValueError as e:
        logger.error(f"✗ Validation error: {e}")
        return jsonify({
            "error": {
                "code": "INVALID_PARAMETERS",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 400
    except RuntimeError as e:
        logger.error(f"✗ Runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error updating schedule: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "UPDATE_FAILED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500


@bp.route('/<schedule_id>', methods=['DELETE'])
@require_auth
def delete(schedule_id):
    """
    Delete a scheduled job.
    
    Returns:
        200 OK with confirmation
    """
    try:
        result = delete_schedule(schedule_id)
        return jsonify(result), 200
        
    except ValueError as e:
        logger.error(f"✗ Validation error: {e}")
        return jsonify({
            "error": {
                "code": "SCHEDULE_NOT_FOUND",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 404
    except RuntimeError as e:
        logger.error(f"✗ Runtime error: {e}")
        return jsonify({
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 503
    except Exception as e:
        logger.error(f"✗ Error deleting schedule: {e}", exc_info=True)
        return jsonify({
            "error": {
                "code": "DELETE_FAILED",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }), 500
